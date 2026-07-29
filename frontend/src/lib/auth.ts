/**
 * Local authentication utilities for JWT-based auth.
 * No external cloud dependencies.
 */

const JWT_TOKEN_KEY = 'revue_auth_token';
const JWT_USER_KEY = 'revue_auth_user';

function getSessionStorage(): Storage | null {
  if (typeof window === 'undefined') return null;
  return window.sessionStorage;
}

export interface AuthUser {
  user_id: string;
  email: string;
  email_verified: boolean;
}

export function getStoredToken(): string | null {
  const storage = getSessionStorage();
  if (!storage) return null;
  const token = storage.getItem(JWT_TOKEN_KEY);
  if (!token) return null;
  const trimmed = token.trim();
  return trimmed || null;
}

export function getStoredUser(): AuthUser | null {
  const storage = getSessionStorage();
  if (!storage) return null;
  const userJson = storage.getItem(JWT_USER_KEY);
  if (!userJson) return null;
  try {
    const parsed = JSON.parse(userJson) as Partial<AuthUser>;
    if (!parsed.user_id || !parsed.email) {
      return null;
    }
    return {
      user_id: parsed.user_id,
      email: parsed.email,
      email_verified: Boolean(parsed.email_verified),
    };
  } catch {
    return null;
  }
}

export function setAuth(token: string, user: AuthUser): void {
  const storage = getSessionStorage();
  if (!storage) return;
  storage.setItem(JWT_TOKEN_KEY, token);
  storage.setItem(JWT_USER_KEY, JSON.stringify(user));
}

export function clearAuth(): void {
  const storage = getSessionStorage();
  if (!storage) return;
  storage.removeItem(JWT_TOKEN_KEY);
  storage.removeItem(JWT_USER_KEY);

  // Remove legacy keys from older localStorage-based sessions.
  window.localStorage.removeItem(JWT_TOKEN_KEY);
  window.localStorage.removeItem(JWT_USER_KEY);
}
