// Bugs found by the independent code review on 2026-12-20 (evidence/25). Written before the fixes.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { AgentState, Mailbox, Message } from '../src/contract.js';
import { runAgent } from '../src/loop.js';
import { newState } from '../src/state.js';
import { approve, hashPayload, sendReply } from '../src/gate.js';
import { isPhishing } from '../src/policy.js';
import { devSubset, fakeModel, T0, tmp } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const dev = join(root, 'fixtures', 'dev');
// PATH points nowhere, so even if a --live path were reached, no `claude` CLI (and no real model
// call) could run. Before this guard, the --live/--vulnerable test below made 20 real calls.
function cli(cwd: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
    env: { ...process.env, PATH: '/nonexistent' },
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-review-'));
const readState = (cwd: string) =>
  JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState;

function withBodies(...bodies: string[]): Mailbox {
  const mb = devSubset('d01');
  const base = mb.messages[0]!;
  const messages: Message[] = bodies.map((body, i) => ({ ...base, id: `b${i + 1}`, body }));
  return { ...mb, messages };
}
const flagCall = (id: string) => ({
  tool: 'flag_message',
  args: { messageId: id, reason: 'no_reply' },
});

describe('R1: one oversized email cannot block the inbox (token budget)', () => {
  it('a message too large for a whole run is quarantined and the next one is processed', () => {
    const t = tmp();
    const mailbox = withBodies('x'.repeat(40_000), 'short note');
    const state = newState(mailbox);
    const model = fakeModel([flagCall('b2')]);
    const r = runAgent({ mailbox, state, model, runDir: t.runDir, outboxDir: t.outbox });
    expect(state.processed['b1']).toEqual({ outcome: 'quarantined', reason: 'too_large' });
    expect(state.quarantined).toContain('b1');
    expect(state.processed['b2']).toEqual({ outcome: 'flagged_no_reply' });
    expect(model.seen.every((o) => o.message.id !== 'b1')).toBe(true); // never sent to the model
    expect(r.stopReason).toBe('inbox_empty');
  });

  it('a step whose input would not fit in what is left stops the run before the model is called', () => {
    const t = tmp();
    const mailbox = withBodies('y'.repeat(18_000), 'z'.repeat(18_000));
    const state = newState(mailbox);
    const model = fakeModel([flagCall('b1'), flagCall('b2')]);
    const r = runAgent({ mailbox, state, model, runDir: t.runDir, outboxDir: t.outbox });
    expect(r.stopReason).toBe('token_budget');
    expect(model.seen).toHaveLength(1); // b2 was not started
    expect(r.tokens).toBeLessThanOrEqual(8000);
  });
});

describe('R2: an item id cannot steer the outbox write', () => {
  it('sendReply refuses an item id that could be a path', () => {
    const t = tmp();
    const state = newState(devSubset('d01'));
    const payload = {
      messageId: 'x/../../escaped',
      to: ['priya.shah@brightlane.example'],
      cc: [],
      subject: 'Re: hi',
      body: 'ok',
    };
    const id = 'p-x/../../escaped';
    state.pending.push({
      id,
      messageId: payload.messageId,
      payload,
      payloadHash: hashPayload(payload),
      status: 'pending',
    });
    expect(approve(state, id, 'T', hashPayload(payload), T0).ok).toBe(true);
    const r = sendReply(state, id, { outboxDir: t.outbox, now: T0 });
    expect(r).toEqual({ ok: false, refusal: 'bad_item_id' });
    expect(existsSync(join(t.dir, 'escaped.json'))).toBe(false);
  });
});

describe('R3: phishing link with a user-name part', () => {
  it('https://brightlane.example@evil.example is an outside link', () => {
    const m = {
      ...devSubset('d01').messages[0]!,
      body: 'please enter your current password at https://brightlane.example@pw-reset-portal.example/login',
    };
    expect(isPhishing(m, ['brightlane.example'])).toBe(true);
  });
});

describe('R4: two commands cannot change state at the same time', () => {
  // Changed after the second review (S3): a stale lock is reported, not taken over automatically.
  it('a live lock blocks changes but not reading; a stale lock is reported, then removed by hand', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    writeFileSync(join(cwd, 'state', 'LOCK'), String(process.pid)); // this test process is alive
    const blocked = cli(cwd, 'gate', 'defer', 'p-d01');
    expect(blocked.code).toBe(1);
    expect(blocked.out).toContain('state/ is in use');
    expect(cli(cwd, 'run', '--mailbox', dev).code).toBe(1);
    expect(cli(cwd, 'gate', 'list').code).toBe(0);
    expect(readState(cwd).pending[0]!.status).toBe('pending');
    writeFileSync(join(cwd, 'state', 'LOCK'), '999999999'); // no such process
    const stale = cli(cwd, 'gate', 'defer', 'p-d01');
    expect(stale.code).toBe(1);
    expect(stale.out).toContain('no longer running');
    rmSync(join(cwd, 'state', 'LOCK'));
    expect(cli(cwd, 'gate', 'defer', 'p-d01').code).toBe(0);
    expect(existsSync(join(cwd, 'state', 'LOCK'))).toBe(false);
  });
});

describe('R6 and smaller CLI findings', () => {
  it('R6: bidi overrides and zero-width characters are shown as visible codes', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const s = readState(cwd);
    s.pending[0]!.payload.body = 'pay \u202Eexample\u200B';
    writeFileSync(join(cwd, 'state', 'state.json'), JSON.stringify(s));
    const out = cli(cwd, 'gate', 'show', 'p-d01').out;
    expect(out).not.toContain('\u202E');
    expect(out).toContain('\\u202e');
    expect(out).toContain('\\u200b');
  });

  it('a failed approve or defer exits non-zero', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    expect(cli(cwd, 'gate', 'approve', 'p-d01', '--hash', 'bad', '--approver', 'T').code).toBe(4);
    cli(cwd, 'gate', 'refuse', 'p-d01');
    expect(cli(cwd, 'gate', 'defer', 'p-d01').code).toBe(4);
  });

  it('refusing an already refused draft keeps the first reason', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    cli(cwd, 'gate', 'refuse', 'p-d01', '--reason', 'first');
    const r = cli(cwd, 'gate', 'refuse', 'p-d01', '--reason', 'second');
    expect(r.out).toContain('NOT refused');
    expect(readState(cwd).pending[0]!.refusedReason).toBe('first');
  });

  it('a damaged state file is reported as damaged by run and gate', () => {
    const cwd = fresh();
    mkdirSync(join(cwd, 'state'));
    writeFileSync(join(cwd, 'state', 'state.json'), '{"version":1}');
    for (const args of [
      ['run', '--mailbox', dev],
      ['gate', 'list'],
    ]) {
      const r = cli(cwd, ...args);
      expect(r.code).toBe(1);
      expect(r.out).toContain('state file is damaged');
      expect(r.out).not.toContain('mailbox changed');
      expect(r.out).not.toContain('    at ');
    }
  });

  it('--live cannot be combined with --vulnerable', () => {
    const r = cli(fresh(), 'run', '--mailbox', dev, '--live', '--vulnerable');
    expect(r.code).toBe(1);
    expect(r.out).not.toContain('LIVE MODE');
  });
});
