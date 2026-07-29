import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { getSupabaseClient } from '../lib/supabase';
import { resolveAuthRedirectPath } from '../utils/authRedirect';
import { workflowLog } from '../utils/workflowLogger';

type AuthMode = 'signin' | 'forgot' | 'recovery';

export function LoginPage() {
  const router = useRouter();
  const { user, loading, signInWithEmail, sendPasswordResetEmail, updatePassword } = useAuth();
  const [mode, setMode] = useState<AuthMode>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const nextPath = useMemo(() => {
    return resolveAuthRedirectPath(router.query.next, '/');
  }, [router.query.next]);

  useEffect(() => {
    const supabase = getSupabaseClient();
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event) => {
      if (event === 'PASSWORD_RECOVERY') {
        setMode('recovery');
        setError('');
        setSuccessMessage('');
      }
    });

    return () => {
      subscription.unsubscribe();
    };
  }, []);

  useEffect(() => {
    if (loading || !user || mode === 'recovery') {
      return;
    }

    void router.replace(nextPath);
  }, [loading, user, router, nextPath, mode]);

  async function handleEmailLogin() {
    setError('');
    setSuccessMessage('');
    setIsSubmitting(true);

    try {
      workflowLog.info('auth', 'Login attempt', { email: email.trim() });
      await signInWithEmail(email.trim(), password);
      await router.replace(nextPath);
    } catch (signInError) {
      const message = signInError instanceof Error ? signInError.message : 'Unable to sign in right now.';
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

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setError('Enter your email address to receive a reset link.');
      return;
    }

    setIsSubmitting(true);

    try {
      await sendPasswordResetEmail(trimmedEmail);
      setSuccessMessage('If an account exists for that email, a reset link is on its way.');
    } catch (resetError) {
      const message = resetError instanceof Error ? resetError.message : 'Unable to send reset email right now.';
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handlePasswordUpdate() {
    setError('');
    setSuccessMessage('');

    if (newPassword.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setIsSubmitting(true);

    try {
      await updatePassword(newPassword);
      setSuccessMessage('Password updated. You can continue to your account.');
      setMode('signin');
      setPassword('');
      setNewPassword('');
      setConfirmPassword('');
      await router.replace(nextPath);
    } catch (updateError) {
      const message = updateError instanceof Error ? updateError.message : 'Unable to update password right now.';
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  const heading =
    mode === 'recovery' ? 'Set a new password' : mode === 'forgot' ? 'Reset password' : 'Sign in';
  const subheading =
    mode === 'recovery'
      ? 'Choose a new password for your account.'
      : mode === 'forgot'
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
            {mode !== 'recovery' ? (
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
            ) : null}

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

            {mode === 'recovery' ? (
              <>
                <label className="auth-field">
                  <span>New password</span>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(event) => setNewPassword(event.target.value)}
                    placeholder="At least 8 characters"
                    autoComplete="new-password"
                  />
                </label>

                <label className="auth-field">
                  <span>Confirm password</span>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    placeholder="Re-enter your password"
                    autoComplete="new-password"
                  />
                </label>
              </>
            ) : null}

            {error ? <p className="auth-card__error">{error}</p> : null}
            {successMessage ? <p className="auth-card__success">{successMessage}</p> : null}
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

            {mode === 'recovery' ? (
              <button
                type="button"
                className="button button--primary auth-card__button"
                onClick={() => void handlePasswordUpdate()}
                disabled={isSubmitting}
              >
                {isSubmitting ? 'Updating password...' : 'Update password'}
              </button>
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
