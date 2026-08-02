import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { resolveAuthRedirectPath } from '../utils/authRedirect';
import {
  formatAuthError,
  formatVerificationResendButtonLabel,
  getVerificationResendAttempts,
  getVerificationResendRemainingMs,
  incrementVerificationResendAttempts,
  isVerificationResendCooldownMessage,
  markVerificationEmailSent,
  MAX_VERIFICATION_RESEND_ATTEMPTS,
  readPendingVerificationEmail,
} from '../utils/supabaseAuth';

export function VerifyEmailPage() {
  const router = useRouter();
  const { user, loading, resendVerificationEmail, abandonUnverifiedSignup } = useAuth();
  const [email, setEmail] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isStartingOver, setIsStartingOver] = useState(false);
  const [resendRemainingMs, setResendRemainingMs] = useState(0);
  const [resendAttempts, setResendAttempts] = useState(0);

  const nextPath = useMemo(() => {
    return resolveAuthRedirectPath(router.query.next, '/');
  }, [router.query.next]);

  const trimmedEmail = email.trim();
  const canResend = resendRemainingMs <= 0 && !isSubmitting && !isStartingOver;
  const showStartOver = trimmedEmail.length > 0 && resendAttempts >= MAX_VERIFICATION_RESEND_ATTEMPTS;
  const resendButtonLabel = formatVerificationResendButtonLabel({
    isSubmitting,
    remainingMs: resendRemainingMs,
    attempts: resendAttempts,
    maxAttempts: MAX_VERIFICATION_RESEND_ATTEMPTS,
  });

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
    if (!trimmedEmail) {
      setResendAttempts(0);
      return;
    }

    setResendAttempts(getVerificationResendAttempts(trimmedEmail));
  }, [trimmedEmail]);

  useEffect(() => {
    if (loading || !user) {
      return;
    }

    void router.replace(nextPath);
  }, [loading, user, router, nextPath]);

  useEffect(() => {
    function updateCooldown() {
      setResendRemainingMs(getVerificationResendRemainingMs());
    }

    updateCooldown();
    const intervalId = window.setInterval(updateCooldown, 1000);
    return () => {
      window.clearInterval(intervalId);
    };
  }, []);

  useEffect(() => {
    if (resendRemainingMs > 0) {
      return;
    }

    setError((current) => (isVerificationResendCooldownMessage(current) ? '' : current));
  }, [resendRemainingMs]);

  async function handleResend() {
    if (!canResend) {
      return;
    }

    setError('');
    setStatusMessage('');

    if (!trimmedEmail) {
      setError('Enter the email address you used to sign up.');
      return;
    }

    setIsSubmitting(true);
    const attemptCount = incrementVerificationResendAttempts(trimmedEmail);
    setResendAttempts(attemptCount);

    try {
      await resendVerificationEmail(trimmedEmail);
      setStatusMessage('Verification email sent. Check your inbox and spam folder, then click the confirmation link.');
      setResendRemainingMs(getVerificationResendRemainingMs());
    } catch (resendError) {
      const rawMessage = resendError instanceof Error ? resendError.message : formatAuthError(resendError, 'resend');
      if (isVerificationResendCooldownMessage(rawMessage)) {
        markVerificationEmailSent();
        setResendRemainingMs(getVerificationResendRemainingMs());
        setError('');
      } else {
        setError(formatAuthError(resendError, 'resend'));
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleStartOver() {
    if (!trimmedEmail || isStartingOver) {
      return;
    }

    setError('');
    setStatusMessage('');
    setIsStartingOver(true);

    try {
      const result = await abandonUnverifiedSignup(trimmedEmail);
      setStatusMessage(result.detail);
      await router.replace(
        `/signup?email=${encodeURIComponent(trimmedEmail)}&next=${encodeURIComponent(nextPath)}`,
      );
    } catch (startOverError) {
      setError(formatAuthError(startOverError, 'general'));
    } finally {
      setIsStartingOver(false);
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
            {trimmedEmail ? (
              <p>
                We sent a confirmation link to <strong>{trimmedEmail}</strong>. Open it to activate your account.
              </p>
            ) : (
              <p>Enter the email you used to sign up, then request another confirmation link if needed.</p>
            )}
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

            <p className="auth-card__hint">
              {resendRemainingMs > 0
                ? `Didn't get the email? Check spam, then you can resend when the button timer finishes.`
                : "Didn't get the email? Check spam, then click below to send another confirmation link."}
            </p>

            {error ? <p className="auth-card__error">{error}</p> : null}
            {statusMessage ? <p className="auth-card__success">{statusMessage}</p> : null}

            {showStartOver ? (
              <div className="auth-card__hint">
                <p>
                  Still no confirmation email? We can remove this unfinished signup so you can create a fresh account
                  with the same email.
                </p>
              </div>
            ) : null}
          </div>

          <div className="auth-card__actions">
            <button
              type="button"
              className="button button--primary auth-card__button"
              onClick={() => void handleResend()}
              disabled={!canResend || !trimmedEmail}
            >
              {resendButtonLabel}
            </button>

            {showStartOver ? (
              <button
                type="button"
                className="button button--ghost auth-card__button"
                onClick={() => void handleStartOver()}
                disabled={isStartingOver}
              >
                {isStartingOver ? 'Clearing signup...' : 'Start over with this email'}
              </button>
            ) : null}
          </div>

          <p className="auth-card__switch">
            Already verified? <Link href={`/login?next=${encodeURIComponent(nextPath)}`}>Sign in</Link>
          </p>
        </div>
      </div>
    </section>
  );
}
