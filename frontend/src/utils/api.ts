import { getStoredToken, getStoredUser, setAuth } from '../lib/auth';
import { getSupabaseClient } from '../lib/supabase';
import { isSupabaseEmailVerified, isNetworkFetchError } from './supabaseAuth';
import { workflowLog } from './workflowLogger';

export function getApiBaseUrl() {
  return process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8011/api';
}

async function resolveAuthToken(): Promise<string | null> {
  const storedToken = getStoredToken();

  try {
    const supabase = getSupabaseClient();
    const { data } = await supabase.auth.getSession();
    const sessionToken = data.session?.access_token?.trim() || null;
    const sessionUser = data.session?.user;

    if (sessionToken && sessionUser && isSupabaseEmailVerified(sessionUser)) {
      const storedUser = getStoredUser();
      if (storedUser) {
        setAuth(sessionToken, storedUser);
      }
      workflowLog.debug('auth', 'Using Supabase session token', {
        userId: storedUser?.user_id ?? sessionUser.id ?? null,
      });
      return sessionToken;
    }
  } catch (error) {
    workflowLog.warn('auth', 'Supabase session lookup failed; falling back to stored token', {
      error: error instanceof Error ? error.message : String(error),
      hasStoredToken: Boolean(storedToken),
    });
  }

  if (storedToken) {
    workflowLog.debug('auth', 'Using stored session token');
  } else {
    workflowLog.warn('auth', 'No auth token available');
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
      workflowLog.info('auth', 'Session refreshed after 401');
      return sessionToken;
    }
  } catch (error) {
    workflowLog.error('auth', 'Session refresh failed', {
      error: error instanceof Error ? error.message : String(error),
    });
    return null;
  }

  workflowLog.warn('auth', 'Session refresh returned no token');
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
    workflowLog.error('api', 'Blocked unauthenticated request', { path, method: init.method || 'GET' });
    throw new Error('Please sign in to continue.');
  }

  const method = init.method || 'GET';
  const timeoutMs = 20000;
  const controller = init.signal ? null : new AbortController();
  const timeoutId = controller ? window.setTimeout(() => controller.abort(), timeoutMs) : null;

  workflowLog.apiRequest(method, path, { apiBaseUrl: getApiBaseUrl() });

  try {
    const requestInit: RequestInit = {
      ...init,
      signal: init.signal ?? controller?.signal,
    };

    let response = await fetchWithBearer(path, requestInit, token);
    if (response.status === 401) {
      workflowLog.warn('api', 'Received 401; attempting session refresh', { path, method });
      const refreshedToken = await refreshTokenAfterUnauthorized();
      if (refreshedToken && refreshedToken !== token) {
        response = await fetchWithBearer(path, requestInit, refreshedToken);
      }
    }

    workflowLog.apiResponse(method, path, response.status);
    return response;
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      workflowLog.error('api', 'Request timed out', { path, method, timeoutMs });
      throw new Error('Request timed out. Please retry.');
    }
    workflowLog.error('api', 'Request failed', {
      path,
      method,
      error: error instanceof Error ? error.message : String(error),
    });
    if (error instanceof Error && isNetworkFetchError(error.message)) {
      throw new Error('We could not reach Revue. Check your internet connection and try again.');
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
