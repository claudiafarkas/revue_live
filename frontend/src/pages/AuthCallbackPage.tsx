import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { setAuth } from '../lib/auth';
import { getSupabaseClient } from '../lib/supabase';
import { resolveAuthRedirectPath } from '../utils/authRedirect';
import {
  authUserFromSupabaseUser,
  clearPendingVerificationEmail,
  hasPendingAuthCallback,
  isSupabaseEmailVerified,
  normalizeVerificationCallbackError,
  readAuthCallbackParams,
  readPendingVerificationEmail,
  toEmailOtpType,
} from '../utils/supabaseAuth';

const CALLBACK_WAIT_MS = 8000;

export function AuthCallbackPage() {
  const router = useRouter();
  const [message, setMessage] = useState('Confirming your email...');
  const [isError, setIsError] = useState(false);
  const [isWaiting, setIsWaiting] = useState(true);

  const nextPath = useMemo(() => resolveAuthRedirectPath(router.query.next, '/'), [router.query.next]);
  const pendingEmail = useMemo(() => {
    const queryEmail = router.query.email;
    if (typeof queryEmail === 'string' && queryEmail.trim()) {
      return queryEmail.trim();
    }
    return readPendingVerificationEmail();
  }, [router.query.email]);

  const verifyEmailHref = useMemo(() => {
    const params = new URLSearchParams({ next: nextPath });
    if (pendingEmail) {
      params.set('email', pendingEmail);
    }
    return `/verify-email?${params.toString()}`;
  }, [nextPath, pendingEmail]);

  useEffect(() => {
    let cancelled = false;
    let timeoutId: number | undefined;
    let resolved = false;
    const supabase = getSupabaseClient();

    function failVerification(detail: string) {
      if (cancelled || resolved) {
        return;
      }
      resolved = true;
      window.clearTimeout(timeoutId);
      setIsWaiting(false);
      setIsError(true);
      setMessage(normalizeVerificationCallbackError(detail));
    }

    async function finishVerification(
      sessionToken: string,
      sessionUser: NonNullable<Awaited<ReturnType<typeof supabase.auth.getSession>>['data']['session']>['user'],
    ) {
      if (cancelled || resolved) {
        return;
      }

      if (!sessionUser.email) {
        failVerification('This confirmation link is invalid or has expired.');
        return;
      }

      if (!isSupabaseEmailVerified(sessionUser)) {
        failVerification('Your email is not verified yet. Request a new confirmation email.');
        return;
      }

      resolved = true;
      window.clearTimeout(timeoutId);
      clearPendingVerificationEmail();

      const authUser = authUserFromSupabaseUser(sessionUser);
      setAuth(sessionToken, authUser);

      if (cancelled) {
        return;
      }

      setIsWaiting(false);
      setIsError(false);
      setMessage('Email verified! Redirecting you to Revue...');
      await router.replace(`${nextPath}${nextPath.includes('?') ? '&' : '?'}verified=1`);
    }

    async function resolveCallbackSession() {
      const params = readAuthCallbackParams(window.location.search, window.location.hash);

      if (params.error || params.errorDescription) {
        failVerification(params.errorDescription || params.error || 'This confirmation link is invalid or has expired.');
        return;
      }

      if (params.tokenHash) {
        const otpType = toEmailOtpType(params.otpType) || 'email';
        const { data, error } = await supabase.auth.verifyOtp({
          token_hash: params.tokenHash,
          type: otpType,
        });

        if (cancelled) {
          return;
        }

        if (error) {
          failVerification(error.message);
          return;
        }

        if (data.session?.access_token && data.session.user) {
          await finishVerification(data.session.access_token, data.session.user);
          return;
        }
      }

      if (params.code) {
        const { data, error } = await supabase.auth.exchangeCodeForSession(params.code);

        if (cancelled) {
          return;
        }

        if (error) {
          failVerification(error.message);
          return;
        }

        if (data.session?.access_token && data.session.user) {
          await finishVerification(data.session.access_token, data.session.user);
          return;
        }
      }

      const { data, error } = await supabase.auth.getSession();

      if (cancelled) {
        return;
      }

      if (error) {
        failVerification(error.message);
        return;
      }

      const session = data.session;
      if (session?.access_token && session.user) {
        await finishVerification(session.access_token, session.user);
        return;
      }

      if (!hasPendingAuthCallback(params)) {
        failVerification('This confirmation link is invalid or has expired.');
        return;
      }

      setMessage('Confirming your email...');
      setIsWaiting(true);
      timeoutId = window.setTimeout(() => {
        failVerification('This confirmation link is invalid or has expired.');
      }, CALLBACK_WAIT_MS);
    }

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (event, session) => {
      if (cancelled || resolved || !session?.access_token || !session.user) {
        return;
      }

      if (event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') {
        await finishVerification(session.access_token, session.user);
      }
    });

    void resolveCallbackSession();

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
      subscription.unsubscribe();
    };
  }, [router, nextPath]);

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

          {isError ? (
            <div className="auth-card__actions">
              <Link href={verifyEmailHref} className="button button--primary auth-card__button">
                Try again
              </Link>
              <Link href={`/login?next=${encodeURIComponent(nextPath)}`} className="button button--ghost auth-card__button">
                Sign in
              </Link>
            </div>
          ) : null}

          {isWaiting && !isError ? (
            <p className="auth-card__switch">This usually takes a few seconds.</p>
          ) : null}
        </div>
      </div>
    </section>
  );
}
