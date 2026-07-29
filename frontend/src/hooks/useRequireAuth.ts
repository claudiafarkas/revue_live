import { useEffect } from 'react';
import { useRouter } from 'next/router';
import { useAuth } from '../context/AuthContext';

/** Redirect unauthenticated or unverified visitors away from protected workflow pages. */
export function useRequireAuth() {
  const router = useRouter();
  const { user, loading } = useAuth();

  useEffect(() => {
    if (loading || user) {
      return;
    }

    void router.replace(`/login?next=${encodeURIComponent(router.asPath)}`);
  }, [loading, user, router]);

  return {
    user,
    loading,
    isAuthenticated: Boolean(user),
  };
}
