import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type PropsWithChildren,
} from 'react';
import { getStoredToken, getStoredUser, setAuth, clearAuth, type AuthUser } from '../lib/auth';
import { getSupabaseClient } from '../lib/supabase';
import { workflowLog } from '../utils/workflowLogger';

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  signUpWithEmail: (email: string, password: string) => Promise<{ requiresEmailVerification: boolean }>;
  signInWithEmail: (email: string, password: string) => Promise<void>;
  sendPasswordResetEmail: (email: string) => Promise<void>;
  updatePassword: (password: string) => Promise<void>;
  signOutUser: () => Promise<void>;
  getIdToken: () => Promise<string | null>;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  // Restore auth on mount and keep local token synced with Supabase session updates.
  useEffect(() => {
    const supabase = getSupabaseClient();
    const storedUser = getStoredUser();
    const storedToken = getStoredToken();

    if (storedUser && storedToken) {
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
        const authUser: AuthUser = {
          user_id: sessionUser.id,
          email: sessionUser.email,
        };
        setAuth(sessionToken, authUser);
        setUser(authUser);
        workflowLog.info('auth', 'Session restored on load', { userId: authUser.user_id, email: authUser.email });
      } else if (!storedToken || !storedUser) {
        clearAuth();
        setUser(null);
        workflowLog.info('auth', 'No active session on load');
      }

      setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      const sessionUser = session?.user;
      const sessionToken = session?.access_token;

      if (sessionToken && sessionUser?.id && sessionUser.email) {
        const authUser: AuthUser = {
          user_id: sessionUser.id,
          email: sessionUser.email,
        };
        setAuth(sessionToken, authUser);
        setUser(authUser);
        workflowLog.info('auth', 'Auth state changed', { event, userId: authUser.user_id });
      } else {
        clearAuth();
        setUser(null);
        workflowLog.info('auth', 'Auth state cleared', { event });
      }
    });

    return () => {
      isMounted = false;
      subscription.unsubscribe();
    };
  }, []);

  const signUpWithEmail = useCallback(async (email: string, password: string) => {
    const supabase = getSupabaseClient();
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
    });

    if (error) {
      throw new Error(error.message || 'Signup failed');
    }

    const session = data.session;
    const user = data.user;
    if (!user?.id || !user.email) {
      throw new Error('Signup failed. Please try again.');
    }

    if (!session?.access_token) {
      workflowLog.info('auth', 'Signup pending email verification', { userId: user.id, email: user.email });
      return { requiresEmailVerification: true };
    }

    const authUser: AuthUser = {
      user_id: user.id,
      email: user.email,
    };
    setAuth(session.access_token, authUser);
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
      throw new Error(error.message || 'Login failed');
    }

    const session = data.session;
    const user = data.user;
    if (!session?.access_token || !user?.id || !user.email) {
      throw new Error('Login succeeded but no active session was returned.');
    }

    const authUser: AuthUser = {
      user_id: user.id,
      email: user.email,
    };
    setAuth(session.access_token, authUser);
    setUser(authUser);
    workflowLog.info('auth', 'Login complete', { userId: authUser.user_id, email: authUser.email });
  }, []);

  const sendPasswordResetEmail = useCallback(async (email: string) => {
    const supabase = getSupabaseClient();
    const redirectTo =
      typeof window !== 'undefined'
        ? `${window.location.origin}/login`
        : undefined;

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
    clearAuth();
    setUser(null);
    workflowLog.info('auth', 'Signed out');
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
      sendPasswordResetEmail,
      updatePassword,
      signOutUser,
      getIdToken,
    }),
    [user, loading, signUpWithEmail, signInWithEmail, sendPasswordResetEmail, updatePassword, signOutUser, getIdToken],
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
