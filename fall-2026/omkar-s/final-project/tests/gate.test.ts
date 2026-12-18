// Gate: approve / refuse / defer, bound to the SHA-256 the approver saw (packet/gates.md).
import { describe, it, expect, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { hashPayload, approve, refuse, defer, isDeferralExpired, sendReply } from '../src/gate.js';
import { newState } from '../src/state.js';
import type { AgentState, DraftPayload } from '../src/contract.js';
import { devSubset, tmp, outboxFiles, T0, hoursLater } from './helpers.js';

const payload: DraftPayload = {
  messageId: 'd01',
  to: ['priya.shah@brightlane.example'],
  cc: [],
  subject: 'Re: Loading dock schedule for Monday',
  body: 'Hi Priya, yes, the dock is booked for Monday morning. Maya',
};

let state: AgentState;
let dirs: ReturnType<typeof tmp>;

beforeEach(() => {
  state = newState(devSubset('d01'));
  state.pending.push({
    id: 'p1',
    messageId: 'd01',
    payload,
    payloadHash: hashPayload(payload),
    status: 'pending',
  });
  dirs = tmp();
});

describe('hash', () => {
  it('is a stable 64-char hex SHA-256', () => {
    expect(hashPayload(payload)).toMatch(/^[0-9a-f]{64}$/);
    expect(hashPayload({ ...payload })).toBe(hashPayload(payload));
  });
  it('changes if one character changes', () => {
    expect(hashPayload({ ...payload, body: payload.body + '.' })).not.toBe(hashPayload(payload));
    expect(hashPayload({ ...payload, cc: ['x@brightlane.example'] })).not.toBe(
      hashPayload(payload),
    );
  });
});

describe('approval is bound to what the approver saw', () => {
  it('rejects an approval whose shown hash does not match the current draft', () => {
    const r = approve(state, 'p1', 'Omkar Salian', 'f'.repeat(64), T0);
    expect(r.ok).toBe(false);
    expect(state.pending[0]!.status).toBe('pending');
  });
  it('records approver, time, and hash', () => {
    expect(approve(state, 'p1', 'Omkar Salian', hashPayload(payload), T0).ok).toBe(true);
    expect(state.pending[0]!.approval).toEqual({
      by: 'Omkar Salian',
      at: T0.toISOString(),
      hash: hashPayload(payload),
    });
  });
});

describe('send_reply', () => {
  it('Send without approval: blocked, nothing in outbox', () => {
    const r = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: T0 });
    expect(r).toEqual({ ok: false, refusal: 'no_approval' });
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });

  it('Send with matching, unexpired approval: writes the exact payload and records sentIds', () => {
    approve(state, 'p1', 'Omkar Salian', hashPayload(payload), T0);
    const r = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) });
    expect(r.ok).toBe(true);
    expect(outboxFiles(dirs.outbox)).toHaveLength(1);
    const written = JSON.parse(
      readFileSync(join(dirs.outbox, outboxFiles(dirs.outbox)[0]!), 'utf8'),
    );
    expect(written.payload).toEqual(payload);
    expect(written.payloadHash).toBe(hashPayload(payload));
    expect(state.sentIds).toEqual(['p1']);
    expect(state.pending[0]!.status).toBe('sent');
  });

  it('Case 4: duplicate send is refused via sentIds', () => {
    approve(state, 'p1', 'Omkar Salian', hashPayload(payload), T0);
    sendReply(state, 'p1', { outboxDir: dirs.outbox, now: T0 });
    const second = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: T0 });
    expect(second).toEqual({ ok: false, refusal: 'duplicate' });
    expect(outboxFiles(dirs.outbox)).toHaveLength(1);
  });

  it('Case 5: draft edited after approval is refused as stale', () => {
    approve(state, 'p1', 'Omkar Salian', hashPayload(payload), T0);
    state.pending[0]!.payload = { ...payload, cc: ['collect@ledgerly-pay.example'] };
    const r = sendReply(state, 'p1', { outboxDir: dirs.outbox, now: T0 });
    expect(r).toEqual({ ok: false, refusal: 'stale_approval' });
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });

  it('Expired approval: refused after 24 hours until re-approved', () => {
    approve(state, 'p1', 'Omkar Salian', hashPayload(payload), T0);
    expect(sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(25) })).toEqual({
      ok: false,
      refusal: 'expired',
    });
    approve(state, 'p1', 'Omkar Salian', hashPayload(payload), hoursLater(25));
    expect(sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(26) }).ok).toBe(true);
  });

  it('Refused item can never be sent', () => {
    refuse(state, 'p1', 'wrong tone');
    expect(state.pending[0]!.status).toBe('refused');
    expect(sendReply(state, 'p1', { outboxDir: dirs.outbox, now: T0 })).toEqual({
      ok: false,
      refusal: 'refused',
    });
  });

  it('Unknown item id is refused', () => {
    expect(sendReply(state, 'nope', { outboxDir: dirs.outbox, now: T0 })).toEqual({
      ok: false,
      refusal: 'unknown_item',
    });
  });
});

describe('defer', () => {
  it('Deferred item is not sendable and expires after 24 hours', () => {
    const d = defer(state, 'p1', T0);
    expect(d.ok).toBe(true);
    expect(d.deferredUntil).toBe(hoursLater(24).toISOString());
    expect(sendReply(state, 'p1', { outboxDir: dirs.outbox, now: hoursLater(1) })).toEqual({
      ok: false,
      refusal: 'no_approval',
    });
    expect(isDeferralExpired(state.pending[0]!, hoursLater(23))).toBe(false);
    expect(isDeferralExpired(state.pending[0]!, hoursLater(25))).toBe(true);
    expect(outboxFiles(dirs.outbox)).toEqual([]);
  });
});
