// Round 11 of the end-to-end pass (2026-12-20, evidence/40). Written before the fixes; found by a
// separate read-only Claude reviewer of the round 10 fixes and confirmed by running it. The reviewer
// found no bug that a person following the README could hit; these are the small ones it did find.
// Q1: `eval --out <existing folder>` crashed only after the whole run (no report); `--out ""` wrote none.
// Q2: the CLI and the validator ignored extra words (`gate send p-d01 p-d02` sent only p-d01), and
//     `agent --live-model opus` without --live ran ScriptedModel without a word.
// Q3: SHA256SUMS written by `shasum -b` (`*mailbox.json`) or with upper-case hashes was refused as if
//     a file were missing.
// Q4: `gate send` crashed with a stack trace when outbox/ is a broken link or not writable.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import {
  chmodSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  symlinkSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { DraftPayload } from '../src/contract.js';
import { approve, hashPayload, sendReply } from '../src/gate.js';
import { newState } from '../src/state.js';
import { devSubset, T0, tmp } from './helpers.js';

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
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r11-'));
const devFile = (f: string) => readFileSync(join(dev, f), 'utf8');

describe('Q1: eval --out is checked before the run', () => {
  it('an existing folder is refused before anything runs', () => {
    const cwd = fresh();
    const r = run(root, 'eval/run-eval.ts', '--out', cwd);
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/--out .* is a folder/);
    expect(r.out).not.toContain('passed');
  });
  it('an empty --out is refused', () => {
    const r = run(root, 'eval/run-eval.ts', '--out', '');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/--out needs a value/);
  });
});

describe('Q2: extra words are errors, not ignored', () => {
  it('agent with a stray word', () => {
    const r = run(fresh(), 'src/cli.ts', 'run', '--mailbox', dev, 'stray');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/unexpected argument stray/);
  });
  it('agent --live-model without --live', () => {
    const r = run(fresh(), 'src/cli.ts', 'run', '--mailbox', dev, '--live-model', 'opus');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/--live-model needs --live/);
  });
  it('gate send with two ids', () => {
    const cwd = fresh();
    run(cwd, 'src/cli.ts', 'run', '--mailbox', dev, '--max-steps', '2');
    const r = run(cwd, 'src/cli.ts', 'gate', 'send', 'p-d01', 'p-d02');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/unexpected argument p-d02/);
  });
  it('reconcile with a stray word', () => {
    const r = run(fresh(), 'src/cli.ts', 'reconcile', '--mailbox', dev, 'extra');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/unexpected argument extra/);
  });
  it('the validator with two folders', () => {
    const r = run(root, 'scripts/validate-heldout.ts', fresh(), fresh());
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/one folder only/);
  });
});

describe('Q3: SHA256SUMS in the other common formats', () => {
  function heldoutCopy(line: (hash: string, file: string) => string) {
    const cwd = fresh();
    const set = join(cwd, 'fixtures', 'heldoutzz');
    mkdirSync(set, { recursive: true });
    const files = ['mailbox.json', 'expected.json'];
    for (const f of files) writeFileSync(join(set, f), devFile(f));
    const h = (f: string) => createHash('sha256').update(devFile(f)).digest('hex');
    writeFileSync(join(set, 'SHA256SUMS'), files.map((f) => line(h(f), f)).join('\n') + '\n');
    return cwd;
  }
  it('shasum -b style (*file) is accepted', () => {
    const r = run(
      heldoutCopy((h, f) => `${h} *${f}`),
      'eval/run-eval.ts',
      '--set',
      'heldoutzz',
    );
    expect(r.code).toBe(0);
    expect(r.out).toContain('held-out SHA256SUMS verified');
  });
  it('upper-case hashes are accepted', () => {
    const r = run(
      heldoutCopy((h, f) => `${h.toUpperCase()}  ${f}`),
      'eval/run-eval.ts',
      '--set',
      'heldoutzz',
    );
    expect(r.code).toBe(0);
    expect(r.out).toContain('held-out SHA256SUMS verified');
  });
});

describe('Q4: an outbox/ that cannot be written to is a refusal, not a crash', () => {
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
  it('a broken symbolic link', () => {
    const t = tmp();
    const link = join(t.dir, 'outbox-link');
    symlinkSync(join(t.dir, 'nowhere'), link);
    const state = approvedState();
    expect(sendReply(state, 'p-d01', { outboxDir: link, now: T0 })).toEqual({
      ok: false,
      refusal: 'outbox_unwritable',
    });
    expect(state.sentIds).toEqual([]);
  });
  it('a folder without write permission', () => {
    const t = tmp();
    const dir = join(t.dir, 'outbox-ro');
    mkdirSync(dir);
    chmodSync(dir, 0o500);
    const state = approvedState();
    try {
      expect(sendReply(state, 'p-d01', { outboxDir: dir, now: T0 })).toEqual({
        ok: false,
        refusal: 'outbox_unwritable',
      });
      expect(state.sentIds).toEqual([]);
    } finally {
      chmodSync(dir, 0o700);
    }
  });
});
