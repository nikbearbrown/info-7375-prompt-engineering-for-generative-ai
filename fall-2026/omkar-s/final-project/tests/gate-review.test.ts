// Finding from Omkar's first human gate session (evidence/22): typing "approve" instead of "a" was
// silently treated as a skip. Fix (Omkar's decision, 2026-12-20): an answer the prompt does not
// understand is refused and asked again, full words are accepted, and every choice is confirmed.
import { describe, it, expect } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { AgentState } from '../src/contract.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
// Deep pass V1d: review needs a terminal for its output; these tests read it through a pipe.
const NOT_TTY = '--output-not-terminal';
const cli = (cwd: string, input: string, ...args: string[]) =>
  execFileSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    input,
    encoding: 'utf8',
  });

function oneDraft(): string {
  const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-review-'));
  cli(cwd, '', 'run', '--mailbox', join(root, 'fixtures', 'dev'), '--max-steps', '2');
  return cwd;
}
const status = (cwd: string) =>
  (JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState).pending[0]!
    .status;

describe('gate review: unclear answers are never silent', () => {
  it('an answer it does not understand is refused and asked again', () => {
    const cwd = oneDraft();
    const out = cli(
      cwd,
      'yes please\na\n',
      'gate',
      'review',
      '--approver',
      'Test Approver',
      NOT_TTY,
    );
    expect(out).toContain('not understood: "yes please"');
    expect(out).toContain('→ approved');
    expect(status(cwd)).toBe('approved');
  });

  it('the full word "approve" works like "a"', () => {
    const cwd = oneDraft();
    const out = cli(cwd, 'approve\n', 'gate', 'review', '--approver', 'Test Approver', NOT_TTY);
    expect(out).toContain('→ approved');
    expect(status(cwd)).toBe('approved');
  });

  it('skip and refuse are confirmed out loud', () => {
    const skipCwd = oneDraft();
    expect(cli(skipCwd, 's\n', 'gate', 'review', '--approver', 'T', NOT_TTY)).toContain(
      '→ skipped (still pending)',
    );
    expect(status(skipCwd)).toBe('pending');
    const refuseCwd = oneDraft();
    expect(
      cli(refuseCwd, 'r\nnot needed\n', 'gate', 'review', '--approver', 'T', NOT_TTY),
    ).toContain('→ refused');
    expect(status(refuseCwd)).toBe('refused');
  });
});
