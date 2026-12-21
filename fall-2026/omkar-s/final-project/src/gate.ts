// The human gate (packet/gates.md): approve / refuse / defer, bound to the exact SHA-256
// the approver was shown. send_reply is the only way anything reaches outbox/.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';

/** Independent review R2: the item id becomes a file name, so it must be a plain name. */
// Deep pass V4b: also bounded in length, so a very long id is refused instead of crashing the write.
const SAFE_ITEM_ID = /^[A-Za-z0-9][A-Za-z0-9_-]{0,119}$/;
import { checkRecipients, containsSyntheticId } from './policy.js';
import { join } from 'node:path';
import {
  EXPIRY_HOURS,
  type AgentState,
  type DraftPayload,
  type PendingItem,
  type SendRefusal,
} from './contract.js';

const HOUR_MS = 3_600_000;

/** SHA-256 over the payload fields in a fixed order, so the same draft always hashes the same. */
/**
 * Exactly the fields the approver is shown and the hash covers. Round 7 W1: only these are ever
 * written to outbox/, so a field added to the draft some other way (e.g. "bcc") cannot go out.
 */
export function canonicalPayload(p: DraftPayload): DraftPayload {
  return { messageId: p.messageId, to: p.to, cc: p.cc, subject: p.subject, body: p.body };
}

export function hashPayload(p: DraftPayload): string {
  return createHash('sha256')
    .update(JSON.stringify(canonicalPayload(p)))
    .digest('hex');
}

function find(state: AgentState, itemId: string): PendingItem | undefined {
  return state.pending.find((p) => p.id === itemId);
}

export function approve(
  state: AgentState,
  itemId: string,
  approver: string,
  shownHash: string,
  now: Date,
): { ok: boolean; error?: string } {
  const item = find(state, itemId);
  if (!item) return { ok: false, error: 'unknown_item' };
  if (item.status === 'sent' || item.status === 'refused') return { ok: false, error: item.status };
  // Bound to what the approver saw: the hash they were shown must match the draft as it is now.
  if (shownHash !== hashPayload(item.payload)) return { ok: false, error: 'hash_mismatch' };
  item.status = 'approved';
  item.approval = { by: approver, at: now.toISOString(), hash: shownHash };
  delete item.deferredUntil;
  return { ok: true };
}

export function refuse(state: AgentState, itemId: string, reason: string): { ok: boolean } {
  const item = find(state, itemId);
  // A sent draft cannot be refused; a refused one keeps its first reason (end-to-end check).
  if (!item || item.status === 'sent' || item.status === 'refused') return { ok: false };
  item.status = 'refused';
  item.refusedReason = reason;
  delete item.approval;
  return { ok: true };
}

export function defer(
  state: AgentState,
  itemId: string,
  now: Date,
): { ok: boolean; deferredUntil?: string } {
  const item = find(state, itemId);
  if (!item || item.status === 'sent' || item.status === 'refused') return { ok: false };
  item.status = 'deferred';
  item.deferredUntil = new Date(now.getTime() + EXPIRY_HOURS * HOUR_MS).toISOString();
  delete item.approval;
  return { ok: true, deferredUntil: item.deferredUntil };
}

export function isDeferralExpired(item: PendingItem, now: Date): boolean {
  return (
    item.status === 'deferred' &&
    item.deferredUntil !== undefined &&
    now.getTime() >= new Date(item.deferredUntil).getTime()
  );
}

export function sendReply(
  state: AgentState,
  itemId: string,
  opts: { outboxDir: string; now: Date },
): { ok: true; file: string } | { ok: false; refusal: SendRefusal } {
  if (!SAFE_ITEM_ID.test(itemId)) return { ok: false, refusal: 'bad_item_id' };
  const item = find(state, itemId);
  if (!item) return { ok: false, refusal: 'unknown_item' };
  if (state.sentIds.includes(itemId)) return { ok: false, refusal: 'duplicate' };
  if (item.status === 'refused') return { ok: false, refusal: 'refused' };
  if (item.status !== 'approved' || !item.approval) return { ok: false, refusal: 'no_approval' };
  const age = opts.now.getTime() - new Date(item.approval.at).getTime();
  // Audit F5: an approval time in the future or not a date counts as expired (NaN fails `>= 0`).
  if (!(age >= 0) || age > EXPIRY_HOURS * HOUR_MS) return { ok: false, refusal: 'expired' };
  // Re-hash right before writing: any edit after approval makes this a stale approval.
  const current = hashPayload(item.payload);
  if (current !== item.approval.hash) return { ok: false, refusal: 'stale_approval' };
  // Audit F5: re-run the policy's own checks right before writing (pre-mortem row 3), so a draft
  // that reached state some other way still cannot go out. Fails closed if domains are missing.
  const p = item.payload;
  if (
    !state.allowedDomains?.length ||
    !checkRecipients([...p.to, ...p.cc], state.allowedDomains).ok ||
    containsSyntheticId(`${p.subject}\n${p.body}`)
  ) {
    return { ok: false, refusal: 'policy_recheck' };
  }

  // Round 10 P2: an outbox/ that is a file is a refusal, not a crash.
  if (existsSync(opts.outboxDir) && !statSync(opts.outboxDir).isDirectory())
    return { ok: false, refusal: 'outbox_not_folder' };
  // Round 11 Q4: a broken link or a folder without write permission is a refusal, not a crash.
  try {
    mkdirSync(opts.outboxDir, { recursive: true });
  } catch {
    return { ok: false, refusal: 'outbox_unwritable' };
  }
  const file = join(opts.outboxDir, `${itemId}.json`);
  // Audit F5: never overwrite; if the file exists (e.g. state was wiped), refuse instead.
  if (existsSync(file)) return { ok: false, refusal: 'outbox_exists' };
  // 'wx' fails if the file appeared since the check above (two sends at once; review R4).
  try {
    writeFileSync(
      file,
      JSON.stringify(
        {
          itemId,
          messageId: item.messageId,
          payload: canonicalPayload(item.payload),
          payloadHash: current,
          approvedBy: item.approval.by,
          approvedAt: item.approval.at,
          sentAt: opts.now.toISOString(),
        },
        null,
        2,
      ) + '\n',
      { flag: 'wx' },
    );
  } catch (e) {
    const code = (e as NodeJS.ErrnoException).code;
    if (code === 'EEXIST') return { ok: false, refusal: 'outbox_exists' };
    if (code === 'EACCES' || code === 'EPERM' || code === 'ENOENT' || code === 'ENOTDIR')
      return { ok: false, refusal: 'outbox_unwritable' };
    throw e;
  }
  state.sentIds.push(itemId);
  item.status = 'sent';
  return { ok: true, file };
}
