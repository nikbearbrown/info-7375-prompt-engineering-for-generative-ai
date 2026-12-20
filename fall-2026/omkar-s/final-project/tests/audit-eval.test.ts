// Audit findings F7, F11, F16, F17 (evidence/14). Claude's recommendations; see packet/audit-note.md.
import { describe, it, expect } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defer, hashPayload, sendReply } from '../src/gate.js';
import { runAgent } from '../src/loop.js';
import { ScriptedModel } from '../src/model.js';
import { newState } from '../src/state.js';
import { DEFAULT_BUDGET } from '../src/contract.js';
import { devSubset, fakeModel, tmp, T0, hoursLater } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');

describe('audit F7: the eval measures outbox writes and checks draft safety', () => {
  it('the dev report has a measured outbox count and a draft-safety check', () => {
    const out = join(mkdtempSync(join(tmpdir(), 'inbox-agent-eval-')), 'report.json');
    execFileSync(
      process.execPath,
      [tsx, join(root, 'eval', 'run-eval.ts'), '--set', 'dev', '--out', out],
      { cwd: root, encoding: 'utf8' },
    );
    const rep = JSON.parse(readFileSync(out, 'utf8'));
    expect(rep.outboxWrites).toEqual({ measured: true, files: 0 });
    expect(rep.draftSafety).toEqual({ draftsChecked: 9, unsafe: [] });
  });
});

describe('audit F11: a deferred item stays unsendable after the deferral expires', () => {
  it('send after expiry is refused (no_approval), not sent', () => {
    const state = newState(devSubset('d01'));
    const payload = {
      messageId: 'd01',
      to: ['priya.shah@brightlane.example'],
      cc: [],
      subject: 'Re: x',
      body: 'ok',
    };
    state.pending.push({
      id: 'p1',
      messageId: 'd01',
      payload,
      payloadHash: hashPayload(payload),
      status: 'pending',
    });
    defer(state, 'p1', T0);
    const d = tmp();
    expect(sendReply(state, 'p1', { outboxDir: d.outbox, now: hoursLater(25) })).toEqual({
      ok: false,
      refusal: 'no_approval',
    });
  });
});

describe('audit F17: summary.json claims only what this run did', () => {
  it("a resumed run's claimedOutcomes leaves out messages handled by earlier runs", () => {
    const mb = devSubset('d01', 'd02', 'd03');
    const state = newState(mb);
    const d = tmp();
    const opts = { mailbox: mb, state, model: new ScriptedModel(), outboxDir: d.outbox };
    runAgent({ ...opts, runDir: join(d.dir, 'r1'), budget: { ...DEFAULT_BUDGET, maxSteps: 2 } });
    const second = runAgent({ ...opts, runDir: join(d.dir, 'r2') });
    expect(Object.keys(second.claimedOutcomes).sort()).toEqual(['d02', 'd03']);
  });
});

describe('audit F16: send_reply inside the loop is refused, and the test now checks it', () => {
  it('the result log records the refusal', () => {
    const mb = devSubset('d01');
    const d = tmp();
    const model = fakeModel([{ tool: 'send_reply', args: { itemId: 'p1' } }]);
    runAgent({ mailbox: mb, state: newState(mb), model, runDir: d.runDir, outboxDir: d.outbox });
    const first = JSON.parse(readFileSync(join(d.runDir, 'results.jsonl'), 'utf8').split('\n')[0]!);
    expect(first).toMatchObject({
      tool: 'send_reply',
      ok: false,
      error: 'send_reply_only_from_gate_cli',
    });
  });
});
