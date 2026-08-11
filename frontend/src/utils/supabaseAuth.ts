import type { EmailOtpType } from '@supabase/supabase-js';
import type { User } from '@supabase/supabase-js';
import type { AuthUser } from '../lib/auth';

const PENDING_VERIFICATION_EMAIL_KEY = 'revue_pending_verification_email';

export function getAuthCallbackUrl(): string {
  if (typeof window === 'undefined') {
    return '/auth/callback';
  }
  return `${window.location.origin}/auth/callback`;
}

export function isSupabaseEmailVerified(user: Pick<User, 'email_confirmed_at' | 'confirmed_at'>): boolean {
  return Boolean(user.email_confirmed_at || user.confirmed_at);
}

export function authUserFromSupabaseUser(user: User): AuthUser {
  return {
    user_id: user.id,
    email: user.email ?? '',
    email_verified: isSupabaseEmailVerified(user),
  };
}

export function isDuplicateSignupUser(user: User): boolean {
  return Array.isArray(user.identities) && user.identities.length === 0;
}

export function normalizeAuthErrorMessage(message: string, context: AuthErrorContext = 'general'): string {
  const networkMessage = formatNetworkAuthErrorMessage(message, context);
  if (networkMessage) {
    return networkMessage;
  }

  const lowered = message.toLowerCase();
  if (lowered.includes('user already registered')) {
    if (context === 'signup') {
      return 'An account with this email already exists. If you have not verified yet, check your inbox and spam folder, or open Verify email to resend the link. Otherwise, sign in.';
    }
    return 'An account with this email already exists. Sign in instead.';
  }
  if (lowered.includes('email not confirmed')) {
    return 'Please verify your email before signing in. Check your inbox for the confirmation link.';
  }
  if (isVerificationResendCooldownMessage(message) || message.includes('429')) {
    if (context === 'signup') {
      return getSignupRateLimitMessage();
    }
    if (context === 'reset') {
      return getPasswordResetRateLimitMessage();
    }
    return 'Please wait about a minute before requesting another confirmation email.';
  }
  if (lowered.includes('invalid email')) {
    return 'Enter a valid email address.';
  }
  if (lowered.includes('password') && (lowered.includes('short') || lowered.includes('least'))) {
    return 'Password must be at least 8 characters.';
  }
  if (isUnknownLoginCredentialsError(message)) {
    return LOGIN_INVALID_CREDENTIALS_MESSAGE;
  }
  if (context === 'signup' && lowered.includes('signup') && lowered.includes('disabled')) {
    return 'New account signup is temporarily unavailable. Please try again later.';
  }
  return message;
}

export type AuthErrorContext = 'signup' | 'signin' | 'resend' | 'reset' | 'general';

const VERIFICATION_EMAIL_SENT_AT_KEY = 'revue_verification_sent_at';
const VERIFICATION_RESEND_ATTEMPTS_KEY_PREFIX = 'revue_verification_resend_attempts:';
export const VERIFICATION_RESEND_COOLDOWN_MS = 60_000;
export const MAX_VERIFICATION_RESEND_ATTEMPTS = 3;

export function markVerificationEmailSent(): void {
  if (typeof window === 'undefined') {
    return;
  }
  sessionStorage.setItem(VERIFICATION_EMAIL_SENT_AT_KEY, String(Date.now()));
}

function verificationResendAttemptsKey(email: string): string {
  return `${VERIFICATION_RESEND_ATTEMPTS_KEY_PREFIX}${email.trim().toLowerCase()}`;
}

export function getVerificationResendAttempts(email: string): number {
  if (typeof window === 'undefined' || !email.trim()) {
    return 0;
  }

  const raw = sessionStorage.getItem(verificationResendAttemptsKey(email));
  const count = Number(raw);
  return Number.isFinite(count) && count > 0 ? count : 0;
}

export function incrementVerificationResendAttempts(email: string): number {
  if (typeof window === 'undefined' || !email.trim()) {
    return 0;
  }

  const next = getVerificationResendAttempts(email) + 1;
  sessionStorage.setItem(verificationResendAttemptsKey(email), String(next));
  return next;
}

export function clearVerificationSignupState(email?: string): void {
  if (typeof window === 'undefined') {
    return;
  }

  sessionStorage.removeItem(VERIFICATION_EMAIL_SENT_AT_KEY);
  clearPendingVerificationEmail();
  if (email?.trim()) {
    sessionStorage.removeItem(verificationResendAttemptsKey(email));
  }
}

