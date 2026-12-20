// Many tests start the CLI as separate processes; under load a few took just over vitest's 5 s
// default (seen 2026-12-20 in R4 and U1), so the limit is raised for the whole suite.
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: { testTimeout: 30_000 },
});
