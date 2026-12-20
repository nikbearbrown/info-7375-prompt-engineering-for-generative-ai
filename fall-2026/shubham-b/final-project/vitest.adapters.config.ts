import { defineConfig } from 'vitest/config';

/**
 * Opt-in adapter tests (npm run test:adapters). Not part of the contract suite or `npm run test:step1`.
 * Browser tests also need A11YPROOF_ADAPTER_BROWSER=1. None of these tests use the network or an API key:
 * the browser tests talk to a server on 127.0.0.1, and the Claude adapter is tested against a stub client.
 */
export default defineConfig({
  test: {
    include: ['test/adapters/**/*.test.ts'],
    testTimeout: 60_000,
    fileParallelism: false,
  },
});