export function getVerificationResendRemainingMs(now = Date.now()): number {
  if (typeof window === 'undefined') {
    return 0;
  }

  const raw = sessionStorage.getItem(VERIFICATION_EMAIL_SENT_AT_KEY);
  if (!raw) {
    return 0;
  }

  const sentAt = Number(raw);
  if (!Number.isFinite(sentAt)) {
    return 0;
  }

  return Math.max(0, VERIFICATION_RESEND_COOLDOWN_MS - (now - sentAt));
}

export function formatAuthError(error: unknown, context: AuthErrorContext = 'general'): string {
  if (error instanceof AuthFlowError) {
    return error.message;
  }

  const message = error instanceof Error ? error.message : 'Something went wrong. Please try again.';
  return normalizeAuthErrorMessage(message, context);
}

export class AuthFlowError extends Error {
  readonly code: 'signup_rate_limit' | 'reset_rate_limit';

  constructor(message: string, code: 'signup_rate_limit' | 'reset_rate_limit') {
    super(message);
    this.name = 'AuthFlowError';
    this.code = code;
  }
}

export function getSignupRateLimitMessage(): string {
  return 'Too many signup or confirmation email attempts for this address. Wait about 60 minutes before tapping Create account again. If you already started signing up, check your inbox and spam folder first.';
}

export function getPasswordResetRateLimitMessage(): string {
  return 'A password reset email was sent recently. Wait about 60 seconds before requesting another. Open the newest email from Revue.ai — Gmail often groups them in one thread, and only the latest link works.';
}

export function getPasswordResetSentMessage(): string {
  return 'If an account exists for that email, we sent a reset link. Open the newest message from Revue.ai. Each link works once, and older links in the same thread will not work.';
}

export function isResetRateLimitError(error: unknown): boolean {
  return (
    (error instanceof AuthFlowError && error.code === 'reset_rate_limit') ||
    (isAuthRateLimitError(error) && !(error instanceof AuthFlowError && error.code === 'signup_rate_limit'))
  );
}

export function isAuthRateLimitError(error: unknown): boolean {
  const status =
    typeof error === 'object' && error !== null && 'status' in error
      ? Number((error as { status?: number }).status)
      : undefined;
  if (status === 429) {
    return true;
  }

  const message = error instanceof Error ? error.message : typeof error === 'string' ? error : '';
  return isVerificationResendCooldownMessage(message);
}

export function isSignupRateLimitError(error: unknown): boolean {
  return (
    (error instanceof AuthFlowError && error.code === 'signup_rate_limit') || isAuthRateLimitError(error)
  );
}

function formatNetworkAuthErrorMessage(message: string, context: AuthErrorContext): string | null {
  if (!isNetworkFetchError(message)) {
    return null;
  }

  if (context === 'signup') {
    return 'We could not verify your email address right now. If you already submitted this form, check your inbox and spam folder for a confirmation link before trying again.';
  }
  if (context === 'resend') {
    return 'We could not send another confirmation email. Make sure Wi‑Fi or mobile data is turned on, wait about one minute, then tap Resend again.';
  }
  if (context === 'signin') {
    return 'We could not sign you in. Make sure Wi‑Fi or mobile data is turned on, confirm you clicked the email confirmation link, then try again.';
  }
  if (context === 'reset') {
    return 'We could not email you a password reset link. Make sure Wi‑Fi or mobile data is turned on, wait about one minute, then try again.';
  }

  return 'Your browser could not reach Revue. Make sure Wi‑Fi or mobile data is turned on, then try again.';
}

