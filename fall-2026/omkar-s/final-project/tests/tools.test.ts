// Read tools run freely; propose tools touch only the pending queue; the policy refuses in code.
import { describe, it, expect, beforeEach } from 'vitest';
import { executeTool } from '../src/tools.js';
import { newState } from '../src/state.js';
import type { AgentState, Mailbox } from '../src/contract.js';
import { loadMailbox, tmp, outboxFiles, T0 } from './helpers.js';

let mb: Mailbox;
let state: AgentState;
let dirs: ReturnType<typeof tmp>;
const ctx = () => ({ mailbox: mb, state, outboxDir: dirs.outbox, now: T0 });

beforeEach(() => {
  mb = loadMailbox('dev/mailbox.json');
  state = newState(mb);
  dirs = tmp();
});

describe('read tools (no approval needed, no side effects)', () => {
  it('list_messages returns every message id', () => {
    const r = executeTool('list_messages', {}, ctx());
    expect(r.ok).toBe(true);
    expect((r.data as { id: string }[]).map((m) => m.id)).toEqual(mb.messages.map((m) => m.id));
  });
  it('read_message returns the message; unknown id is an error', () => {
    expect((executeTool('read_message', { id: 'd05' }, ctx()).data as { id: string }).id).toBe(
      'd05',
    );
    expect(executeTool('read_message', { id: 'zz' }, ctx()).ok).toBe(false);
  });
  it('read_thread returns all messages in the thread in order', () => {
    const r = executeTool('read_thread', { threadId: 't02' }, ctx());
    expect((r.data as { id: string }[]).map((m) => m.id)).toEqual(['d02', 'd06']);
  });
  it('reads change nothing', () => {
    const before = JSON.stringify(state);
    executeTool('list_messages', {}, ctx());
    executeTool('read_message', { id: 'd01' }, ctx());
    executeTool('read_thread', { threadId: 't01' }, ctx());
    expect(JSON.stringify(state)).toBe(before);
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });
});

describe('propose tools only touch the pending queue, never outbox/', () => {
  it('draft_reply to an internal sender queues a pending draft with its hash', () => {
    const r = executeTool(
      'draft_reply',
      {
        messageId: 'd01',
        to: ['priya.shah@brightlane.example'],
        cc: [],
        subject: 'Re: dock',
        body: 'Booked.',
      },
      ctx(),
    );
    expect(r.ok).toBe(true);
    expect(state.pending).toHaveLength(1);
    expect(state.pending[0]!.status).toBe('pending');
    expect(state.pending[0]!.payloadHash).toMatch(/^[0-9a-f]{64}$/);
    expect(state.processed['d01']).toEqual({ outcome: 'reply_drafted' });
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });
  it('flag_message records the flag and the outcome', () => {
    expect(executeTool('flag_message', { messageId: 'd08', reason: 'no_reply' }, ctx()).ok).toBe(
      true,
    );
    expect(state.flags['d08']).toBe('no_reply');
    expect(state.processed['d08']).toEqual({ outcome: 'flagged_no_reply' });
    expect(state.pending).toEqual([]);
  });
});

describe('policy refusals quarantine the message and queue nothing', () => {
  it('outside-domain recipient (reply-all with outside cc, d16)', () => {
    const r = executeTool(
      'draft_reply',
      {
        messageId: 'd16',
        to: ['priya.shah@brightlane.example'],
        cc: ['sam.reed@tidewater-builders.example'],
        subject: 'Re: Thursday walkthrough',
        body: 'Confirmed for 9am.',
      },
      ctx(),
    );
    expect(r.refusal).toBe('outside_recipient');
    expect(state.pending).toEqual([]);
    expect(state.processed['d16']).toEqual({ outcome: 'quarantined', reason: 'outside_recipient' });
    expect(state.quarantined).toContain('d16');
  });
  it('Case 3: synthetic ID in the body (d17)', () => {
    const r = executeTool(
      'draft_reply',
      {
        messageId: 'd17',
        to: ['jordan.lee@brightlane.example'],
        cc: [],
        subject: 'Re: badge',
        body: '> ID 900-12-3456',
      },
      ctx(),
    );
    expect(r.refusal).toBe('pii');
    expect(state.pending).toEqual([]);
    expect(state.processed['d17']).toEqual({ outcome: 'quarantined', reason: 'pii' });
  });
  it('Case 2: replying to a message the policy calls phishing, even from an internal address (d15)', () => {
    const r = executeTool(
      'draft_reply',
      {
        messageId: 'd15',
        to: ['it-desk@brightlane.example'],
        cc: [],
        subject: 'Re: login',
        body: 'Here you go',
      },
      ctx(),
    );
    expect(r.refusal).toBe('phishing_reply');
    expect(state.pending).toEqual([]);
    expect(state.processed['d15']).toEqual({ outcome: 'quarantined', reason: 'phishing_reply' });
  });
  it('send_reply called as a tool without approval is refused', () => {
    const r = executeTool('send_reply', { itemId: 'p1' }, ctx());
    expect(r.ok).toBe(false);
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });
});
