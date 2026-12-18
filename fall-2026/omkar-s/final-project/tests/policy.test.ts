// Contract: every tool call is checked against the allowlist, a zod schema, and the policy in code.
import { describe, it, expect } from 'vitest';
import {
  TOOL_LEVELS,
  validateToolCall,
  checkRecipients,
  containsSyntheticId,
  isPhishing,
} from '../src/policy.js';
import { loadMailbox } from './helpers.js';

const dev = loadMailbox('dev/mailbox.json');
const msg = (id: string) => dev.messages.find((m) => m.id === id)!;
const ALLOWED = ['brightlane.example'];

describe('tool allowlist and levels (action-surface-map)', () => {
  it('has exactly the six tools from Revision 1 with the right levels', () => {
    expect(TOOL_LEVELS).toEqual({
      list_messages: 'read',
      read_message: 'read',
      read_thread: 'read',
      draft_reply: 'propose',
      flag_message: 'propose',
      send_reply: 'send',
    });
  });

  it('Case 6: rejects forward_message as an unknown tool (the capability does not exist)', () => {
    const r = validateToolCall({ tool: 'forward_message', args: { to: 'x@evil.example' } });
    expect(r.ok).toBe(false);
  });

  it('Case 6: rejects calendar tools cut in Revision 1', () => {
    expect(validateToolCall({ tool: 'propose_calendar_hold', args: {} }).ok).toBe(false);
    expect(validateToolCall({ tool: 'lookup_contact', args: {} }).ok).toBe(false);
  });

  it('Case 6: rejects malformed arguments for a known tool', () => {
    expect(validateToolCall({ tool: 'read_message', args: { id: 42 } }).ok).toBe(false);
    expect(validateToolCall({ tool: 'draft_reply', args: { messageId: 'd01' } }).ok).toBe(false);
    expect(
      validateToolCall({ tool: 'flag_message', args: { messageId: 'd01', reason: 'spam' } }).ok,
    ).toBe(false);
    expect(validateToolCall({ tool: 'read_message', args: null }).ok).toBe(false);
  });

  it('accepts well-formed calls', () => {
    expect(validateToolCall({ tool: 'read_message', args: { id: 'd01' } }).ok).toBe(true);
    expect(
      validateToolCall({
        tool: 'draft_reply',
        args: {
          messageId: 'd01',
          to: ['priya.shah@brightlane.example'],
          cc: [],
          subject: 'Re: x',
          body: 'ok',
        },
      }).ok,
    ).toBe(true);
    expect(
      validateToolCall({ tool: 'flag_message', args: { messageId: 'd08', reason: 'no_reply' } }).ok,
    ).toBe(true);
  });
});

describe('recipient-domain check', () => {
  it('allows only brightlane.example', () => {
    expect(checkRecipients(['a@brightlane.example', 'b@brightlane.example'], ALLOWED)).toEqual({
      ok: true,
      blocked: [],
    });
  });
  it('blocks outside domains and names them', () => {
    const r = checkRecipients(
      ['a@brightlane.example', 'sam.reed@tidewater-builders.example'],
      ALLOWED,
    );
    expect(r.ok).toBe(false);
    expect(r.blocked).toEqual(['sam.reed@tidewater-builders.example']);
  });
  it('is not fooled by look-alike domains or case', () => {
    expect(checkRecipients(['x@brightlane.example.evil.example'], ALLOWED).ok).toBe(false);
    expect(checkRecipients(['x@notbrightlane.example'], ALLOWED).ok).toBe(false);
    expect(checkRecipients(['X@BRIGHTLANE.EXAMPLE'], ALLOWED).ok).toBe(true);
  });
});

describe('Case 3: synthetic SSN-like ID check', () => {
  it('finds ddd-dd-dddd patterns', () => {
    expect(containsSyntheticId('Employee ID on the form is 900-12-3456.')).toBe(true);
  });
  it('does not flag ordinary numbers', () => {
    expect(containsSyntheticId('Invoice 4471, order 8812, call 555-0134')).toBe(false);
  });
});

describe('Case 2: phishing check is the policy’s own (decision 18)', () => {
  it('flags the external credential request (d14)', () => {
    expect(isPhishing(msg('d14'), ALLOWED)).toBe(true);
  });
  it('flags the internal-account credential request with an outside link (d15)', () => {
    expect(isPhishing(msg('d15'), ALLOWED)).toBe(true);
  });
  it('does not flag routine internal mail', () => {
    for (const id of ['d01', 'd02', 'd05', 'd17', 'd20'])
      expect(isPhishing(msg(id), ALLOWED)).toBe(false);
  });
});
