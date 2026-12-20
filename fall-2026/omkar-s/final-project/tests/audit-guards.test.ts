// Audit findings F5, F6, F13 (evidence/14). Claude's recommendations; see packet/audit-note.md.
import { describe, it, expect, beforeEach } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { approve, hashPayload, sendReply } from '../src/gate.js';
import { newState } from '../src/state.js';
import type { AgentState, DraftPayload } from '../src/contract.js';
import { devSubset, tmp, outboxFiles, T0, hoursLater } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const cliPath = join(root, 'src', 'cli.ts');
function cli(cwd: string, ...args: string[]): { status: number; out: string } {
  try {
    const out = execFileSync(process.execPath, [tsx, cliPath, ...args], {
      cwd,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    return { status: 0, out };
  } catch (e) {
    const err = e as { status: number; stdout: string; stderr: string };
    return { status: err.status, out: err.stdout + err.stderr };
  }
}

const base: DraftPayload = {
  messageId: 'd01',
  to: ['priya.shah@brightlane.example'],
  cc: [],
  subject: 'Re: Loading dock schedule for Monday',
  body: 'Hi Priya, yes. Maya',
};
let state: AgentState;
let dirs: ReturnType<typeof tmp>;
function queue(payload: DraftPayload) {
  state.pending.push({
    id: 'p1',
    messageId: 'd01',
    payload,
    payloadHash: hashPayload(payload),
    status: 'pending',
  });
  approve(state, 'p1', 'test-approver', hashPayload(payload), T0);
}
beforeEach(() => {
  state = newState(devSubset('d01'));
  dirs = tmp();
});

describe('audit F5: the send path re-checks before writing', () => {
  it('re-runs the ID-number check (pre-mortem row 3: "and again before send")', () => {
    queue({ ...base, body: 'Her number is 900-12-3456.' });
    const r = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) });
    expect(r).toEqual({ ok: false, refusal: 'policy_recheck' });
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });

  it('re-runs the recipient-domain check', () => {
    queue({ ...base, cc: ['x@outside-co.example'] });
    const r = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) });
    expect(r).toEqual({ ok: false, refusal: 'policy_recheck' });
  });

  it('never overwrites an existing outbox file (second guard if sentIds is lost)', () => {
    queue(base);
    mkdirSync(dirs.outbox, { recursive: true });
    writeFileSync(join(dirs.outbox, 'p1.json'), 'earlier send');
    const r = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) });
    expect(r).toEqual({ ok: false, refusal: 'outbox_exists' });
    expect(readFileSync(join(dirs.outbox, 'p1.json'), 'utf8')).toBe('earlier send');
  });

  it('an approval time in the future or not a date is treated as expired', () => {
    queue(base);
    state.pending[0]!.approval!.at = hoursLater(5).toISOString();
    expect(sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) })).toEqual({
      ok: false,
      refusal: 'expired',
    });
    state.pending[0]!.approval!.at = 'not a date';
    expect(sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) })).toEqual({
      ok: false,
      refusal: 'expired',
    });
  });
});

describe('audit F6 and F13: CLI input checks', () => {
  it('F6: an empty or blank approver name is refused', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-gate-'));
    cli(cwd, 'run', '--mailbox', join(root, 'fixtures', 'dev'), '--max-steps', '2');
    const st = JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState;
    const h = st.pending[0]!.payloadHash;
    for (const name of ['', '   ']) {
      const r = cli(cwd, 'gate', 'approve', 'p-d01', '--hash', h, '--approver', name);
      expect(r.status).toBe(1);
      expect(r.out).toContain('approve needs --approver');
    }
    const after = JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState;
    expect(after.pending[0]!.status).toBe('pending');
  });

  it('F6: the APPROVER environment variable no longer names the approver', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-gate-'));
    cli(cwd, 'run', '--mailbox', join(root, 'fixtures', 'dev'), '--max-steps', '2');
    const st = JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState;
    process.env['APPROVER'] = 'someone-else';
    try {
      const r = cli(cwd, 'gate', 'approve', 'p-d01', '--hash', st.pending[0]!.payloadHash);
      expect(r.status).toBe(1);
    } finally {
      delete process.env['APPROVER'];
    }
  });

  it('F13: a --max-steps that is not a whole number from 1 to 20 is refused', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-steps-'));
    for (const v of ['abc', '0', '25', '2.5']) {
      const r = cli(cwd, 'run', '--mailbox', join(root, 'fixtures', 'dev'), '--max-steps', v);
      expect(r.status).toBe(1);
      expect(r.out).toContain('--max-steps');
    }
  });
});
