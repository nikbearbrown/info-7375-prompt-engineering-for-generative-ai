import type { NextConfig } from "next";

// Where /api/* is proxied. Rewrites are resolved at build time (written into .next/routes-manifest.json),
// so set BACKEND_URL before `next build` (docker-compose passes http://backend:8000 as a build arg).
// WAYPOINT_API is the older name, still honored. Default keeps local dev unchanged.
const API = process.env.BACKEND_URL ?? process.env.WAYPOINT_API ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // The rewrite proxy cuts requests off at 30 s by default (next/dist/server/lib/router-utils/proxy-request.js).
  // A Claude plan with live lookups can take longer, so allow 3 minutes.
  experimental: { proxyTimeout: 180_000 },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API}/api/:path*` }];
  },
};

export default nextConfig;
