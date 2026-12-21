// Round 12 of the end-to-end pass (2026-12-20, evidence/42). Written before the fixes; found by a
// separate read-only Claude reviewer of the round 11 fixes and confirmed by running it.
// S1: `eval --out newfolder/` (a folder that does not exist yet) still ran the whole eval and then
//     crashed with no report (the Q1 fix caught only an existing folder); `--out file/eval.json`
//     where `file` is a file gave a stack trace.
// S2: forgetting `--` after `npm run agent` now said only "unexpected argument fixtures/dev".
// S3: `gate list` and `gate review` accepted an extra word without a word.
// S5: found by the round 12 full pass (evidence/41): with Q2, `gate approve p-d01 --hash --approver T`
//     (an empty hash) said "unexpected argument T" instead of "--hash needs a value".
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const env = { ...process.env, PATH: '/nonexistent' };
const dev = join(root, 'fixtures', 'dev');
function run(cwd: string, script: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, script), ...args], {
    cwd,
    encoding: 'utf8',
    env,
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r12-'));

describe('S1: every bad --out is refused before the eval runs', () => {
  it('a new folder written with a trailing slash', () => {
    const target = join(fresh(), 'zz2') + '/';
    const r = run(root, 'eval/run-eval.ts', '--out', target);
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/is a folder/);
    expect(r.out).not.toContain('passed');
  });
  it('a path whose parent is a file', () => {
    const cwd = fresh();
    writeFileSync(join(cwd, 'zzf'), 'x');
    const r = run(root, 'eval/run-eval.ts', '--out', join(cwd, 'zzf', 'eval.json'));
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/cannot create the folder for --out/);
    expect(r.out).not.toMatch(/EEXIST|at .*\.ts:\d+/);
    expect(existsSync(join(cwd, 'zzf', 'eval.json'))).toBe(false);
  });
});

describe('S2: an unexpected word says where options go', () => {
  it('a mailbox path without --mailbox (as when `--` is forgotten after npm run)', () => {
    const r = run(fresh(), 'src/cli.ts', 'run', dev);
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/options go after `--`/);
  });
});

describe('S3: gate list and gate review take no item id', () => {
  it('gate list with an extra word', () => {
    const cwd = fresh();
    run(cwd, 'src/cli.ts', 'run', '--mailbox', dev, '--max-steps', '2');
    for (const sub of ['list', 'review']) {
      const r = run(cwd, 'src/cli.ts', 'gate', sub, 'extra');
      expect(r.code).toBe(1);
      expect(r.out).toMatch(/unexpected argument extra/);
    }
  });
});

describe('S5: a missing option value is reported as such, not as an extra word', () => {
  it('gate approve with an empty --hash', () => {
    const cwd = fresh();
    run(cwd, 'src/cli.ts', 'run', '--mailbox', dev, '--max-steps', '2');
    const r = run(cwd, 'src/cli.ts', 'gate', 'approve', 'p-d01', '--hash', '--approver', 'T');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/--hash needs a value/);
  });
});
