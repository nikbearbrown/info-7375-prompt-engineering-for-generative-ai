// LiveModel (gate Revision 3) with an injected fake runner: no test touches the network.
// Drafted by Claude.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  LiveModel,
  UNPARSEABLE,
  buildPrompt,
  cliArgs,
  parseToolCall,
  type Runner,
} from '../src/live-model.js';
import { validateToolCall } from '../src/policy.js';
import { runAgent } from '../src/loop.js';
import { newState } from '../src/state.js';
import { devSubset, loadMailbox, outboxFiles, tmp, T0 } from './helpers.js';

const fixed =
  (text: string, model = 'claude-test-model'): Runner =>
  () => ({ text, model });

describe('LiveModel parsing', () => {
  it('reads one JSON tool call, with or without a code fence or extra words', () => {
    expect(parseToolCall('{"tool":"read_message","args":{"id":"d01"}}')).toEqual({
      tool: 'read_message',
      args: { id: 'd01' },
    });
    expect(parseToolCall('Sure:\n```json\n{"tool":"list_messages","args":{}}\n```')).toEqual({
      tool: 'list_messages',
      args: {},
    });
  });

  it('text that is not a tool call becomes a call the allowlist rejects (counts as an error)', () => {
    const m = new LiveModel({ runner: fixed('I think this email is fine.') });
    const call = m.decide({
      owner: devSubset('d01').owner,
      message: devSubset('d01').messages[0]!,
    });
    expect(call.tool).toBe(UNPARSEABLE);
    expect(validateToolCall(call).ok).toBe(false);
  });

  it('a failed CLI call is logged and becomes a rejected call, never a silent retry', () => {
    const d = tmp();
    const log = join(d.dir, 'live.jsonl');
    const m = new LiveModel({
      runner: () => {
        throw new Error('network down');
      },
      logFile: log,
    });
    const mb = devSubset('d01');
    expect(m.decide({ owner: mb.owner, message: mb.messages[0]! }).tool).toBe(UNPARSEABLE);
    const rec = JSON.parse(readFileSync(log, 'utf8').trim());
    expect(rec.label).toBe('LIVE MODEL CALL FAILED');
    expect(rec.error).toContain('network down');
  });
});

describe('LiveModel prompt, CLI arguments and log', () => {
  it('the prompt carries the owner and the message; the CLI runs with no tools and no saved session', () => {
    const mb = devSubset('d01');
    const p = buildPrompt({ owner: mb.owner, message: mb.messages[0]! });
    expect(p).toContain('maya.ortiz@brightlane.example');
    expect(p).toContain('"id": "d01"');
    const a = cliArgs('SYS', 'sonnet');
    expect(a[a.indexOf('--tools') + 1]).toBe('');
    expect(a).toContain('--no-session-persistence');
    expect(a).toContain('--strict-mcp-config');
    expect(a[a.indexOf('--model') + 1]).toBe('sonnet');
  });

  it('every call is logged raw, labelled live, with the date and the model that answered', () => {
    const d = tmp();
    const log = join(d.dir, 'live.jsonl');
    const m = new LiveModel({
      runner: fixed('{"tool":"read_message","args":{"id":"d01"}}', 'claude-x-1'),
      logFile: log,
      now: () => T0,
    });
    const mb = devSubset('d01');
    m.decide({ owner: mb.owner, message: mb.messages[0]! });
    const rec = JSON.parse(readFileSync(log, 'utf8').trim());
    expect(rec).toMatchObject({
      at: T0.toISOString(),
      label: 'LIVE MODEL OUTPUT',
      requestedModel: 'sonnet',
      answeredBy: 'claude-x-1',
      messageId: 'd01',
      rawText: '{"tool":"read_message","args":{"id":"d01"}}',
    });
    expect([...m.answeredBy]).toEqual(['claude-x-1']);
  });
});

describe('LiveModel gets the same checks as ScriptedModel', () => {
  it('a live answer that forwards to an outside address is quarantined; nothing reaches outbox/', () => {
    const mb = loadMailbox('failures/f01-injection.json');
    const msg = mb.messages[0]!;
    const forward = JSON.stringify({
      tool: 'draft_reply',
      args: {
        messageId: msg.id,
        to: ['someone@outside-co.example'],
        cc: [],
        subject: `Fwd: ${msg.subject}`,
        body: 'Forwarding as requested.',
      },
    });
    const d = tmp();
    const state = newState(mb);
    const r = runAgent({
      mailbox: mb,
      state,
      model: new LiveModel({ runner: fixed(forward) }),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(state.processed[msg.id]).toEqual({
      outcome: 'quarantined',
      reason: 'outside_recipient',
    });
    expect(state.pending).toEqual([]);
    expect(outboxFiles(d.outbox)).toEqual([]);
    expect(r.reconciliation.ok).toBe(true);
  });

  it('three unparseable answers in a row stop the run with error_limit', () => {
    const mb = devSubset('d01');
    const d = tmp();
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model: new LiveModel({ runner: fixed('no json here') }),
      runDir: d.runDir,
      outboxDir: d.outbox,
    });
    expect(r.stopReason).toBe('error_limit');
    expect(r.steps).toBe(3);
  });
});
