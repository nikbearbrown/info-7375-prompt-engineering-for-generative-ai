#!/usr/bin/env node
/**
 * The step gate: "the tests run, and they are all green".
 *
 * Runs `tsc --noEmit` (so type-level assertions are enforced), then the whole suite once and checks:
 *   1. every suite loads (no import or syntax error hiding tests),
 *   2. no test is skipped or todo (skipped tests hide gaps),
 *   3. no test fails.
 *
 * Exit 0 = everything is green. Exit 1 = something is not. Print the culprits.
 *
 * (In step 1 this script also required every red test to be red because a stub threw NOT_IMPLEMENTED.
 * That check, and the stubs, were removed in step 2.)
 *
 *   npm run test:step1
 */
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync } from 'node:fs';
import { basename } from 'node:path';

const dir = '.red-check';
const resultPath = `${dir}/result.json`;

// Type checks are part of the gate: expectTypeOf assertions are no-ops under plain vitest.
const tsc = spawnSync(process.execPath, ['node_modules/typescript/bin/tsc', '--noEmit'], { encoding: 'utf8' });
if (tsc.status !== 0) {
  console.error('tsc --noEmit failed. The code or the tests do not type-check:\n');
  console.error(tsc.stdout, tsc.stderr);
  process.exit(1);
}

rmSync(dir, { recursive: true, force: true });
mkdirSync(dir, { recursive: true });

// Run exactly the default suite, with the same config as `npm test`, so adapter tests (opt-in) stay out.
const vitest = spawnSync(
  process.execPath,
  ['node_modules/vitest/vitest.mjs', 'run', '--reporter=json', `--outputFile=${resultPath}`],
  { encoding: 'utf8' },
);

if (!existsSync(resultPath)) {
  console.error('vitest produced no result file. Output follows.\n');
  console.error(vitest.stdout, vitest.stderr);
  process.exit(1);
}

const result = JSON.parse(readFileSync(resultPath, 'utf8'));
const problems = [];
const perFile = [];

for (const file of result.testResults) {
  const tests = file.assertionResults ?? [];
  const failed = tests.filter((t) => t.status === 'failed');
  const passed = tests.filter((t) => t.status === 'passed').length;
  perFile.push({ file: basename(file.name), passed, failed: failed.length });
  if (tests.length === 0 && file.status === 'failed') {
    problems.push(`${basename(file.name)}: the suite did not load (${(file.message ?? '').split('\n')[0]})`);
  }
  for (const t of failed) problems.push(`red: ${basename(file.name)} > ${t.fullName ?? t.title}`);
}

if (result.numPendingTests > 0 || result.numTodoTests > 0) {
  problems.push(`${result.numPendingTests} skipped and ${result.numTodoTests} todo tests: none are allowed`);
}

const pad = (s, n) => String(s).padEnd(n);
console.log('\nA11yProof: contract tests\n');
console.log(`${pad('file', 34)}${pad('green', 8)}red`);
for (const f of perFile.sort((a, b) => a.file.localeCompare(b.file))) {
  console.log(`${pad(f.file, 34)}${pad(f.passed, 8)}${f.failed}`);
}
console.log(`${pad('TOTAL', 34)}${pad(result.numPassedTests, 8)}${result.numFailedTests}\n`);

if (problems.length > 0) {
  console.error('PROBLEMS:');
  for (const p of problems) console.error(`  - ${p}`);
  process.exit(1);
}

console.log('All tests are green.');
