const ALLOWED_EXACT_PATHS = new Set([
  '/',
  '/postings',
  '/account',
  '/admin',
  '/compare',
  '/resume',
  '/processing',
  '/report',
]);

const ALLOWED_PATH_PREFIXES = ['/report/', '/processing/'];

function normalizeCandidate(raw: string): string | null {
  const trimmed = raw.trim();
  if (!trimmed) {
    return null;
  }

  let value = trimmed.startsWith('/') ? trimmed : `/${trimmed.replace(/^\/+/, '')}`;

  try {
    value = decodeURIComponent(value);
  } catch {
    return null;
  }

  if (!value.startsWith('/') || value.startsWith('//')) {
    return null;
  }

  const pathname = value.split('?')[0] ?? value;
  if (!pathname.startsWith('/') || /[:\\@]/.test(pathname)) {
    return null;
  }

  if (ALLOWED_EXACT_PATHS.has(pathname)) {
    return value;
  }

  for (const prefix of ALLOWED_PATH_PREFIXES) {
    if (pathname.startsWith(prefix)) {
      return value;
    }
  }

  return null;
}

/** Resolve a safe in-app redirect target from auth ?next= query values. */
export function resolveAuthRedirectPath(
  raw: string | string[] | undefined,
  fallback = '/',
): string {
  const candidate = Array.isArray(raw) ? raw[0] : raw;
  if (typeof candidate !== 'string') {
    return fallback;
  }

  return normalizeCandidate(candidate) ?? fallback;
}
