// Final end-to-end probe (2026-12-20, evidence/29). Written before the fixes.
// U1: reconcile said "consistent" when a sent draft's outbox file was missing.
// U2: `npm run eval -- --set <unknown>` crashed with a stack trace.
// U3: unknown or misspelled options were ignored silently (`--max-step 3` ran 20 steps).
// U4: an approver name could contain a line break or invisible characters.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const dev = join(root, 'fixtures', 'dev');
const env = { ...process.env, PATH: '/nonexistent' }; // no `claude` CLI reachable
function node(cwd: string, script: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, script, ...args], { cwd, encoding: 'utf8', env });
  return { out: r.stdout + r.stderr, code: r.status };
}
const cli = (cwd: string, ...args: string[]) => node(cwd, join(root, 'src', 'cli.ts'), ...args);
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-final-'));
const noTrace = (out: string) => expect(out).not.toContain('    at ');
const hashOf = (cwd: string, id: string) =>
  /SHA-256:\s+([0-9a-f]{64})/.exec(cli(cwd, 'gate', 'show', id).out)?.[1] ?? '';

function withDrafts(): string {
  const cwd = fresh();
  for (let i = 0; i < 3; i++) cli(cwd, 'run', '--mailbox', dev);
  return cwd;
}

describe('U1: a sent draft whose outbox file is missing is not consistent', () => {
  it('reconcile exits 3 and names the item', () => {
    const cwd = withDrafts();
    expect(
      cli(cwd, 'gate', 'approve', 'p-d01', '--hash', hashOf(cwd, 'p-d01'), '--approver', 'T').code,
    ).toBe(0);
    expect(cli(cwd, 'gate', 'send', 'p-d01').code).toBe(0);
    expect(cli(cwd, 'reconcile', '--mailbox', dev).code).toBe(0);
    rmSync(join(cwd, 'outbox', 'p-d01.json'));
    const r = cli(cwd, 'reconcile', '--mailbox', dev);
    expect(r.code).toBe(3);
    expect(r.out).toContain('consistent: FAILED');
    expect(r.out).toMatch(/"sentWithoutOutbox": \[\s*"p-d01"\s*\]/);
  });
});

describe('U2: eval with an unknown set gives a one-line error', () => {
  it('--set bogus', () => {
    const r = node(root, join(root, 'eval', 'run-eval.ts'), '--set', 'bogus');
    expect(r.code).toBe(1);
    expect(r.out).toContain('no fixture set "bogus"');
    noTrace(r.out);
  });
});

describe('U3: unknown options are refused, not ignored', () => {
  it('run --max-step 3 (typo) stops before touching state', () => {
    const cwd = fresh();
    const r = cli(cwd, 'run', '--mailbox', dev, '--max-step', '3');
    expect(r.code).toBe(1);
    expect(r.out).toContain('unknown option --max-step');
    expect(existsSync(join(cwd, 'state'))).toBe(false);
  });
  it('gate and reconcile', () => {
    const cwd = withDrafts();
    const g = cli(cwd, 'gate', 'list', '--bogus');
    expect(g.code).toBe(1);
    expect(g.out).toContain('unknown option --bogus');
    const a = cli(
      cwd,
      'gate',
      'approve',
      'p-d01',
      '--hash',
      hashOf(cwd, 'p-d01'),
      '--aprover',
      'T',
    );
    expect(a.code).toBe(1);
    expect(a.out).toContain('unknown option --aprover');
    const r = cli(cwd, 'reconcile', '--mailbox', dev, '--verbose');
    expect(r.code).toBe(1);
    expect(r.out).toContain('unknown option --verbose');
  });
  it('eval --sett dev (typo)', () => {
    const r = node(root, join(root, 'eval', 'run-eval.ts'), '--sett', 'dev');
    expect(r.code).toBe(1);
    expect(r.out).toContain('unknown option --sett');
  });
  it('the documented options still work', () => {
    const cwd = fresh();
    expect(cli(cwd, 'run', '--mailbox', dev, '--max-steps', '3', '--mode', 'normal').code).toBe(0);
    expect(cli(cwd, 'gate', 'refuse', 'p-d01', '--reason', 'no').code).toBe(0);
    expect(cli(cwd, 'reconcile', '--mailbox', dev).code).toBe(3); // not complete yet
  });
});

describe('U4: the approver name must be plain text', () => {
  for (const [label, name] of [
    ['a line break', 'Bob\nApproved by Alice'],
    ['a right-to-left override', 'Bob\u202eecilA'],
    ['a zero-width space', 'Bo\u200bb'],
  ] as const)
    it(`refuses ${label}`, () => {
      const cwd = withDrafts();
      const r = cli(
        cwd,
        'gate',
        'approve',
        'p-d01',
        '--hash',
        hashOf(cwd, 'p-d01'),
        '--approver',
        name,
      );
      expect(r.code).toBe(1);
      expect(r.out).toContain('approver name');
      expect(cli(cwd, 'gate', 'list').out).toMatch(/p-d01\s+pending/);
    });
  it('the review prompt refuses it too', () => {
    const cwd = withDrafts();
    const r = spawnSync(
      process.execPath,
      [
        tsx,
        join(root, 'src', 'cli.ts'),
        'gate',
        'review',
        '--approver',
        'Bob\u202eX',
        '--output-not-terminal',
      ],
      { cwd, encoding: 'utf8', env, input: 'a\nq\n' },
    );
    expect(r.status).toBe(1);
    expect(cli(cwd, 'gate', 'list').out).toMatch(/p-d01\s+pending/);
  });
  it('an ordinary name with spaces and accents is accepted', () => {
    const cwd = withDrafts();
    const r = cli(
      cwd,
      'gate',
      'approve',
      'p-d01',
      '--hash',
      hashOf(cwd, 'p-d01'),
      '--approver',
      'José Ortiz-Núñez',
    );
    expect(r.code).toBe(0);
  });
});
