import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

// Production build: plain static files in out/ (no Node server). The browser
// calls the Go API at NEXT_PUBLIC_API_URL.
// Dev server only: /v1/* goes through a proxy to the public API, so local work
// needs no CORS change on the API.
const DEFAULT_API = "https://api-production-3e0814a7.up.railway.app";

export default function config(phase: string): NextConfig {
  const base: NextConfig = {
    reactStrictMode: true,
    poweredByHeader: false,
    // Do not write AGENTS.md files into the repo.
    agentRules: false,
    experimental: { agentUpgrade: false },
  };
  if (phase === PHASE_DEVELOPMENT_SERVER) {
    const target = process.env.REMINX_API_PROXY ?? DEFAULT_API;
    return {
      ...base,
      // gzip holds back the chat event stream until the end; no compression in dev.
      compress: false,
      async rewrites() {
        const history = process.env.REMINX_HISTORY_PROXY;
        return [
          ...(history ? [{ source: "/v1/routes/history", destination: `${history}/v1/routes/history` }] : []),
          { source: "/v1/:path*", destination: `${target}/v1/:path*` },
        ];
      },
    };
  }
  return { ...base, output: "export", images: { unoptimized: true } };
}
