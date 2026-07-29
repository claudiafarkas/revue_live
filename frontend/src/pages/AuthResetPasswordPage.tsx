import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { getSupabaseClient } from '../lib/supabase';
import { authUserFromSupabaseUser, isSupabaseEmailVerified } from '../utils/supabaseAuth';
import { setAuth } from '../lib/auth';

export function AuthResetPasswordPage() {
  const router = useRouter();
  const { updatePassword } = useAuth();
  const [ready, setReady] = useState(false);
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const supabase = getSupabaseClient();

    async function prepareRecoverySession() {
      const { data, error: sessionError } = await supabase.auth.getSession();

      if (cancelled) {
        return;
      }

      if (sessionError) {
        setError(sessionError.message);
        return;
      }

      const session = data.session;
      if (session?.user && isSupabaseEmailVerified(session.user)) {
        setReady(true);
        return;
      }

      setError('This reset link is invalid or has expired. Request a new one from the sign-in page.');
    }

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (cancelled) {
        return;
      }

      if ((event === 'PASSWORD_RECOVERY' || event === 'SIGNED_IN') && session?.user) {
        setReady(true);
        setError('');
      }
    });

    void prepareRecoverySession();

    return () => {
      cancelled = true;
      subscription.unsubscribe();
    };
  }, []);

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
      const supabase = getSupabaseClient();
      const { data } = await supabase.auth.getSession();
      const session = data.session;
      const sessionUser = session?.user;

      if (session?.access_token && sessionUser?.email) {
        const authUser = authUserFromSupabaseUser(sessionUser);
        setAuth(session.access_token, authUser);
      }

      setSuccessMessage('Password updated. Redirecting you to sign in...');
      await router.replace('/login?reset=success');
    } catch (updateError) {
      const message = updateError instanceof Error ? updateError.message : 'Unable to update password right now.';
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="auth-layout">
      <aside className="auth-layout__brand">
        <p className="eyebrow">Account security</p>
        <h1>Set a new password</h1>
        <p>Choose a new password to finish resetting your account.</p>
      </aside>

      <div className="auth-layout__form-shell">
        <div className="auth-card">
          <div className="auth-card__header">
            <p className="eyebrow">Password reset</p>
            <h2>Choose a new password</h2>
            <p>Your reset link is single-use. Enter a new password below.</p>
          </div>

          {ready ? (
            <>
              <div className="auth-card__fields">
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

                {error ? <p className="auth-card__error">{error}</p> : null}
                {successMessage ? <p className="auth-card__success">{successMessage}</p> : null}
              </div>

              <div className="auth-card__actions">
                <button
                  type="button"
                  className="button button--primary auth-card__button"
                  onClick={() => void handlePasswordUpdate()}
                  disabled={isSubmitting || Boolean(successMessage)}
                >
                  {isSubmitting ? 'Updating password...' : 'Update password'}
                </button>
              </div>
            </>
          ) : (
            <div className="auth-card__fields">
              {error ? (
                <p className="auth-card__error">{error}</p>
              ) : (
                <p className="auth-card__success">Preparing your reset link...</p>
              )}
              <p className="auth-card__switch">
                <Link href="/login">Back to sign in</Link>
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
