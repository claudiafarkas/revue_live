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
  clearVerificationSignupState,
  getAuthCallbackUrl,
  isDuplicateSignupUser,
  rememberPendingVerificationEmail,
  markVerificationEmailSent,
  isPasswordRecoveryFlow,
  isSupabaseEmailVerified,
  isVerificationResendCooldownMessage,
  isAuthRateLimitError,
  AuthFlowError,
  getSignupRateLimitMessage,
  getPasswordResetRateLimitMessage,
  normalizeAuthErrorMessage,
  getPasswordResetRedirectUrl,
} from '../utils/supabaseAuth';
import { authenticatedApiFetch, readJsonResponse } from '../utils/api';
import { publicApiFetch } from '../utils/publicApi';
import { workflowLog } from '../utils/workflowLogger';

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  signUpWithEmail: (email: string, password: string) => Promise<{ requiresEmailVerification: boolean }>;
  signInWithEmail: (email: string, password: string) => Promise<void>;
  resendVerificationEmail: (email: string) => Promise<void>;
  sendPasswordResetEmail: (email: string) => Promise<void>;
  updatePassword: (password: string) => Promise<void>;
  establishVerifiedSession: () => Promise<boolean>;
  signOutUser: () => Promise<void>;
  deleteAccount: () => Promise<void>;
  abandonUnverifiedSignup: (email: string) => Promise<{ cleared: boolean; detail: string }>;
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
    const normalizedEmail = email.trim();

    function returnPendingVerification(markCooldown = false) {
      rememberPendingVerificationEmail(normalizedEmail);
      if (markCooldown) {
        markVerificationEmailSent();
      }
      clearPersistedSession();
      setUser(null);
      workflowLog.info('auth', 'Signup routed to email verification', { email: normalizedEmail });
      return { requiresEmailVerification: true as const };
    }

    let data;
    let error;
    try {
      ({ data, error } = await supabase.auth.signUp({
        email: normalizedEmail,
        password,
        options: {
          emailRedirectTo: getAuthCallbackUrl(),
        },
      }));
    } catch (signUpRequestError) {
      throw new Error(
        normalizeAuthErrorMessage(
          signUpRequestError instanceof Error ? signUpRequestError.message : 'Signup failed',
          'signup',
        ),
      );
    }

    if (error) {
      const message = error.message || 'Signup failed';
      if (isAuthRateLimitError(error)) {
        throw new AuthFlowError(getSignupRateLimitMessage(), 'signup_rate_limit');
      }

      const lowered = message.toLowerCase();
      if (lowered.includes('user already registered')) {
        await supabase.auth.signOut();
        return returnPendingVerification();
      }

      throw new Error(normalizeAuthErrorMessage(message, 'signup'));
    }

    const session = data.session;
    const signupUser = data.user;
    if (!signupUser?.id || !signupUser.email) {
      throw new Error('Signup failed. Please try again.');
    }

    if (isDuplicateSignupUser(signupUser)) {
      await supabase.auth.signOut();
      return returnPendingVerification();
    }

    if (!session?.access_token || !isSupabaseEmailVerified(signupUser)) {
      rememberPendingVerificationEmail(normalizedEmail);
      markVerificationEmailSent();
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

    let data;
    let error;
    try {
      ({ data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      }));
    } catch (signInRequestError) {
      throw new Error(
        normalizeAuthErrorMessage(
          signInRequestError instanceof Error ? signInRequestError.message : 'Login failed',
          'signin',
        ),
      );
    }

    if (error) {
      throw new Error(normalizeAuthErrorMessage(error.message || 'Login failed', 'signin'));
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

    let error;
    try {
      ({ error } = await supabase.auth.resend({
        type: 'signup',
        email,
        options: {
          emailRedirectTo: getAuthCallbackUrl(),
        },
      }));
    } catch (resendRequestError) {
      throw new Error(
        normalizeAuthErrorMessage(
          resendRequestError instanceof Error ? resendRequestError.message : 'Unable to resend verification email.',
          'resend',
        ),
      );
    }

    if (error) {
      throw new Error(normalizeAuthErrorMessage(error.message || 'Unable to resend verification email.', 'resend'));
    }

    markVerificationEmailSent();
    workflowLog.info('auth', 'Verification email resent', { email });
  }, []);

  const sendPasswordResetEmail = useCallback(async (email: string) => {
    const supabase = getSupabaseClient();
    const redirectTo = getPasswordResetRedirectUrl();

    let error;
    try {
      ({ error } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo,
      }));
    } catch (resetRequestError) {
      throw new Error(
        normalizeAuthErrorMessage(
          resetRequestError instanceof Error ? resetRequestError.message : 'Unable to send password reset email.',
          'reset',
        ),
      );
    }

    if (error) {
      if (isAuthRateLimitError(error)) {
        throw new AuthFlowError(getPasswordResetRateLimitMessage(), 'reset_rate_limit');
      }
      throw new Error(normalizeAuthErrorMessage(error.message || 'Unable to send password reset email.', 'reset'));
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

  const establishVerifiedSession = useCallback(async () => {
    const supabase = getSupabaseClient();
    const { data, error } = await supabase.auth.getSession();

    if (error) {
      workflowLog.warn('auth', 'Unable to read session after auth action', { error: error.message });
      return false;
    }

    const session = data.session;
    const sessionUser = session?.user;
    const sessionToken = session?.access_token;

    if (!sessionToken || !sessionUser?.id || !sessionUser.email) {
      return false;
    }

    if (!isSupabaseEmailVerified(sessionUser)) {
      workflowLog.info('auth', 'Session present but email not verified yet', {
        userId: sessionUser.id,
        email: sessionUser.email,
      });
      return false;
    }

    const authUser = authUserFromSupabaseUser(sessionUser);
    persistVerifiedSession(sessionToken, authUser);
    setUser(authUser);
    workflowLog.info('auth', 'Verified session established', { userId: authUser.user_id, email: authUser.email });
    return true;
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

  const abandonUnverifiedSignup = useCallback(async (email: string) => {
    const response = await publicApiFetch('/user/abandon-signup', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email: email.trim() }),
    });
    const body = (await readJsonResponse(response)) as { cleared?: boolean; detail?: string } | null;

    if (!response.ok) {
      const detail = body && typeof body.detail === 'string' ? body.detail : 'Unable to clear this signup.';
      throw new Error(detail);
    }

    const supabase = getSupabaseClient();
    await supabase.auth.signOut();
    clearVerificationSignupState(email);
    clearPersistedSession();
    setUser(null);
    workflowLog.info('auth', 'Abandoned unverified signup', { email: email.trim() });

    return {
      cleared: Boolean(body?.cleared),
      detail:
        body?.detail ||
        'We removed the unfinished signup for this email. You can create a fresh account now.',
    };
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
      establishVerifiedSession,
      signOutUser,
      deleteAccount,
      abandonUnverifiedSignup,
      getIdToken,
    }),
    [user, loading, signUpWithEmail, signInWithEmail, resendVerificationEmail, sendPasswordResetEmail, updatePassword, establishVerifiedSession, signOutUser, deleteAccount, abandonUnverifiedSignup, getIdToken],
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
