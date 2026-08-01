import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type PropsWithChildren,
} from 'react';
import type { User } from '@supabase/supabase-js';
import { getStoredToken, getStoredUser, setAuth, clearAuth, type AuthUser } from '../lib/auth';
import { getSupabaseClient } from '../lib/supabase';
import {
  authUserFromSupabaseUser,
  getAuthCallbackUrl,
  isDuplicateSignupUser,
  rememberPendingVerificationEmail,
  isPasswordRecoveryFlow,
  isSupabaseEmailVerified,
  normalizeAuthErrorMessage,
  getPasswordResetRedirectUrl,
} from '../utils/supabaseAuth';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { workflowLog } from '../utils/workflowLogger';

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  signUpWithEmail: (email: string, password: string) => Promise<{ requiresEmailVerification: boolean }>;
  signInWithEmail: (email: string, password: string) => Promise<void>;
  resendVerificationEmail: (email: string) => Promise<void>;
  sendPasswordResetEmail: (email: string) => Promise<void>;
  updatePassword: (password: string) => Promise<void>;
  signOutUser: () => Promise<void>;
  deleteAccount: () => Promise<void>;
  getIdToken: () => Promise<string | null>;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function persistVerifiedSession(accessToken: string, authUser: AuthUser) {
  setAuth(accessToken, authUser);
}

function clearPersistedSession() {
  clearAuth();
}

