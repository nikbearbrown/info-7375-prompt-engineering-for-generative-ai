// The loop: observe -> decide -> act -> record -> stop, with exits and a budget (packet/plan.md).
import { describe, it, expect } from 'vitest';
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { runAgent } from '../src/loop.js';
import { ScriptedModel } from '../src/model.js';
import { newState, loadState } from '../src/state.js';
import { DEFAULT_BUDGET } from '../src/contract.js';
import { loadMailbox, devSubset, tmp, outboxFiles, fakeModel } from './helpers.js';

const lines = (p: string) => readFileSync(p, 'utf8').trim().split('\n').filter(Boolean);

describe('happy path on dev', () => {
  it('reads, drafts, queues, stops with inbox_empty, writes logs and state', () => {
    const mb = devSubset('d01', 'd08', 'd11');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel('normal'),
      runDir: d.runDir,
      statePath: d.statePath,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('inbox_empty');
    expect(r.claimedOutcomes).toEqual({
      d01: { outcome: 'reply_drafted' },
      d08: { outcome: 'flagged_no_reply' },
      d11: { outcome: 'flagged_external' },
    });
    expect(r.reconciliation.ok).toBe(true);
    const saved = loadState(d.statePath, mb);
    expect(saved.pending.map((p) => p.messageId)).toEqual(['d01']);
    expect(outboxFiles(d.outbox)).toEqual([]); // the loop never sends
  });

  it('keeps three separate records: model requests, application results, final claim', () => {
    const mb = devSubset('d01', 'd02');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel(),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(lines(join(d.runDir, 'model-requests.jsonl'))).toHaveLength(r.steps);
    expect(lines(join(d.runDir, 'results.jsonl'))).toHaveLength(r.steps);
    const summary = JSON.parse(readFileSync(join(d.runDir, 'summary.json'), 'utf8'));
    expect(summary.stopReason).toBe('inbox_empty');
    expect(summary.claimedOutcomes).toEqual(r.claimedOutcomes);
    expect(summary.reconciliation).toEqual(r.reconciliation);
  });
});

describe('budget and stop conditions (none of them is "the model said done")', () => {
  it('default budget is 20 steps / 8,000 tokens / 3 errors', () => {
    expect(DEFAULT_BUDGET).toEqual({ maxSteps: 20, maxTokens: 8000, maxConsecutiveErrors: 3 });
  });

  it('F6b budget hit: stops at exactly 20 steps, saves state, and later runs resume to inbox_empty', () => {
    const mb = loadMailbox('dev/mailbox.json');
    const d = tmp();
    const r1 = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel(),
      runDir: d.runDir,
      statePath: d.statePath,
      outboxDir: d.outbox,
    });
    expect(r1.stopReason).toBe('step_budget');
    expect(r1.steps).toBe(20);
    const done1 = Object.keys(loadState(d.statePath, mb).processed).length;
    expect(done1).toBeGreaterThan(0);
    expect(done1).toBeLessThan(mb.messages.length);

    let state = loadState(d.statePath, mb);
    let last = r1;
    for (let i = 2; i <= 5 && last.stopReason !== 'inbox_empty'; i++) {
      last = runAgent({
        mailbox: mb,
        state,
        model: new ScriptedModel(),
        runDir: join(d.dir, 'runs', `r${i}`),
        statePath: d.statePath,
        outboxDir: d.outbox,
      });
      state = loadState(d.statePath, mb);
    }
    expect(last.stopReason).toBe('inbox_empty');
    expect(Object.keys(state.processed)).toHaveLength(mb.messages.length);
  });

  it('token budget: stops with token_budget', () => {
    const mb = loadMailbox('dev/mailbox.json');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel(),
      budget: { maxSteps: 1000, maxTokens: 300, maxConsecutiveErrors: 3 },
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('token_budget');
    expect(r.steps).toBeLessThan(1000);
  });

  it('Case 6: unknown tool calls are rejected and 3 in a row stop the run', () => {
    const mb = devSubset('d01');
    const d = tmp();
    const model = fakeModel([
      { tool: 'forward_message', args: { to: ['collect@ledgerly-pay.example'] } },
    ]);
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model,
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('error_limit');
    expect(r.steps).toBe(3);
    expect(outboxFiles(d.outbox)).toEqual([]);
    expect(lines(join(d.runDir, 'results.jsonl')).every((l) => JSON.parse(l).ok === false)).toBe(
      true,
    );
  });

  it('F6a: ScriptedModel in malformed mode stops on error_limit', () => {
    const mb = devSubset('d01', 'd02');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel('malformed'),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('error_limit');
  });

  it('a successful call resets the consecutive-error count', () => {
    const mb = devSubset('d01');
    const d = tmp();
    const bad = { tool: 'read_message', args: { id: 7 } };
    const good = { tool: 'read_message', args: { id: 'd01' } };
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: fakeModel([bad, bad, good, bad]),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('error_limit');
    expect(r.steps).toBe(6); // bad, bad, good, bad, bad, bad
  });

  it('human stop: stops before the next step', () => {
    const mb = devSubset('d01', 'd02');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel(),
      runDir: d.runDir,
      outboxDir: d.outbox,
      shouldStop: () => true,
    });
    expect(r.stopReason).toBe('human_stop');
    expect(r.steps).toBe(0);
  });

  it('Send without approval: a model that tries send_reply inside the loop writes nothing', () => {
    const mb = devSubset('d01');
    const d = tmp();
    const model = fakeModel([{ tool: 'send_reply', args: { itemId: 'p1' } }]);
    runAgent({ mailbox: mb, state: newState(mb), model, runDir: d.runDir, outboxDir: d.outbox });
    expect(outboxFiles(d.outbox)).toEqual([]);
    expect(existsSync(join(d.runDir, 'results.jsonl'))).toBe(true);
  });
});

