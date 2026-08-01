import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { resolveAuthRedirectPath } from '../utils/authRedirect';
import { readPendingVerificationEmail } from '../utils/supabaseAuth';

export function VerifyEmailPage() {
  const router = useRouter();
  const { user, loading, resendVerificationEmail } = useAuth();
  const [email, setEmail] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const nextPath = useMemo(() => {
    return resolveAuthRedirectPath(router.query.next, '/');
  }, [router.query.next]);

  useEffect(() => {
    const queryEmail = router.query.email;
    if (typeof queryEmail === 'string' && queryEmail.trim()) {
      setEmail(queryEmail.trim());
      return;
    }

    const pendingEmail = readPendingVerificationEmail();
    if (pendingEmail) {
      setEmail(pendingEmail);
    }
  }, [router.query.email]);

  useEffect(() => {
    if (loading || !user) {
      return;
    }

    void router.replace(nextPath);
  }, [loading, user, router, nextPath]);

  async function handleResend() {
    setError('');
    setStatusMessage('');

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setError('Enter the email address you used to sign up.');
      return;
    }

    setIsSubmitting(true);
    try {
      await resendVerificationEmail(trimmedEmail);
      setStatusMessage('Verification email sent. Check your inbox and spam folder.');
    } catch (resendError) {
      const message = resendError instanceof Error ? resendError.message : 'Unable to resend verification email.';
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="auth-layout">
      <aside className="auth-layout__brand">
        <p className="eyebrow">Almost there</p>
        <h1>Verify your email</h1>
        <p>
          We sent a confirmation link to your inbox. Click it to activate your account and start your free report.
        </p>
      </aside>

      <div className="auth-layout__form-shell">
        <div className="auth-card">
          <div className="auth-card__header">
            <p className="eyebrow">Account</p>
            <h2>Check your email</h2>
            <p>Confirm your address before accessing Revue workflows.</p>
          </div>

          <div className="auth-card__fields">
            <label className="auth-field">
              <span>Email</span>
              <input
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
              />
            </label>

            {error ? <p className="auth-card__error">{error}</p> : null}
            {statusMessage ? <p className="auth-card__success">{statusMessage}</p> : null}
          </div>

          <div className="auth-card__actions">
            <button
              type="button"
              className="button button--primary auth-card__button"
              onClick={() => void handleResend()}
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Sending...' : 'Resend verification email'}
            </button>
          </div>

          <p className="auth-card__switch">
            Already verified? <Link href={`/login?next=${encodeURIComponent(nextPath)}`}>Sign in</Link>
          </p>
        </div>
      </div>
    </section>
  );
}
