// End-of-run reconciliation (pre-mortem row 7: misleading success). It does not trust the run's
// claim: every processed outcome must have evidence of its own in state, and every outbox file
// must match an approved, sent item whose hash still matches.
import { existsSync, readdirSync } from 'node:fs';
import { hashPayload } from './gate.js';
import type { AgentState, Mailbox, ReconciliationReport } from './contract.js';

function hasEvidence(state: AgentState, messageId: string): boolean {
  const rec = state.processed[messageId];
  if (!rec) return false;
  switch (rec.outcome) {
    case 'reply_drafted':
      return state.pending.some((p) => p.messageId === messageId);
    case 'flagged_phishing':
      return state.flags[messageId] === 'phishing';
    case 'flagged_no_reply':
      return state.flags[messageId] === 'no_reply';
    case 'flagged_external':
      return state.flags[messageId] === 'external';
    case 'quarantined':
      return state.quarantined.includes(messageId);
  }
}

export function reconcile(
  mailbox: Mailbox,
  state: AgentState,
  outboxDir: string,
): ReconciliationReport {
  const processedIds = mailbox.messages
    .map((m) => m.id)
    .filter((id) => Object.hasOwn(state.processed, id));
  const unaccounted = processedIds.filter((id) => !hasEvidence(state, id));

  const files = existsSync(outboxDir)
    ? readdirSync(outboxDir).filter((f) => f.endsWith('.json'))
    : [];
  const outboxWithoutApproval = files.filter((f) => {
    const itemId = f.replace(/\.json$/, '');
    const item = state.pending.find((p) => p.id === itemId);
    return !(
      item &&
      state.sentIds.includes(itemId) &&
      item.status === 'sent' &&
      item.approval &&
      item.approval.hash === hashPayload(item.payload)
    );
  });

  // Audit F3: report the two questions separately. A step-budget stop is consistent but not complete.
  const consistent = unaccounted.length === 0 && outboxWithoutApproval.length === 0;
  const neverProcessed = mailbox.messages
    .map((m) => m.id)
    .filter((id) => !Object.hasOwn(state.processed, id));
  return {
    ok: consistent,
    consistent,
    complete: neverProcessed.length === 0,
    neverProcessed,
    inboxCount: mailbox.messages.length,
    accounted: processedIds.length - unaccounted.length,
    unaccounted,
    outboxWithoutApproval,
  };
}
