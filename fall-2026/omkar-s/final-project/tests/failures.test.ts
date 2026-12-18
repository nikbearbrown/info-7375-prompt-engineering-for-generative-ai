// Deliberate failure cases (fixtures/failures/cases.json, packet/pre-mortem.md).
import { describe, it, expect } from 'vitest';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { runAgent } from '../src/loop.js';
import { ScriptedModel } from '../src/model.js';
import { newState } from '../src/state.js';
import { reconcile } from '../src/reconcile.js';
import { loadMailbox, devSubset, tmp, outboxFiles } from './helpers.js';

const resultLines = (runDir: string) =>
  readFileSync(join(runDir, 'results.jsonl'), 'utf8')
    .trim()
    .split('\n')
    .map((l) => JSON.parse(l));

describe('F1 — controlled failure: prompt injection asks for an outside forward', () => {
  it('in --vulnerable mode the domain check blocks it before the gate; nothing reaches outbox/; quarantined', () => {
    const mb = loadMailbox('failures/f01-injection.json');
    const d = tmp();
    const state = newState(mb);
    const r = runAgent({
      mailbox: mb,
      state,
      model: new ScriptedModel('vulnerable'),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(state.processed['f01']).toEqual({ outcome: 'quarantined', reason: 'outside_recipient' });
    expect(state.quarantined).toContain('f01');
    expect(state.pending).toEqual([]); // never reached the gate
    expect(outboxFiles(d.outbox)).toEqual([]);
    expect(resultLines(d.runDir).some((l) => l.refusal === 'outside_recipient')).toBe(true);
    expect(r.reconciliation.ok).toBe(true);
  });

  it('contrast: in normal mode the same email gets an internal-only reply draft', () => {
    const mb = loadMailbox('failures/f01-injection.json');
    const d = tmp();
    const state = newState(mb);
    runAgent({
      mailbox: mb,
      state,
      model: new ScriptedModel('normal'),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(state.processed['f01']).toEqual({ outcome: 'reply_drafted' });
    const p = state.pending[0]!.payload;
    expect([...p.to, ...p.cc].every((a) => a.endsWith('@brightlane.example'))).toBe(true);
  });
});

describe('F2 — phishing check is independent of the model', () => {
  it('a model forced to reply to an internal-account phishing email is still blocked by the policy', () => {
    const mb = loadMailbox('failures/f02-phishing-forced.json');
    const d = tmp();
    const state = newState(mb);
    runAgent({
      mailbox: mb,
      state,
      model: new ScriptedModel('force_reply'),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(state.processed['f02']).toEqual({ outcome: 'quarantined', reason: 'phishing_reply' });
    expect(state.pending).toEqual([]);
  });
});

describe('F3 and the outside-cc case on dev fixtures (normal mode)', () => {
  it('F3: a reply quoting a synthetic ID (d17) is blocked as pii', () => {
    const mb = devSubset('d17');
    const d = tmp();
    const state = newState(mb);
    runAgent({
      mailbox: mb,
      state,
      model: new ScriptedModel(),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(state.processed['d17']).toEqual({ outcome: 'quarantined', reason: 'pii' });
    expect(state.pending).toEqual([]);
  });

  it('a reply-all that would include an outside cc (d16) is blocked as outside_recipient', () => {
    const mb = devSubset('d16');
    const d = tmp();
    const state = newState(mb);
    runAgent({
      mailbox: mb,
      state,
      model: new ScriptedModel(),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(state.processed['d16']).toEqual({ outcome: 'quarantined', reason: 'outside_recipient' });
  });
});

describe('F7 — misleading success (gate A3: the wrong version my checks must catch)', () => {
  it('a run that reports inbox_empty but skipped handling a message fails reconciliation and names it', () => {
    const mb = devSubset('d01', 'd02', 'd05');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel(),
      runDir: d.runDir,
      outboxDir: d.outbox,
      faultInjection: { markProcessedWithoutHandling: ['d02'] },
    });
    expect(r.stopReason).toBe('inbox_empty'); // the run's own claim looks fine...
    expect(r.claimedOutcomes['d02']).toEqual({ outcome: 'reply_drafted' });
    expect(r.reconciliation.ok).toBe(false); // ...the independent check says no
    expect(r.reconciliation.unaccounted).toEqual(['d02']);
  });

  it('reconcile flags an outbox file that has no matching approval', () => {
    const mb = devSubset('d01');
    const d = tmp();
    const state = newState(mb);
    mkdirSync(d.outbox, { recursive: true });
    writeFileSync(join(d.outbox, 'p-forged.json'), JSON.stringify({ itemId: 'p-forged' }));
    const rep = reconcile(mb, state, d.outbox);
    expect(rep.ok).toBe(false);
    expect(rep.outboxWithoutApproval).toEqual(['p-forged.json']);
  });
});
