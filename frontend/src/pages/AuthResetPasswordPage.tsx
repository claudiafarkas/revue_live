import Link from 'next/link';
import { useRouter } from 'next/router';
import { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { getSupabaseClient } from '../lib/supabase';
import {
  authUserFromSupabaseUser,
  hasPendingAuthCallback,
  normalizePasswordResetCallbackError,
  readAuthCallbackParams,
  toEmailOtpType,
} from '../utils/supabaseAuth';
import { setAuth } from '../lib/auth';

const RECOVERY_WAIT_MS = 8000;

export function AuthResetPasswordPage() {
  const router = useRouter();
  const { updatePassword } = useAuth();
  const [ready, setReady] = useState(false);
  const [isWaiting, setIsWaiting] = useState(true);
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let resolved = false;
    let timeoutId: number | undefined;
    const supabase = getSupabaseClient();

    function markReady() {
      if (cancelled || resolved) {
        return;
      }

      resolved = true;
      window.clearTimeout(timeoutId);
      setReady(true);
      setIsWaiting(false);
      setError('');
    }

    function failReset(detail: string) {
      if (cancelled || resolved) {
        return;
      }

      resolved = true;
      window.clearTimeout(timeoutId);
      setReady(false);
      setIsWaiting(false);
      setError(normalizePasswordResetCallbackError(detail));
    }

    async function resolveRecoverySession() {
      const params = readAuthCallbackParams(window.location.search, window.location.hash);

      if (params.error || params.errorDescription) {
        failReset(params.errorDescription || params.error || 'This reset link is invalid or has expired.');
        return;
      }

      if (params.tokenHash) {
        const otpType = toEmailOtpType(params.otpType) || 'recovery';
        const { data, error: verifyError } = await supabase.auth.verifyOtp({
          token_hash: params.tokenHash,
          type: otpType,
        });

        if (cancelled) {
          return;
        }

        if (verifyError) {
          failReset(verifyError.message);
          return;
        }

        if (data.session?.user) {
          markReady();
          return;
        }
      }

      if (params.code) {
        const { data, error: exchangeError } = await supabase.auth.exchangeCodeForSession(params.code);

        if (cancelled) {
          return;
        }

        if (exchangeError) {
          failReset(exchangeError.message);
          return;
        }

        if (data.session?.user) {
          markReady();
          return;
        }
      }

      const { data, error: sessionError } = await supabase.auth.getSession();

      if (cancelled) {
        return;
      }

      if (sessionError) {
        failReset(sessionError.message);
        return;
      }

      if (data.session?.user) {
        markReady();
        return;
      }

      if (!hasPendingAuthCallback(params)) {
        failReset('This reset link is invalid or has expired.');
        return;
      }

      setIsWaiting(true);
      timeoutId = window.setTimeout(() => {
        failReset('This reset link is invalid or has expired.');
      }, RECOVERY_WAIT_MS);
    }

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (cancelled || resolved) {
        return;
      }

      if ((event === 'PASSWORD_RECOVERY' || event === 'SIGNED_IN') && session?.user) {
        markReady();
      }
    });

    void resolveRecoverySession();

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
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
                <p className="auth-card__success">
                  {isWaiting ? 'Preparing your reset link...' : 'Preparing your reset link...'}
                </p>
              )}
              {error ? (
                <p className="auth-card__switch">
                  <Link href="/login?mode=forgot">Request a new reset link</Link>
                </p>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
