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

export function normalizeAuthErrorMessage(message: string): string {
  const lowered = message.toLowerCase();
  if (lowered.includes('user already registered')) {
    return 'An account with this email already exists. Sign in instead.';
  }
  if (lowered.includes('email not confirmed')) {
    return 'Please verify your email before signing in. Check your inbox for the confirmation link.';
  }
  if (isUnknownLoginCredentialsError(message)) {
    return LOGIN_ACCOUNT_NOT_FOUND_MESSAGE;
  }
  return message;
}

export const LOGIN_ACCOUNT_NOT_FOUND_MESSAGE =
  'No account found with this email and password. Check your details or create an account if you are new to Revue.';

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

export function normalizeVerificationCallbackError(message: string): string {
  const lowered = message.toLowerCase();
  if (
    lowered.includes('invalid') ||
    lowered.includes('expired') ||
    lowered.includes('already been used') ||
    lowered.includes('code verifier')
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
