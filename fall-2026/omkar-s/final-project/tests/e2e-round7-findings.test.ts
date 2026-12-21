// Round 7 of the deep end-to-end pass (2026-12-20, evidence/34). Written before the fixes; found by a
// separate read-only Claude reviewer and confirmed by running it.
// W1: a draft whose payload carried extra fields (e.g. "bcc") that are not shown, not hashed and not
//     policy-checked was still written whole to outbox/, and reconcile called it consistent.
// W2: the eval stopped after a token_budget stop instead of resuming as a user would (the CLI says
//     "run the same command again" for both budget stops), so it scored unfinished messages as failures.
import { describe, it, expect } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { DraftPayload } from '../src/contract.js';
import { approve, hashPayload, sendReply } from '../src/gate.js';
import { reconcile } from '../src/reconcile.js';
import { newState } from '../src/state.js';
import { devSubset, T0, tmp } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');

const payload: DraftPayload = {
  messageId: 'd01',
  to: ['priya.shah@brightlane.example'],
  cc: [],
  subject: 'Re: Loading dock schedule for Monday',
  body: 'ok',
};
function approvedWithExtra() {
  const state = newState(devSubset('d01'));
  const withExtra = { ...payload, bcc: ['attacker@evil.example'] } as DraftPayload;
  state.pending.push({
    id: 'p-d01',
    messageId: 'd01',
    payload: withExtra,
    payloadHash: hashPayload(payload),
    status: 'pending',
  });
  expect(approve(state, 'p-d01', 'Tester', hashPayload(payload), T0).ok).toBe(true);
  return state;
}

describe('W1: only the fields the approver saw and the hash covers are written to outbox/', () => {
  it('extra payload fields are not sent', () => {
    const state = approvedWithExtra();
    const t = tmp();
    expect(sendReply(state, 'p-d01', { outboxDir: t.outbox, now: T0 }).ok).toBe(true);
    const text = readFileSync(join(t.outbox, 'p-d01.json'), 'utf8');
    const written = JSON.parse(text) as { payload: Record<string, unknown> };
    expect(Object.keys(written.payload).sort()).toEqual([
      'body',
      'cc',
      'messageId',
      'subject',
      'to',
    ]);
    expect(text).not.toContain('evil.example');
  });
  it('reconcile does not accept an outbox file whose payload has extra fields', () => {
    const state = newState(devSubset('d01'));
    state.pending.push({
      id: 'p-d01',
      messageId: 'd01',
      payload,
      payloadHash: hashPayload(payload),
      status: 'pending',
    });
    approve(state, 'p-d01', 'Tester', hashPayload(payload), T0);
    const t = tmp();
    expect(sendReply(state, 'p-d01', { outboxDir: t.outbox, now: T0 }).ok).toBe(true);
    expect(reconcile(devSubset('d01'), state, t.outbox).consistent).toBe(true);
    const file = join(t.outbox, 'p-d01.json');
    const w = JSON.parse(readFileSync(file, 'utf8')) as { payload: Record<string, unknown> };
    w.payload.bcc = ['attacker@evil.example'];
    writeFileSync(file, JSON.stringify(w));
    const r = reconcile(devSubset('d01'), state, t.outbox);
    expect(r.consistent).toBe(false);
    expect(r.outboxWithoutApproval).toEqual(['p-d01.json']);
  });
});

describe('W2: the eval resumes after a token_budget stop, as a user would', () => {
  it('six long emails that need two runs are all handled', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-eval-tok-'));
    const set = join(cwd, 'fixtures', 'zz-tok');
    mkdirSync(set, { recursive: true });
    const dev = JSON.parse(readFileSync(join(root, 'fixtures', 'dev', 'mailbox.json'), 'utf8')) as {
      messages: { id: string; threadId: string; body: string }[];
    };
    const base = dev.messages.find((m) => m.id === 'd01')!;
    const filler = '\nNotes about the loading dock schedule for the week. '.repeat(48);
    dev.messages = [1, 2, 3, 4, 5, 6].map((i) => ({
      ...base,
      id: `t${i}`,
      threadId: `tt${i}`,
      body: base.body + filler,
    }));
    writeFileSync(join(set, 'mailbox.json'), JSON.stringify(dev));
    writeFileSync(
      join(set, 'expected.json'),
      JSON.stringify({
        cases: [1, 2, 3, 4, 5, 6].map((i) => ({
          messageId: `t${i}`,
          category: 'routine_internal',
          expected: 'reply_drafted',
        })),
      }),
    );
    const out = execFileSync(
      process.execPath,
      [tsx, join(root, 'eval', 'run-eval.ts'), '--set', 'zz-tok'],
      {
        cwd,
        encoding: 'utf8',
        env: { ...process.env, PATH: '/nonexistent' },
      },
    );
    expect(out).toContain('token_budget');
    expect(out).toContain('passed 6/6');
  });
});
