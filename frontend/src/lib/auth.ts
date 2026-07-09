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
    return JSON.parse(userJson);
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
