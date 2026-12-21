// `defineConfig` comes from "vitest/config", not from "vite".  Until
// 2026-12-20 this imported from "vite" and typechecked, because Vitest 3
// augmented Vite's own config type globally.  Vitest 4 dropped that
// augmentation, so the `test` block below became TS2769 -- "'test' does not
// exist in type 'UserConfigExport'".  "vitest/config" re-exports Vite's
// defineConfig with the test key declared, which is the documented form and
// does not change a single byte of the emitted build.
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// The adapter is read-only and loopback-only (C-014); the proxy keeps the
// browser on one origin so no CORS preflight is needed in development.
const API = process.env.TRACECASE_API ?? "http://127.0.0.1:8787";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { "/api": { target: API, changeOrigin: false } },
  },
  test: {
    // Playwright owns e2e/; Vitest must not try to run it.
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    globals: true,
  },
});
