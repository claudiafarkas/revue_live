import { getStoredToken, getStoredUser, setAuth } from '../lib/auth';
import { getSupabaseClient } from '../lib/supabase';

export function getApiBaseUrl() {
  return process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8011/api';
}

async function resolveAuthToken(): Promise<string | null> {
  const storedToken = getStoredToken();

  try {
    const supabase = getSupabaseClient();
    const { data } = await supabase.auth.getSession();
    const sessionToken = data.session?.access_token?.trim() || null;

    if (sessionToken) {
      const storedUser = getStoredUser();
      if (storedUser) {
        setAuth(sessionToken, storedUser);
      }
      return sessionToken;
    }
  } catch {
    // Fall back to the last stored token if Supabase is temporarily unavailable.
  }

  return storedToken;
}

async function refreshTokenAfterUnauthorized(): Promise<string | null> {
  try {
    const supabase = getSupabaseClient();
    const { data } = await supabase.auth.refreshSession();
    const sessionToken = data.session?.access_token?.trim() || null;
    if (sessionToken) {
      const storedUser = getStoredUser();
      if (storedUser) {
        setAuth(sessionToken, storedUser);
      }
      return sessionToken;
    }
  } catch {
    return null;
  }

  return null;
}

async function fetchWithBearer(path: string, init: RequestInit, token: string): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set('Authorization', `Bearer ${token}`);

  return fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers,
  });
}

export async function authenticatedApiFetch(path: string, init: RequestInit = {}) {
  const token = await resolveAuthToken();
  if (!token) {
    throw new Error('Please sign in to continue.');
  }

  const timeoutMs = 20000;
  const controller = init.signal ? null : new AbortController();
  const timeoutId = controller ? window.setTimeout(() => controller.abort(), timeoutMs) : null;

  try {
    const requestInit: RequestInit = {
      ...init,
      signal: init.signal ?? controller?.signal,
    };

    let response = await fetchWithBearer(path, requestInit, token);
    if (response.status === 401) {
      const refreshedToken = await refreshTokenAfterUnauthorized();
      if (refreshedToken && refreshedToken !== token) {
        response = await fetchWithBearer(path, requestInit, refreshedToken);
      }
    }

    return response;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('Request timed out. Please retry.');
    }
    throw error;
  } finally {
    if (timeoutId) {
      window.clearTimeout(timeoutId);
    }
  }
}

export async function readJsonResponse(response: Response): Promise<unknown> {
  const contentType = response.headers.get('content-type') || '';
  if (!contentType.includes('application/json')) {
    return null;
  }

  try {
    return await response.json();
  } catch {
    return null;
  }
}