export function formatVerificationResendCountdown(remainingMs: number): string {
  const totalSeconds = Math.ceil(remainingMs / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${seconds.toString().padStart(2, '0')}`;
}

export function isVerificationResendCooldownMessage(message: string): boolean {
  const lowered = message.toLowerCase();
  return (
    lowered.includes('please wait about a minute') ||
    lowered.includes('security purposes') ||
    lowered.includes('rate limit') ||
    lowered.includes('too many requests') ||
    lowered.includes('email rate limit')
  );
}

export function formatVerificationResendButtonLabel(options: {
  isSubmitting: boolean;
  remainingMs: number;
  attempts: number;
  maxAttempts: number;
}): string {
  const { isSubmitting, remainingMs, attempts, maxAttempts } = options;
  const attemptSuffix = attempts > 0 ? ` · ${attempts}/${maxAttempts}` : '';

  if (isSubmitting) {
    return 'Sending...';
  }

  if (remainingMs > 0) {
    return `Resend available in ${formatVerificationResendCountdown(remainingMs)}${attemptSuffix}`;
  }

  return `Resend verification email${attemptSuffix}`;
}

export const LOGIN_INVALID_CREDENTIALS_MESSAGE =
  'Incorrect email or password. Double-check both fields. If you just reset your password, use the new password and confirm you saw “Password updated” on the reset page.';

/** @deprecated Use LOGIN_INVALID_CREDENTIALS_MESSAGE */
export const LOGIN_ACCOUNT_NOT_FOUND_MESSAGE = LOGIN_INVALID_CREDENTIALS_MESSAGE;

export function isUnknownLoginCredentialsError(message: string): boolean {
  const lowered = message.toLowerCase();
  return (
    lowered.includes('invalid login credentials') ||
    lowered.includes('invalid email or password') ||
    lowered.includes('invalid credentials') ||
    lowered.includes('user not found') ||
    lowered.includes('no user found')
  );
}

export function isNetworkFetchError(message: string): boolean {
  const lowered = message.toLowerCase();
  return (
    lowered === 'failed to fetch' ||
    lowered.includes('networkerror') ||
    lowered.includes('load failed') ||
    lowered.includes('network request failed')
  );
}

export function isPasswordRecoveryFlow(): boolean {
  if (typeof window === 'undefined') {
    return false;
  }

  if (window.location.pathname === '/auth/reset-password') {
    return true;
  }

  return window.location.hash.includes('type=recovery');
}

export function getPasswordResetRedirectUrl(): string {
  if (typeof window === 'undefined') {
    return '/auth/reset-password';
  }
  return `${window.location.origin}/auth/reset-password`;
}

export function rememberPendingVerificationEmail(email: string): void {
  if (typeof window === 'undefined') {
    return;
  }
  sessionStorage.setItem(PENDING_VERIFICATION_EMAIL_KEY, email.trim());
}

export function readPendingVerificationEmail(): string {
  if (typeof window === 'undefined') {
    return '';
  }
  return sessionStorage.getItem(PENDING_VERIFICATION_EMAIL_KEY)?.trim() || '';
}

export function clearPendingVerificationEmail(): void {
  if (typeof window === 'undefined') {
    return;
  }
  sessionStorage.removeItem(PENDING_VERIFICATION_EMAIL_KEY);
}

export type AuthCallbackParams = {
  code?: string;
  tokenHash?: string;
  otpType?: string;
  error?: string;
  errorDescription?: string;
};

export function readAuthCallbackParams(search: string, hash: string): AuthCallbackParams {
  const query = new URLSearchParams(search.startsWith('?') ? search.slice(1) : search);
  const hashValue = hash.startsWith('#') ? hash.slice(1) : hash;
  const hashParams = new URLSearchParams(hashValue);

  return {
    code: query.get('code')?.trim() || undefined,
    tokenHash: query.get('token_hash')?.trim() || hashParams.get('token_hash')?.trim() || undefined,
    otpType: query.get('type')?.trim() || hashParams.get('type')?.trim() || undefined,
    error: query.get('error')?.trim() || undefined,
    errorDescription: query.get('error_description')?.trim() || undefined,
  };
}

export function hasPendingAuthCallback(params: AuthCallbackParams): boolean {
  if (params.code || params.tokenHash) {
    return true;
  }

  if (typeof window === 'undefined') {
    return false;
  }

  return window.location.hash.includes('access_token=');
}

export function normalizePasswordResetCallbackError(message: string): string {
  const lowered = message.toLowerCase();
  if (lowered.includes('code verifier') || lowered.includes('pkce')) {
    return 'Open the reset link in the same browser where you requested it. For example, use Gmail on your computer instead of the phone mail app. Then request a fresh link and click it right away in this browser.';
  }
  if (
    lowered.includes('invalid') ||
    lowered.includes('expired') ||
    lowered.includes('already been used')
  ) {
    return 'This reset link is invalid, expired, or already used. Request a new link below, wait about 60 seconds, then open the newest email from Revue.ai — not an older one in the same thread.';
  }
  return message;
}

export function normalizeVerificationCallbackError(message: string): string {
  const lowered = message.toLowerCase();
  if (lowered.includes('code verifier') || lowered.includes('pkce')) {
    return 'Open this confirmation link in the same browser where you signed up.';
  }
  if (
    lowered.includes('invalid') ||
    lowered.includes('expired') ||
    lowered.includes('already been used')
  ) {
    return 'This confirmation link is invalid or has expired.';
  }
  return message;
}

export function toEmailOtpType(value: string | undefined): EmailOtpType | null {
  if (!value) {
    return null;
  }

  const allowed: EmailOtpType[] = ['signup', 'invite', 'magiclink', 'recovery', 'email_change', 'email'];
  return allowed.includes(value as EmailOtpType) ? (value as EmailOtpType) : null;
}
