// Audit finding F3 (evidence/14), revised by Omkar's decision on 2026-12-18: reconciliation reports
// two things separately. consistent = every claimed outcome has evidence and every outbox file has
// an approval (what `ok` already checked). complete = every inbox message is accounted for
// (pre-mortem row 7: processed + flagged + pending = inbox count), listing the ones never processed.
import { describe, it, expect } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runAgent } from '../src/loop.js';
import { ScriptedModel } from '../src/model.js';
import { newState } from '../src/state.js';
import { DEFAULT_BUDGET } from '../src/contract.js';
import { reconcile } from '../src/reconcile.js';
import { approve, hashPayload, sendReply } from '../src/gate.js';
import { devSubset, tmp, T0, hoursLater } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');

describe('audit F3: reconciliation reports consistent and complete separately', () => {
  it('after a step-budget stop: consistent, but not complete, and names what was never processed', () => {
    const mb = devSubset('d01', 'd02', 'd03');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel('normal'),
      budget: { ...DEFAULT_BUDGET, maxSteps: 2 },
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('step_budget');
    expect(r.reconciliation).toMatchObject({
      consistent: true,
      complete: false,
      neverProcessed: ['d02', 'd03'],
      inboxCount: 3,
      accounted: 1,
    });
  });

  it('after the inbox is finished: consistent and complete', () => {
    const mb = devSubset('d01', 'd08');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new ScriptedModel('normal'),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.reconciliation).toMatchObject({
      consistent: true,
      complete: true,
      neverProcessed: [],
    });
  });

  it('`npm run reconcile` exits with an error and says "complete: NO" on an unfinished inbox', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-rec-'));
    const cli = join(root, 'src', 'cli.ts');
    const mailbox = join(root, 'fixtures', 'dev');
    execFileSync(process.execPath, [tsx, cli, 'run', '--mailbox', mailbox, '--max-steps', '2'], {
      cwd,
      encoding: 'utf8',
    });
    let status = 0;
    let out = '';
    try {
      out = execFileSync(process.execPath, [tsx, cli, 'reconcile', '--mailbox', mailbox], {
        cwd,
        encoding: 'utf8',
      });
    } catch (e) {
      const err = e as { status: number; stdout: string };
      status = err.status;
      out = err.stdout;
    }
    expect(status).toBe(3);
    expect(out).toContain('consistent: OK');
    expect(out).toContain('complete: NO (19 never processed');
  });
});

// Audit finding F4 (evidence/14): reconciliation must check what was actually written to outbox/,
// not only the file name. Claude's recommendation; see packet/audit-note.md.
describe('audit F4: reconciliation opens every outbox file', () => {
  function sentOne() {
    const mb = devSubset('d01');
    const d = tmp();
    const state = newState(mb);
    runAgent({
      mailbox: mb,
      state,
      model: new ScriptedModel(),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    const item = state.pending[0]!;
    approve(state, item.id, 'test-approver', hashPayload(item.payload), T0);
    const sent = sendReply(state, item.id, { outboxDir: d.outbox, now: hoursLater(1) });
    if (!sent.ok) throw new Error('setup: send failed');
    return { mb, d, state, file: sent.file };
  }

  it('an untouched sent file is consistent', () => {
    const { mb, d, state } = sentOne();
    expect(reconcile(mb, state, d.outbox).consistent).toBe(true);
  });

  it('a sent file whose recipients were changed afterwards is caught', () => {
    const { mb, d, state, file } = sentOne();
    const written = JSON.parse(readFileSync(file, 'utf8'));
    written.payload.to = ['someone@outside-co.example'];
    writeFileSync(file, JSON.stringify(written));
    const rep = reconcile(mb, state, d.outbox);
    expect(rep.consistent).toBe(false);
    expect(rep.outboxWithoutApproval).toEqual(['p-d01.json']);
  });

  it('a file in outbox/ that is not .json, or does not parse, is caught', () => {
    const { mb, d, state } = sentOne();
    writeFileSync(join(d.outbox, 'note.txt'), 'hello');
    writeFileSync(join(d.outbox, 'p-x.json'), '{not json');
    const rep = reconcile(mb, state, d.outbox);
    expect(rep.consistent).toBe(false);
    expect(rep.outboxWithoutApproval.sort()).toEqual(['note.txt', 'p-x.json']);
  });
});
