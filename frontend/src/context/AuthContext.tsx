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

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  signUpWithEmail: (email: string, password: string) => Promise<void>;
  signInWithEmail: (email: string, password: string) => Promise<void>;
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
      } else if (!storedToken || !storedUser) {
        clearAuth();
        setUser(null);
      }

      setLoading(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      const sessionUser = session?.user;
      const sessionToken = session?.access_token;

      if (sessionToken && sessionUser?.id && sessionUser.email) {
        const authUser: AuthUser = {
          user_id: sessionUser.id,
          email: sessionUser.email,
        };
        setAuth(sessionToken, authUser);
        setUser(authUser);
      } else {
        clearAuth();
        setUser(null);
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
    if (!session?.access_token || !user?.id || !user.email) {
      throw new Error('Signup succeeded but no active session was returned.');
    }

    const authUser: AuthUser = {
      user_id: user.id,
      email: user.email,
    };
    setAuth(session.access_token, authUser);
    setUser(authUser);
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
  }, []);

  const signOutUser = useCallback(async () => {
    const supabase = getSupabaseClient();
    await supabase.auth.signOut();
    clearAuth();
    setUser(null);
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
      signOutUser,
      getIdToken,
    }),
    [user, loading, signUpWithEmail, signInWithEmail, signOutUser, getIdToken],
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
