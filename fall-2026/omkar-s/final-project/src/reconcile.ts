// End-of-run reconciliation (pre-mortem row 7: misleading success). It does not trust the run's
// claim: every processed outcome must have evidence of its own in state, and every outbox file
// must match an approved, sent item whose hash still matches, and every sent item must have its file.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { checkRecipients } from './policy.js';
import { hashPayload } from './gate.js';
import type { AgentState, DraftPayload, Mailbox, ReconciliationReport } from './contract.js';

/** The fields gate.ts sendReply writes to an outbox file, in sorted order (round 9 N3). */
const OUTBOX_RECORD_KEYS = 'approvedAt,approvedBy,itemId,messageId,payload,payloadHash,sentAt';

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

function outboxFileMatchesApproval(
  mailbox: Mailbox,
  state: AgentState,
  outboxDir: string,
  file: string,
): boolean {
  if (!file.endsWith('.json')) return false;
  const itemId = file.replace(/\.json$/, '');
  const item = state.pending.find((p) => p.id === itemId);
  if (!item || !state.sentIds.includes(itemId) || item.status !== 'sent' || !item.approval) {
    return false;
  }
  let written: Record<string, unknown>;
  let raw: string;
  try {
    raw = readFileSync(join(outboxDir, file), 'utf8');
    written = JSON.parse(raw) as typeof written;
  } catch {
    return false;
  }
  // Round 10 P1: the file must be byte for byte what sendReply writes. JSON.parse keeps only the
  // last of two equal keys, so a second "to" added before the real one was invisible to the checks.
  if (raw !== JSON.stringify(written, null, 2) + '\n') return false;
  // Round 9 N2: a file holding null, a number or a list is not a send record (it used to crash).
  if (!written || typeof written !== 'object' || Array.isArray(written)) return false;
  // Round 9 N3: the whole record must be exactly what sendReply writes, and match the approval;
  // round 7 W1 checked only the payload, so a top-level "to" or a changed approvedBy passed.
  if (Object.keys(written).sort().join(',') !== OUTBOX_RECORD_KEYS) return false;
  if (
    written.itemId !== itemId ||
    written.messageId !== item.messageId ||
    written.payloadHash !== item.approval.hash ||
    written.approvedBy !== item.approval.by ||
    written.approvedAt !== item.approval.at ||
    typeof written.sentAt !== 'string'
  )
    return false;
  const p = written.payload as DraftPayload | null;
  if (!p || typeof p !== 'object' || !Array.isArray(p.to) || !Array.isArray(p.cc)) return false;
  // Round 7 W1: a field the hash does not cover (e.g. "bcc") was never approved.
  if (Object.keys(p).sort().join(',') !== 'body,cc,messageId,subject,to') return false;
  return (
    hashPayload(p) === item.approval.hash &&
    checkRecipients([...p.to, ...p.cc], mailbox.allowedDomains).ok
  );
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

  // Audit F4: open every file in outbox/ and check what was actually written against what was
  // approved: the hash is recomputed from the file's own payload, and its recipients are re-checked.
  // Deep pass V5: .DS_Store is macOS Finder's own file, created when the folder is opened; it can
  // never be a send (item ids start with a letter or digit). Every other file is still checked.
  // Round 9 N2: an outbox path that exists but is not a folder is reported, not a crash.
  const notAFolder = existsSync(outboxDir) && !statSync(outboxDir).isDirectory();
  const files = (existsSync(outboxDir) && !notAFolder ? readdirSync(outboxDir) : []).filter(
    (f) => f !== '.DS_Store',
  );
  const outboxWithoutApproval = files.filter(
    (f) => !outboxFileMatchesApproval(mailbox, state, outboxDir, f),
  );
  if (notAFolder) outboxWithoutApproval.push('(outbox is a file, not a folder)');

  // Final end-to-end probe U1: the other direction too. A draft recorded as sent must have its file.
  const sentWithoutOutbox = state.sentIds.filter((id) => !files.includes(`${id}.json`));

  // Audit F3: report the two questions separately. A step-budget stop is consistent but not complete.
  const consistent =
    unaccounted.length === 0 &&
    outboxWithoutApproval.length === 0 &&
    sentWithoutOutbox.length === 0;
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
    sentWithoutOutbox,
  };
}
