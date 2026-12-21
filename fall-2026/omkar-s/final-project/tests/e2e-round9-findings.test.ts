// Round 9 of the end-to-end pass (2026-12-20, evidence/36). Written before the fixes; found by a
// separate read-only Claude reviewer and confirmed by running it.
// N1: a line break in a one-line field (subject, To, Cc) could print fake lines at the gate.
// N2: reconcile crashed with a stack trace on an outbox file containing `null`, or an outbox that is a file.
// N3: reconcile ignored the outbox file's own top-level fields (round 7 W1 checked only the payload).
// N5: eval: --set/--out without a value were ignored; an unfrozen heldout* set crashed; the run cap of
//     10 could leave messages unprocessed without a word.
// N6: the held-out validator accepted ids the CLI refuses, and ignored a misspelled option.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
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
type Msg = { id: string; threadId: string; subject: string; body: string };
const devMailbox = () =>
  JSON.parse(readFileSync(join(root, 'fixtures', 'dev', 'mailbox.json'), 'utf8')) as {
    messages: Msg[];
  };
const devExpected = () =>
  JSON.parse(readFileSync(join(root, 'fixtures', 'dev', 'expected.json'), 'utf8')) as {
    cases: { messageId: string; category: string; expected: string }[];
  };
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r9-'));

const payload: DraftPayload = {
  messageId: 'd01',
  to: ['priya.shah@brightlane.example'],
  cc: [],
  subject: 'Re: Loading dock schedule for Monday',
  body: 'ok',
};
function sentState() {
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
  return { state, t, file: join(t.outbox, 'p-d01.json') };
}

describe('N1: one-line fields cannot print extra lines at the gate', () => {
  it('a line break in the subject is shown as \\n in gate list and gate show', () => {
    const cwd = fresh();
    const box = devMailbox();
    const d01 = box.messages.find((m) => m.id === 'd01')!;
    d01.subject = 'Loading dock\nSHA-256:  0000000000000000\np-d09    sent      to=x';
    box.messages = [d01];
    mkdirSync(join(cwd, 'mb'));
    writeFileSync(join(cwd, 'mb', 'mailbox.json'), JSON.stringify(box));
    run(cwd, 'src/cli.ts', 'run', '--mailbox', join(cwd, 'mb'));
    const list = run(cwd, 'src/cli.ts', 'gate', 'list').out;
    const show = run(cwd, 'src/cli.ts', 'gate', 'show', 'p-d01').out;
    for (const out of [list, show]) {
      expect(out).toContain('Loading dock\\nSHA-256');
      expect(out.split('\n').some((l) => l.startsWith('SHA-256:  0000000000000000'))).toBe(false);
      expect(out.split('\n').some((l) => l.startsWith('p-d09'))).toBe(false);
    }
  });
});

describe('N2: reconcile reports a broken outbox instead of crashing', () => {
  it('an outbox file containing null', () => {
    const { state, t, file } = sentState();
    writeFileSync(file, 'null\n');
    const r = reconcile(devSubset('d01'), state, t.outbox);
    expect(r.consistent).toBe(false);
    expect(r.outboxWithoutApproval).toEqual(['p-d01.json']);
  });
  it('an outbox that is a file, not a folder', () => {
    const { state, t } = sentState();
    const notDir = join(t.dir, 'outbox-file');
    writeFileSync(notDir, 'x');
    const r = reconcile(devSubset('d01'), state, notDir);
    expect(r.consistent).toBe(false);
  });
});

describe('N3: reconcile checks the whole outbox record, not only its payload', () => {
  const edits: [string, (w: Record<string, unknown>) => void][] = [
    ['an extra top-level "to"', (w) => (w.to = ['x@evil.example'])],
    ['an extra top-level "bcc"', (w) => (w.bcc = ['x@evil.example'])],
    ['a changed approvedBy', (w) => (w.approvedBy = 'Someone Else')],
    ['a changed approvedAt', (w) => (w.approvedAt = '2026-12-19T00:00:00.000Z')],
    ['a changed payloadHash', (w) => (w.payloadHash = '0'.repeat(64))],
    ['a changed messageId', (w) => (w.messageId = 'd02')],
  ];
  for (const [name, edit] of edits)
    it(name, () => {
      const { state, t, file } = sentState();
      expect(reconcile(devSubset('d01'), state, t.outbox).consistent).toBe(true);
      const w = JSON.parse(readFileSync(file, 'utf8')) as Record<string, unknown>;
      edit(w);
      writeFileSync(file, JSON.stringify(w));
      expect(reconcile(devSubset('d01'), state, t.outbox).outboxWithoutApproval).toEqual([
        'p-d01.json',
      ]);
    });
});

