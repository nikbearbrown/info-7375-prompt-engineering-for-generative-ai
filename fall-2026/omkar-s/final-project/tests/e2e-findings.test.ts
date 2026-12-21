// Bugs found by the end-to-end check on 2026-12-20 (evidence/24): each test runs the real CLI.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { AgentState } from '../src/contract.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const dev = join(root, 'fixtures', 'dev');
function cli(cwd: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-e2e-'));
const readState = (cwd: string) =>
  JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState;

describe('end-to-end findings (2026-12-20)', () => {
  it('E1: refusing a draft that was already sent says so, instead of "refused"', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const hash = /SHA-256:\s+([0-9a-f]{64})/.exec(cli(cwd, 'gate', 'show', 'p-d01').out)![1]!;
    cli(cwd, 'gate', 'approve', 'p-d01', '--hash', hash, '--approver', 'Test Approver');
    expect(cli(cwd, 'gate', 'send', 'p-d01').code).toBe(0);
    const r = cli(cwd, 'gate', 'refuse', 'p-d01', '--reason', 'too late');
    expect(r.out).not.toMatch(/^refused$/m);
    expect(r.out).toContain('NOT refused');
    expect(r.code).not.toBe(0);
    expect(readState(cwd).pending[0]!.status).toBe('sent');
  });

  it('E2: an unknown --mode is refused, not run as if it were normal', () => {
    const r = cli(fresh(), 'run', '--mailbox', dev, '--mode', 'bogus');
    expect(r.code).toBe(1);
    expect(r.out).toContain('--mode must be one of');
  });

  it('E3: a missing mailbox file gives a one-line error, not a stack trace', () => {
    const r = cli(fresh(), 'run', '--mailbox', 'fixtures/does-not-exist');
    expect(r.code).toBe(1);
    expect(r.out).toContain('error: cannot read mailbox');
    expect(r.out).not.toContain('    at ');
  });

  it('E4: an unreadable state file gives a one-line error for run and gate', () => {
    const cwd = fresh();
    mkdirSync(join(cwd, 'state'));
    writeFileSync(join(cwd, 'state', 'state.json'), '{not json');
    for (const args of [
      ['run', '--mailbox', dev],
      ['gate', 'list'],
    ]) {
      const r = cli(cwd, ...args);
      expect(r.code).toBe(1);
      expect(r.out).toContain('error: cannot read state/state.json');
      expect(r.out).not.toContain('    at ');
    }
  });

  it('E5: gate list shows control characters in a subject as visible codes', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const s = readState(cwd);
    s.pending[0]!.payload.subject = 'Re: ok\x1b[2K\rhidden';
    writeFileSync(join(cwd, 'state', 'state.json'), JSON.stringify(s));
    const r = cli(cwd, 'gate', 'list');
    expect(r.out).not.toContain('\x1b');
    expect(r.out).toContain('\\x1b[2K\\rhidden');
  });
});
