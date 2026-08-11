const connectSrc = ["'self'"];

function addOriginFromUrl(rawUrl) {
  if (!rawUrl) {
    return;
  }

  try {
    connectSrc.push(new URL(rawUrl).origin);
  } catch {
    // Ignore invalid env URLs during local builds.
  }
}

addOriginFromUrl(process.env.NEXT_PUBLIC_API_BASE_URL);
addOriginFromUrl(process.env.NEXT_PUBLIC_SUPABASE_URL);

if (process.env.NEXT_PUBLIC_SUPABASE_URL) {
  try {
    const supabaseHost = new URL(process.env.NEXT_PUBLIC_SUPABASE_URL).host;
    connectSrc.push(`wss://${supabaseHost}`);
  } catch {
    // Ignore invalid Supabase URL during local builds.
  }
}

const contentSecurityPolicy = [
  "default-src 'self'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  "object-src 'self' blob:",
  "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
  "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
  "img-src 'self' data: blob: https://launchpadly.co https://smollaunch.com https://listmysaas.xyz https://tools.launchllama.co",
  "frame-src 'self' blob:",
  "font-src 'self' data: https://fonts.gstatic.com",
  `connect-src ${Array.from(new Set(connectSrc)).join(' ')}`,
].join('; ');

/** @type {import('next').NextConfig} */
const nextConfig = {
  async headers() {
    return [
      {
        source: '/:path*',
        headers: [
          { key: 'X-Frame-Options', value: 'DENY' },
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
          { key: 'Content-Security-Policy', value: contentSecurityPolicy },
        ],
      },
    ];
  },
};

export default nextConfig;