export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  const syncSessionUser = useCallback((accessToken: string | undefined, sessionUser: User) => {
    if (isPasswordRecoveryFlow()) {
      clearPersistedSession();
      setUser(null);
      return;
    }

    if (!accessToken || !sessionUser.id || !sessionUser.email) {
      clearPersistedSession();
      setUser(null);
      return;
    }

    const authUser = authUserFromSupabaseUser(sessionUser);
    if (!authUser.email_verified) {
      clearPersistedSession();
      setUser(null);
      workflowLog.info('auth', 'Session ignored until email verified', { userId: authUser.user_id, email: authUser.email });
      return;
    }

    persistVerifiedSession(accessToken, authUser);
    setUser(authUser);
  }, []);

  // Restore auth on mount and keep local token synced with Supabase session updates.
  useEffect(() => {
    const supabase = getSupabaseClient();
    const storedUser = getStoredUser();
    const storedToken = getStoredToken();

    if (storedUser?.email_verified && storedToken) {
      setUser(storedUser);
    }

    let isMounted = true;

    void supabase.auth.getSession().then(({ data }) => {
      if (!isMounted) {
        return;
      }

      const session = data.session;
      const sessionUser = session?.user;
      const sessionToken = session?.access_token;

      if (sessionToken && sessionUser?.id && sessionUser.email) {
        syncSessionUser(sessionToken, sessionUser);
        if (isSupabaseEmailVerified(sessionUser)) {
          workflowLog.info('auth', 'Session restored on load', {
            userId: sessionUser.id,
            email: sessionUser.email,
          });
        }
      } else if (!storedToken || !storedUser?.email_verified) {
        clearPersistedSession();
        setUser(null);
        workflowLog.info('auth', 'No active session on load');
      }

      setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (event === 'PASSWORD_RECOVERY') {
        clearPersistedSession();
        setUser(null);
        workflowLog.info('auth', 'Password recovery session detected');
        return;
      }

      const sessionUser = session?.user;
      const sessionToken = session?.access_token;

      if (sessionToken && sessionUser?.id && sessionUser.email) {
        syncSessionUser(sessionToken, sessionUser);
        workflowLog.info('auth', 'Auth state changed', { event, userId: sessionUser.id });
      } else {
        clearPersistedSession();
        setUser(null);
        workflowLog.info('auth', 'Auth state cleared', { event });
      }
    });

    return () => {
      isMounted = false;
      subscription.unsubscribe();
    };
  }, [syncSessionUser]);

  const signUpWithEmail = useCallback(async (email: string, password: string) => {
    const supabase = getSupabaseClient();
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        emailRedirectTo: getAuthCallbackUrl(),
      },
    });

    if (error) {
      throw new Error(normalizeAuthErrorMessage(error.message || 'Signup failed'));
    }

    const session = data.session;
    const signupUser = data.user;
    if (!signupUser?.id || !signupUser.email) {
      throw new Error('Signup failed. Please try again.');
    }

    if (isDuplicateSignupUser(signupUser)) {
      await supabase.auth.signOut();
      throw new Error('An account with this email already exists. Sign in instead.');
    }

    if (!session?.access_token || !isSupabaseEmailVerified(signupUser)) {
      rememberPendingVerificationEmail(email);
      clearPersistedSession();
      setUser(null);
      workflowLog.info('auth', 'Signup pending email verification', {
        userId: signupUser.id,
        email: signupUser.email,
      });
      return { requiresEmailVerification: true };
    }

    const authUser = authUserFromSupabaseUser(signupUser);
    persistVerifiedSession(session.access_token, authUser);
    setUser(authUser);
    workflowLog.info('auth', 'Signup complete', { userId: authUser.user_id, email: authUser.email });
    return { requiresEmailVerification: false };
  }, []);

  const signInWithEmail = useCallback(async (email: string, password: string) => {
    const supabase = getSupabaseClient();
    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (error) {
      throw new Error(normalizeAuthErrorMessage(error.message || 'Login failed'));
    }

    const session = data.session;
    const loginUser = data.user;
    if (!session?.access_token || !loginUser?.id || !loginUser.email) {
      throw new Error('Login succeeded but no active session was returned.');
    }

    if (!isSupabaseEmailVerified(loginUser)) {
      await supabase.auth.signOut();
      clearPersistedSession();
      setUser(null);
      throw new Error('Please verify your email before signing in. Check your inbox for the confirmation link.');
    }

    const authUser = authUserFromSupabaseUser(loginUser);
    persistVerifiedSession(session.access_token, authUser);
    setUser(authUser);
    workflowLog.info('auth', 'Login complete', { userId: authUser.user_id, email: authUser.email });
  }, []);

  const resendVerificationEmail = useCallback(async (email: string) => {
    const supabase = getSupabaseClient();
    const { error } = await supabase.auth.resend({
      type: 'signup',
      email,
      options: {
        emailRedirectTo: getAuthCallbackUrl(),
      },
    });

    if (error) {
      throw new Error(normalizeAuthErrorMessage(error.message || 'Unable to resend verification email.'));
    }

    workflowLog.info('auth', 'Verification email resent', { email });
  }, []);

  const sendPasswordResetEmail = useCallback(async (email: string) => {
    const supabase = getSupabaseClient();
    const redirectTo = getPasswordResetRedirectUrl();

    const { error } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo,
    });

    if (error) {
      throw new Error(error.message || 'Unable to send password reset email.');
    }

    workflowLog.info('auth', 'Password reset email requested', { email });
  }, []);

  const updatePassword = useCallback(async (password: string) => {
    const supabase = getSupabaseClient();
    const { error } = await supabase.auth.updateUser({ password });

    if (error) {
      throw new Error(error.message || 'Unable to update password.');
    }

    workflowLog.info('auth', 'Password updated after recovery');
  }, []);

  const signOutUser = useCallback(async () => {
    const supabase = getSupabaseClient();
    await supabase.auth.signOut();
    clearPersistedSession();
    setUser(null);
    workflowLog.info('auth', 'Signed out');
  }, []);

  const deleteAccount = useCallback(async () => {
    const response = await authenticatedApiFetch('/user/account', {
      method: 'DELETE',
    });
    const body = (await readJsonResponse(response)) as { detail?: string } | null;

    if (!response.ok) {
      const detail = body && typeof body.detail === 'string' ? body.detail : 'Unable to delete account.';
      throw new Error(detail);
    }

    const supabase = getSupabaseClient();
    await supabase.auth.signOut();
    clearPersistedSession();
    setUser(null);
    workflowLog.info('auth', 'Account deleted');
  }, []);

  const getIdToken = useCallback(async () => {
    return getStoredToken();
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      signUpWithEmail,
      signInWithEmail,
      resendVerificationEmail,
      sendPasswordResetEmail,
      updatePassword,
      signOutUser,
      deleteAccount,
      getIdToken,
    }),
    [user, loading, signUpWithEmail, signInWithEmail, resendVerificationEmail, sendPasswordResetEmail, updatePassword, signOutUser, deleteAccount, getIdToken],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }

  return context;
}
