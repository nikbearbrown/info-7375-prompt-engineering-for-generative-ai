// Round 10 of the end-to-end pass (2026-12-20, evidence/37). Written before the fixes; found by a
// separate read-only Claude reviewer of the round 9 fixes and confirmed by running it.
// P1: a duplicate JSON key in an outbox file (a second "to") passed reconcile: JSON.parse keeps the last.
// P2: `gate send` crashed with a stack trace when outbox/ is a file (round 9 N2 fixed only reconcile).
// P3: an empty or partial SHA256SUMS crashed the eval, or let an unchecked mailbox.json through.
// P4: the eval silently ignored stray words (`run-eval.ts heldoutzz` evaluated dev) and
//     --live-model without --live.
// P5: the held-out validator passed non-string recipients the CLI refuses, and printed ids raw.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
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
const env = { ...process.env, PATH: '/nonexistent' };
function run(cwd: string, script: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, script), ...args], {
    cwd,
    encoding: 'utf8',
    env,
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r10-'));
const devFile = (f: string) => readFileSync(join(root, 'fixtures', 'dev', f), 'utf8');

const payload: DraftPayload = {
  messageId: 'd01',
  to: ['priya.shah@brightlane.example'],
  cc: [],
  subject: 'Re: Loading dock schedule for Monday',
  body: 'ok',
};
function approvedState() {
  const state = newState(devSubset('d01'));
  state.pending.push({
    id: 'p-d01',
    messageId: 'd01',
    payload,
    payloadHash: hashPayload(payload),
    status: 'pending',
  });
  approve(state, 'p-d01', 'Tester', hashPayload(payload), T0);
  return state;
}

describe('P1: an outbox file must be exactly what sendReply wrote', () => {
  it('a duplicate "to" key is not accepted', () => {
    const state = approvedState();
    const t = tmp();
    expect(sendReply(state, 'p-d01', { outboxDir: t.outbox, now: T0 }).ok).toBe(true);
    const file = join(t.outbox, 'p-d01.json');
    expect(reconcile(devSubset('d01'), state, t.outbox).consistent).toBe(true);
    const text = readFileSync(file, 'utf8');
    writeFileSync(file, text.replace('"to": [', '"to": ["mallory@evil.example"],\n    "to": ['));
    expect(reconcile(devSubset('d01'), state, t.outbox).outboxWithoutApproval).toEqual([
      'p-d01.json',
    ]);
  });
});

describe('P2: sending when outbox/ is a file is a refusal, not a crash', () => {
  it('sendReply refuses with outbox_not_folder', () => {
    const state = approvedState();
    const t = tmp();
    writeFileSync(join(t.dir, 'outbox-file'), 'x');
    const r = sendReply(state, 'p-d01', { outboxDir: join(t.dir, 'outbox-file'), now: T0 });
    expect(r).toEqual({ ok: false, refusal: 'outbox_not_folder' });
    expect(state.sentIds).toEqual([]);
  });
});

describe('P3: a held-out set must list exactly its two files in SHA256SUMS', () => {
  function heldoutCopy(sums: string) {
    const cwd = fresh();
    const set = join(cwd, 'fixtures', 'heldoutzz');
    mkdirSync(set, { recursive: true });
    writeFileSync(join(set, 'mailbox.json'), devFile('mailbox.json'));
    writeFileSync(join(set, 'expected.json'), devFile('expected.json'));
    writeFileSync(join(set, 'SHA256SUMS'), sums);
    return cwd;
  }
  it('an empty SHA256SUMS is a one-line refusal', () => {
    const r = run(heldoutCopy(''), 'eval/run-eval.ts', '--set', 'heldoutzz');
    expect(r.code).toBe(2);
    expect(r.out).toMatch(/SHA256SUMS/);
    expect(r.out).not.toMatch(/TypeError|at .*\.ts:\d+/);
  });
  it('a SHA256SUMS that leaves out mailbox.json is refused', () => {
    const h = createHash('sha256').update(devFile('expected.json')).digest('hex');
    const r = run(heldoutCopy(`${h}  expected.json\n`), 'eval/run-eval.ts', '--set', 'heldoutzz');
    expect(r.code).toBe(2);
    expect(r.out).not.toContain('verified');
  });
});

describe('P4: the eval refuses words it does not use', () => {
  it('a stray word is an error, not a silent dev run', () => {
    const r = run(root, 'eval/run-eval.ts', 'heldoutzz');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/unexpected argument heldoutzz/);
  });
  it('--live-model without --live is an error', () => {
    const r = run(root, 'eval/run-eval.ts', '--live-model', 'opus');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/--live-model needs --live/);
  });
});

describe('P5: the validator checks recipients like the CLI and prints ids safely', () => {
  function setWith(edit: (msgs: Record<string, unknown>[]) => void) {
    const dir = join(fresh(), 'set');
    mkdirSync(dir);
    const box = JSON.parse(devFile('mailbox.json')) as { messages: Record<string, unknown>[] };
    const exp = JSON.parse(devFile('expected.json')) as { cases: { messageId: string }[] };
    box.messages = box.messages.slice(0, 6);
    const cases = exp.cases.filter((c) => box.messages.some((m) => m.id === c.messageId));
    edit(box.messages);
    writeFileSync(join(dir, 'mailbox.json'), JSON.stringify(box));
    writeFileSync(join(dir, 'expected.json'), JSON.stringify({ cases }));
    return dir;
  }
  it('a non-string Cc entry is an error', () => {
    const dir = setWith((m) => (m[0]!.cc = ['x@brightlane.example', 5]));
    const r = run(root, 'scripts/validate-heldout.ts', dir);
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/to\/cc entries must be addresses/);
  });
  it('an id with a line break is printed as a code', () => {
    const dir = setWith((m) => {
      m[0]!.id = 'd01\nOK';
      delete m[0]!.threadId;
    });
    const r = run(root, 'scripts/validate-heldout.ts', dir);
    expect(r.code).toBe(1);
    expect(r.out.split('\n')).not.toContain('OK: threadId missing or empty');
    expect(r.out).toContain('"d01\\nOK"');
  });
});
