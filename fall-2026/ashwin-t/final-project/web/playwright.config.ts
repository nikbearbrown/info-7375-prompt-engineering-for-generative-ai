import { defineConfig } from "@playwright/test";

/**
 * Drives the real console against the real adapter against the real evidence
 * tree. Nothing is stubbed: a navigation test that mocks the API would pass
 * while the thing it is meant to prove -- that this interface reports what is
 * actually on disk -- was broken.
 *
 * Both servers must already be running (`scripts/dev-ui.sh`). Playwright is
 * deliberately not starting them: the adapter is read-only, but a test runner
 * that launches a server over preserved evidence is one config change away
 * from launching something that is not.
 */
export default defineConfig({
  testDir: "./e2e",
  outputDir: "./test-results",
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: process.env.TRACECASE_UI ?? "http://localhost:5173",
    // Use the Chrome already on this machine rather than downloading one.
    channel: process.env.TRACECASE_BROWSER_PATH ? undefined : "chrome",
    launchOptions: { executablePath: process.env.TRACECASE_BROWSER_PATH },
    colorScheme: "dark",
    screenshot: "off",
  },
});
