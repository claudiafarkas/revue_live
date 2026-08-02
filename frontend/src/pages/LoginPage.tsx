import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { resolveAuthRedirectPath } from '../utils/authRedirect';
import { formatAuthError, getPasswordResetSentMessage, isResetRateLimitError } from '../utils/supabaseAuth';
import { workflowLog } from '../utils/workflowLogger';

type AuthMode = 'signin' | 'forgot';

export function LoginPage() {
  const router = useRouter();
  const { user, loading, signInWithEmail, sendPasswordResetEmail } = useAuth();
  const [mode, setMode] = useState<AuthMode>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [showResetHint, setShowResetHint] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const nextPath = useMemo(() => {
    return resolveAuthRedirectPath(router.query.next, '/');
  }, [router.query.next]);

  useEffect(() => {
    if (router.query.reset === 'success') {
      setSuccessMessage('Password updated successfully. Sign in with your new password.');
    }
    if (router.query.mode === 'forgot') {
      setMode('forgot');
    }
  }, [router.query.reset, router.query.mode]);

  useEffect(() => {
    if (loading) {
      return;
    }

    if (router.query.mode === 'forgot') {
      if (user?.email && !email.trim()) {
        setEmail(user.email);
      }
      return;
    }

    if (!user) {
      return;
    }

    void router.replace(nextPath);
  }, [loading, user, router, nextPath, router.query.mode, user?.email, email]);

  async function handleEmailLogin() {
    setError('');
    setSuccessMessage('');
    setIsSubmitting(true);

    try {
      workflowLog.info('auth', 'Login attempt', { email: email.trim() });
      await signInWithEmail(email.trim(), password);
      await router.replace(nextPath);
    } catch (signInError) {
      const message = formatAuthError(signInError, 'signin');
      workflowLog.error('auth', 'Login failed', { email: email.trim(), error: message });
      if (message.toLowerCase().includes('verify your email')) {
        setError(message);
        setSuccessMessage('');
        return;
      }
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handlePasswordResetRequest() {
    setError('');
    setSuccessMessage('');
    setShowResetHint(false);

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setError('Enter your email address to receive a reset link.');
      return;
    }

    setIsSubmitting(true);

    try {
      await sendPasswordResetEmail(trimmedEmail);
      setSuccessMessage(getPasswordResetSentMessage());
      setShowResetHint(true);
    } catch (resetError) {
      const message = formatAuthError(resetError, 'reset');
      setShowResetHint(isResetRateLimitError(resetError));
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  const heading = mode === 'forgot' ? 'Reset password' : 'Sign in';
  const subheading =
    mode === 'forgot'
      ? 'We will email you a secure link to choose a new password.'
      : 'Continue where you left off.';

  return (
    <section className="auth-layout">
      <aside className="auth-layout__brand">
        <p className="eyebrow">Welcome back</p>
        <h1>Hello Revue.ai!</h1>
        <p>
          Turn scattered job descriptions and one resume into a clean, practical action plan in minutes.
        </p>
      </aside>

      <div className="auth-layout__form-shell">
        <div className="auth-card">
          <div className="auth-card__header">
            <p className="eyebrow">Account</p>
            <h2>{heading}</h2>
            <p>{subheading}</p>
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

            {mode === 'signin' ? (
              <label className="auth-field">
                <span>Password</span>
                <input
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  autoComplete="current-password"
                />
              </label>
            ) : null}

            {error ? <p className="auth-card__error">{error}</p> : null}
            {successMessage ? <p className="auth-card__success">{successMessage}</p> : null}
            {showResetHint ? (
              <p className="auth-card__hint">
                Request the reset link from the browser where you want to finish the reset, then click the link in
                that same browser. In Gmail, open the newest message in the thread — older links stop working.
              </p>
            ) : null}
            {error.toLowerCase().includes('verify your email') ? (
              <p className="auth-card__switch">
                Need a new link?{' '}
                <Link href={`/verify-email?email=${encodeURIComponent(email.trim())}&next=${encodeURIComponent(nextPath)}`}>
                  Resend verification email
                </Link>
              </p>
            ) : null}
          </div>

          <div className="auth-card__actions">
            {mode === 'signin' ? (
              <>
                <button
                  type="button"
                  className="button button--primary auth-card__button"
                  onClick={() => void handleEmailLogin()}
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Signing in...' : 'Sign In'}
                </button>
                <button
                  type="button"
                  className="button button--ghost auth-card__button auth-card__forgot"
                  onClick={() => {
                    setMode('forgot');
                    setError('');
                    setSuccessMessage('');
                  }}
                >
                  Forgot password?
                </button>
              </>
            ) : null}

            {mode === 'forgot' ? (
              <>
                <button
                  type="button"
                  className="button button--primary auth-card__button"
                  onClick={() => void handlePasswordResetRequest()}
                  disabled={isSubmitting}
                >
                  {isSubmitting ? 'Sending link...' : 'Send reset link'}
                </button>
                <button
                  type="button"
                  className="button button--ghost auth-card__button"
                  onClick={() => {
                    setMode('signin');
                    setError('');
                    setSuccessMessage('');
                  }}
                >
                  Back to sign in
                </button>
              </>
            ) : null}
          </div>

          {mode === 'signin' ? (
            <p className="auth-card__switch">
              Need an account? <Link href="/signup">Create account</Link>
            </p>
          ) : null}
        </div>
      </div>
    </section>
  );
}
