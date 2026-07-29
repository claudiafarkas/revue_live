import type { User } from '@supabase/supabase-js';
import type { AuthUser } from '../lib/auth';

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
  return message;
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