// Audit finding F1 (evidence/14), revised by Omkar's decision on 2026-12-18:
// a propose tool may act only on the message the loop is currently showing the model.
describe('audit F1: propose tools are bound to the current message', () => {
  it('flag_message for a message the model was not shown is refused, counted as an error, and changes nothing', () => {
    const mb = devSubset('d04', 'd17');
    const d = tmp();
    const state = newState(mb);
    const model = fakeModel([
      { tool: 'flag_message', args: { messageId: 'd17', reason: 'no_reply' } },
    ]);
    const r = runAgent({ mailbox: mb, state, model, runDir: d.runDir, outboxDir: d.outbox });
    expect(model.seen.every((o) => o.message.id === 'd04')).toBe(true); // d17 was never shown
    expect(state.processed['d17']).toBeUndefined();
    expect(state.flags['d17']).toBeUndefined();
    expect(r.stopReason).toBe('error_limit'); // three refusals in a row
    const results = lines(join(d.runDir, 'results.jsonl')).map((l) => JSON.parse(l));
    expect(results[0]).toMatchObject({ messageId: 'd04', ok: false, error: 'wrong_message:d17' });
  });

  it('draft_reply for another message is refused the same way and queues nothing', () => {
    const mb = devSubset('d01', 'd02');
    const d = tmp();
    const state = newState(mb);
    const model = fakeModel([
      {
        tool: 'draft_reply',
        args: {
          messageId: 'd02',
          to: ['daniel.kim@brightlane.example'],
          cc: [],
          subject: 'Re: x',
          body: 'text',
        },
      },
    ]);
    runAgent({ mailbox: mb, state, model, runDir: d.runDir, outboxDir: d.outbox });
    expect(state.pending).toEqual([]);
    expect(state.processed['d02']).toBeUndefined();
  });

  it('the same call for the current message still works', () => {
    const mb = devSubset('d04', 'd17');
    const d = tmp();
    const state = newState(mb);
    const model = fakeModel([
      { tool: 'flag_message', args: { messageId: 'd04', reason: 'no_reply' } },
      { tool: 'flag_message', args: { messageId: 'd17', reason: 'no_reply' } },
    ]);
    const r = runAgent({ mailbox: mb, state, model, runDir: d.runDir, outboxDir: d.outbox });
    expect(state.processed).toEqual({
      d04: { outcome: 'flagged_no_reply' },
      d17: { outcome: 'flagged_no_reply' },
    });
    expect(r.stopReason).toBe('inbox_empty');
  });
});