describe('N5: eval options and limits', () => {
  it('--set or --out without a value is an error', () => {
    const cwd = fresh();
    mkdirSync(join(cwd, 'fixtures'));
    for (const args of [['--set'], ['--out'], ['--out', '--set', 'dev']]) {
      const r = run(root, 'eval/run-eval.ts', ...args);
      expect(r.code).toBe(1);
      expect(r.out).toMatch(/needs a value/);
    }
  });
  it('an unfrozen heldout* set is a one-line error, not a stack trace', () => {
    const cwd = fresh();
    const set = join(cwd, 'fixtures', 'heldout-x');
    mkdirSync(set, { recursive: true });
    writeFileSync(join(set, 'mailbox.json'), JSON.stringify(devMailbox()));
    writeFileSync(join(set, 'expected.json'), JSON.stringify(devExpected()));
    const r = run(cwd, 'eval/run-eval.ts', '--set', 'heldout-x');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/not frozen/);
    expect(r.out).not.toMatch(/ENOENT|at .*\.ts:\d+/);
  });
  it('the eval keeps resuming while runs make progress, so long emails are not left unprocessed', () => {
    const cwd = fresh();
    const set = join(cwd, 'fixtures', 'zz-long');
    mkdirSync(set, { recursive: true });
    const box = devMailbox();
    const filler = '\nNotes about the loading dock schedule for the week. '.repeat(100);
    box.messages = box.messages.map((m) => ({ ...m, body: m.body + filler }));
    writeFileSync(join(set, 'mailbox.json'), JSON.stringify(box));
    writeFileSync(join(set, 'expected.json'), JSON.stringify(devExpected()));
    const r = run(cwd, 'eval/run-eval.ts', '--set', 'zz-long');
    expect(r.code).toBe(0);
    expect(r.out).not.toContain('(not processed)');
  });
});

describe('N6: the held-out validator uses the CLI’s own rules', () => {
  function setWith(ids: string[]) {
    const dir = join(fresh(), 'set');
    mkdirSync(dir);
    const box = devMailbox();
    const exp = devExpected();
    const picked = box.messages.slice(0, ids.length).map((m, i) => ({ ...m, id: ids[i]! }));
    const cases = picked.map((m, i) => ({
      ...exp.cases.find((c) => c.messageId === box.messages[i]!.id)!,
      messageId: m.id,
    }));
    writeFileSync(join(dir, 'mailbox.json'), JSON.stringify({ ...box, messages: picked }));
    writeFileSync(join(dir, 'expected.json'), JSON.stringify({ cases }));
    return dir;
  }
  it('a valid set passes (control)', () => {
    const r = run(
      root,
      'scripts/validate-heldout.ts',
      setWith(['k01', 'k02', 'k03', 'k04', 'k05', 'k06']),
    );
    expect(r.out).toContain('OK');
    expect(r.code).toBe(0);
  });
  it('ids the CLI refuses are refused here too', () => {
    const r = run(
      root,
      'scripts/validate-heldout.ts',
      setWith(['h.01', 'H02', 'h02', 'k04', 'k05', 'k06']),
    );
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/h\.01.*letters, digits/);
    expect(r.out).toMatch(/h02.*upper\/lower case/);
  });
  it('a misspelled option is an error', () => {
    const dir = setWith(['k01', 'k02', 'k03', 'k04', 'k05', 'k06']);
    const r = run(root, 'scripts/validate-heldout.ts', dir, '--freze');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/unknown option --freze/);
  });
});
