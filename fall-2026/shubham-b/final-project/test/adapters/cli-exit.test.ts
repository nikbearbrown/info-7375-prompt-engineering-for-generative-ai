/**
 * The process ends when the run ends, even though the scanner's shared Chromium is running.
 * Regression for the post-fix PF-04 run of 2026-12-20: `a11yproof --run` printed its last line and then did not
 * exit, because nothing closed the shared browser. Each case starts a child process that launches the shared
 * browser the way the scanner does, then ends the way the entry point does (src/cli/finish.ts).
 * Each child carries an unref'd watchdog: it cannot keep the process alive itself, so it fires only when
 * something else does. It then prints STILL ALIVE, closes the browser and exits 7, so no process is left behind.
 * Opt-in with A11YPROOF_ADAPTER_BROWSER=1. No model, no network beyond the browser's own start.
 */
import { spawnSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { BROWSER_TESTS, tempDir } from './helpers';

const ROOT = resolve(__dirname, '../..');
const TSX = join(ROOT, 'node_modules/.bin/tsx');

/** Writes and runs a child script; returns its exit status and output. */
function child(body: string) {
  const file = join(tempDir('cli-exit'), 'child.mts');
  const src = (p: string) => JSON.stringify(join(ROOT, p));
  writeFileSync(
    file,
    [
      `const { launchBrowser, closeBrowser } = await import(${src('src/adapters/browser-common.ts')});`,
      `const { runThenClose } = await import(${src('src/cli/finish.ts')});`,
      `setTimeout(() => { console.log('STILL ALIVE'); closeBrowser().finally(() => process.exit(7)); }, 4000).unref();`,
      `await launchBrowser({});`,
      `console.log('browser launched');`,
      body,
    ].join('\n'),
  );
  const r = spawnSync(TSX, [file], { cwd: ROOT, timeout: 60_000, encoding: 'utf8' });
  return { status: r.status, stdout: r.stdout, stderr: r.stderr };
}

describe.skipIf(!BROWSER_TESTS)('the entry point exits when the run ends', () => {
  it('control: with the shared browser left open, the process does not exit by itself', () => {
    const r = child(`console.log('run ended');`);
    expect(r.stdout).toContain('run ended');
    expect(r.stdout).toContain('STILL ALIVE');
    expect(r.status).toBe(7);
  });

  it('a run that returns: the browser is closed and the process exits with status 0', () => {
    const r = child(`const out = await runThenClose(async () => 'result', closeBrowser, (m) => console.error(m));\nconsole.log('run ended: ' + out);`);
    expect(r.stdout).not.toContain('STILL ALIVE');
    expect(r.status).toBe(0);
    expect(r.stdout).toContain('run ended: result');
    expect(r.stderr).not.toContain('could not close the browser');
  });

  // An unhandled error ends a process even with the browser open, so this case checks the exit and the error;
  // that close also runs on this path is checked in test/cli-finish.test.ts.
  it('a run that throws: the run’s error is reported and the process exits with status 1, without the watchdog', () => {
    const r = child(`await runThenClose(async () => { throw new Error('run failed on purpose'); }, closeBrowser, (m) => console.error(m));`);
    expect(r.stdout).not.toContain('STILL ALIVE');
    expect(r.status).toBe(1);
    expect(r.stderr).toContain('run failed on purpose');
    expect(r.stderr).not.toContain('could not close the browser');
  });
});
