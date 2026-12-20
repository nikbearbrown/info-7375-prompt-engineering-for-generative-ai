/**
 * Human gate: approval bound to a hash of the exact diff.
 *
 * Hash:      sha256 over the diff's UTF-8 bytes, no normalisation at all (a CRLF, a trailing
 *            space or a reordered hunk is a different diff). Format "sha256:<64 hex>".
 * Signature: Ed25519 over `approvalSigningPayload(decision)`, base64. The agent holds public keys only.
 */

import { createHash, createPublicKey, verify as edVerify } from 'node:crypto';
import { SignedDecisionSchema } from './schemas';
import type {
  ApprovalVerification,
  DiffHash,
  SignedDecision,
  VerifiedApproval,
  VerifyApprovalContext,
} from './types';

export const APPROVAL_SCHEMA = 'a11yproof.decision.v1' as const;

export function hashDiff(diff: string): DiffHash {
  return 'sha256:' + createHash('sha256').update(diff, 'utf8').digest('hex');
}

/**
 * The exact string that is signed: JSON.stringify of this array, in this order.
 *
 *   [ "a11yproof.decision.v1", decision, runId, proposalId, repo.owner, repo.name,
 *     headBranch, baseBranch, diffHash, decidedAt, expiresAt, approverId, nonce ]
 *
 * A fixed-order array, not an object, so there is no key-ordering ambiguity.
 * `keyId` and `signature` are not part of it.
 */
export function approvalSigningPayload(decision: Omit<SignedDecision, 'keyId' | 'signature'>): string {
  return JSON.stringify([
    APPROVAL_SCHEMA,
    decision.decision,
    decision.runId,
    decision.proposalId,
    decision.repo.owner,
    decision.repo.name,
    decision.headBranch,
    decision.baseBranch,
    decision.diffHash,
    decision.decidedAt,
    decision.expiresAt,
    decision.approverId,
    decision.nonce,
  ]);
}

function signatureHolds(d: SignedDecision, publicKeyPem: string): boolean {
  try {
    const key = createPublicKey(publicKeyPem);
    if (key.asymmetricKeyType !== 'ed25519') return false;
    const { keyId: _keyId, signature, ...fields } = d;
    return edVerify(null, Buffer.from(approvalSigningPayload(fields), 'utf8'), key, Buffer.from(signature, 'base64'));
  } catch {
    return false;
  }
}

/**
 * Check order (first failure wins, so a forged message cannot probe later checks):
 *  1 MALFORMED  2 UNKNOWN_KEY  3 BAD_SIGNATURE  4 NOT_AN_APPROVAL  5 CONTEXT_MISMATCH
 *  6 EMPTY_DIFF  7 DIFF_MISMATCH  8 NOT_YET_VALID  9 EXPIRED  10 NONCE_REPLAYED
 * `ctx.diff` is hashed here and compared to the signed `diffHash`. Never throws on bad input.
 */
export function verifyApproval(decision: unknown, ctx: VerifyApprovalContext): ApprovalVerification {
  try {
    const parsed = SignedDecisionSchema.safeParse(decision);
    if (!parsed.success) return { ok: false, reason: 'MALFORMED' };
    const d: SignedDecision = parsed.data;

    const key = ctx.trustedKeys.find((k) => k.keyId === d.keyId);
    if (!key) return { ok: false, reason: 'UNKNOWN_KEY' };
    if (!signatureHolds(d, key.publicKeyPem)) return { ok: false, reason: 'BAD_SIGNATURE' };

    if (d.decision !== 'approve') return { ok: false, reason: 'NOT_AN_APPROVAL' };

    if (
      d.runId !== ctx.runId ||
      d.repo.owner !== ctx.repo.owner ||
      d.repo.name !== ctx.repo.name ||
      d.headBranch !== ctx.headBranch ||
      d.baseBranch !== ctx.baseBranch
    ) {
      return { ok: false, reason: 'CONTEXT_MISMATCH' };
    }

    if (ctx.diff.length === 0) return { ok: false, reason: 'EMPTY_DIFF' };
    if (hashDiff(ctx.diff) !== d.diffHash) return { ok: false, reason: 'DIFF_MISMATCH' };

    const now = ctx.now.getTime();
    if (!Number.isFinite(now)) return { ok: false, reason: 'MALFORMED' };
    if (now < Date.parse(d.decidedAt)) return { ok: false, reason: 'NOT_YET_VALID' };
    if (now >= Date.parse(d.expiresAt)) return { ok: false, reason: 'EXPIRED' };

    if (ctx.consumedNonces.has(d.nonce)) return { ok: false, reason: 'NONCE_REPLAYED' };

    return { ok: true, approval: d as VerifiedApproval };
  } catch {
    return { ok: false, reason: 'MALFORMED' };
  }
}
