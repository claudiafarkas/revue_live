import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import { setAuth } from '../lib/auth';
import { getSupabaseClient } from '../lib/supabase';
import { authUserFromSupabaseUser, isSupabaseEmailVerified } from '../utils/supabaseAuth';

export function AuthCallbackPage() {
  const router = useRouter();
  const [message, setMessage] = useState('Confirming your email...');
  const [isError, setIsError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const supabase = getSupabaseClient();

    async function finishVerification(sessionToken: string, sessionUser: NonNullable<Awaited<ReturnType<typeof supabase.auth.getSession>>['data']['session']>['user']) {
      if (!sessionUser.email) {
        setMessage('This confirmation link is invalid or has expired.');
        setIsError(true);
        return;
      }

      if (!isSupabaseEmailVerified(sessionUser)) {
        setMessage('Your email is not verified yet. Request a new confirmation email.');
        setIsError(true);
        return;
      }

      const authUser = authUserFromSupabaseUser(sessionUser);
      setAuth(sessionToken, authUser);

      if (cancelled) {
        return;
      }

      setMessage('Email verified! Redirecting you to Revue...');
      await router.replace('/?verified=1');
    }

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (event, session) => {
      if (cancelled || !session?.access_token || !session.user) {
        return;
      }

      if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') {
        await finishVerification(session.access_token, session.user);
      }
    });

    void supabase.auth.getSession().then(async ({ data, error }) => {
      if (cancelled) {
        return;
      }

      if (error) {
        setMessage(error.message);
        setIsError(true);
        return;
      }

      const session = data.session;
      if (session?.access_token && session.user) {
        await finishVerification(session.access_token, session.user);
        return;
      }

      setMessage('This confirmation link is invalid or has expired.');
      setIsError(true);
    });

    return () => {
      cancelled = true;
      subscription.unsubscribe();
    };
  }, [router]);

  return (
    <section className="auth-layout">
      <aside className="auth-layout__brand">
        <p className="eyebrow">Account</p>
        <h1>Email confirmation</h1>
        <p>One moment while we finish setting up your account.</p>
      </aside>

      <div className="auth-layout__form-shell">
        <div className="auth-card">
          <div className="auth-card__header">
            <p className="eyebrow">Verification</p>
            <h2>{isError ? 'Verification issue' : 'Verifying email'}</h2>
            <p className={isError ? 'auth-card__error' : 'auth-card__success'}>{message}</p>
          </div>
        </div>
      </div>
    </section>
  );
}
