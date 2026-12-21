import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    include: ['test/**/*.test.ts'],
    // Pure logic only: no browser, no network, no API key. Fail fast on hangs.
    // Adapter tests live in test/adapters/ and are opt-in (see docs/STEP-2.md); they are not run here.
    exclude: ['test/adapters/**', 'node_modules/**'],
    testTimeout: 5_000,
  },
});
