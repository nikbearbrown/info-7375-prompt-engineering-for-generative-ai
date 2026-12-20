/**
 * The gate service core. No network and no file access: it holds proposals, renders them, and signs.
 * See docs/CONTRACT.md section 6 and ADR-0009 / ADR-0010.
 *
 * Rules, all enforced here in code:
 *  - It signs only a diff it has displayed. `present()` renders the page, checks that the whole diff is in it,
 *    and only then marks the proposal displayed. `decide()` refuses without that mark.
 *  - The hash it signs is the hash of the diff text it displayed (recomputed), never a hash taken on trust.
 *  - The person must send back the hash they were shown, and it must match.
 *  - Approve also needs verified before and after evidence (the signature does not bind screenshots, so the
 *    gate refuses to let a person approve while the evidence cannot be shown).
 *  - One proposal gets one signed decision. Every decision gets a fresh random nonce and a short expiry.
 *  - Who signs is fixed by the gate's own configuration (`approverId`), never by a request.
 */

import { randomBytes } from 'node:crypto';
import { approvalSigningPayload, hashDiff, verifyApproval } from '../approval';
import type { ArtifactRef, Clock, DecisionKind, ReviewPackage, SignedDecision } from '../types';
import { ReviewPackageSchema } from './package-schema';
import { escapeHtml, renderReviewHtml, type EvidenceItem } from './render';
import type { GateSigner } from './keys';

export type GateErrorCode =
  | 'PACKAGE_INVALID'
  | 'PACKAGE_HASH_MISMATCH'
  | 'DIFF_EMPTY'
  | 'DIFF_TOO_LARGE'
  | 'DUPLICATE_PROPOSAL'
  | 'UNKNOWN_PROPOSAL'
  | 'NOT_DISPLAYED'
  | 'HASH_NOT_CONFIRMED'
  | 'EVIDENCE_UNVERIFIED'
  | 'ALREADY_DECIDED'
  | 'PROPOSAL_EXPIRED'
  | 'BAD_DECISION';

export class GateError extends Error {
  override readonly name = 'GateError';
  constructor(readonly code: GateErrorCode, message: string) {
    super(message);
  }
}

/** Reads evidence and says whether the bytes match the reference's SHA-256. Never throws. */
export interface EvidenceChecker {
  verify(ref: ArtifactRef): boolean;
}

export const MAX_APPROVAL_TTL_MS = 60 * 60_000;

export interface GateServiceOptions {
  readonly signer: GateSigner;
  readonly clock: Clock;
  /** Who is deciding. Fixed by the gate's own configuration. A request cannot change it. */
  readonly approverId: string;
  readonly evidence: EvidenceChecker;
  /** How long a signed approval stays valid. Default 10 minutes, at most 60. */
  readonly approvalTtlMs?: number;
  /** How long a submitted proposal waits for a decision. Default 60 minutes. */
  readonly proposalTtlMs?: number;
  /** A diff larger than this cannot be displayed whole, so it cannot be signed. Default 1 MiB. */
  readonly maxDiffBytes?: number;
  /** Random bytes for nonces. Injected only by tests. */
  readonly randomBytes?: (n: number) => Buffer;
}

interface Proposal {
  readonly pkg: ReviewPackage;
  readonly submittedAtMs: number;
  displayed: { readonly diffHash: string; readonly approveAllowed: boolean } | null;
  decision: SignedDecision | null;
}

export interface Presented {
  readonly html: string;
  /** Hash of the diff text that is in `html`. */
  readonly shownDiffHash: string;
  readonly approveAllowed: boolean;
}

export interface PresentOptions {
  readonly csrfToken: string;
  readonly action: string;
  readonly evidenceUrl: (item: EvidenceItem) => string;
}

export class GateService {
  private readonly proposals = new Map<string, Proposal>();
  private readonly approvalTtlMs: number;
  private readonly proposalTtlMs: number;
  private readonly maxDiffBytes: number;
  private readonly rand: (n: number) => Buffer;

  constructor(private readonly o: GateServiceOptions) {
    this.approvalTtlMs = o.approvalTtlMs ?? 10 * 60_000;
    if (!Number.isInteger(this.approvalTtlMs) || this.approvalTtlMs <= 0 || this.approvalTtlMs > MAX_APPROVAL_TTL_MS) {
      throw new Error(`approvalTtlMs must be a whole number of milliseconds, at most ${MAX_APPROVAL_TTL_MS}`);
    }
    this.proposalTtlMs = o.proposalTtlMs ?? 60 * 60_000;
    this.maxDiffBytes = o.maxDiffBytes ?? 1024 * 1024;
    this.rand = o.randomBytes ?? randomBytes;
    if (!/^[A-Za-z0-9._@-]{1,64}$/.test(o.approverId)) throw new Error('approverId must be 1 to 64 characters of A-Z a-z 0-9 . _ @ -');
  }

  /** Accepts a review package from the agent. Nothing is shown or signed yet. */
  submit(raw: unknown): { proposalId: string } {
    const parsed = ReviewPackageSchema.safeParse(raw);
    if (!parsed.success) throw new GateError('PACKAGE_INVALID', 'the review package does not match its schema');
    const pkg = parsed.data as ReviewPackage;
    if (pkg.diff.length === 0) throw new GateError('DIFF_EMPTY', 'there is no diff to review');
    if (Buffer.byteLength(pkg.diff, 'utf8') > this.maxDiffBytes) {
      throw new GateError('DIFF_TOO_LARGE', 'the diff is too large to display in full, so it cannot be signed');
    }
    if (hashDiff(pkg.diff) !== pkg.diffHash) {
      throw new GateError('PACKAGE_HASH_MISMATCH', 'the package diff hash is not the hash of the package diff');
    }
    if (this.proposals.has(pkg.proposalId)) throw new GateError('DUPLICATE_PROPOSAL', 'a proposal with this id already exists');
    this.proposals.set(pkg.proposalId, { pkg, submittedAtMs: this.o.clock.now().getTime(), displayed: null, decision: null });
    return { proposalId: pkg.proposalId };
  }

  /** Proposals still waiting for a person, oldest first. */
  pending(): { proposalId: string; repo: string; diffHash: string }[] {
    const now = this.o.clock.now().getTime();
    return [...this.proposals.values()]
      .filter((p) => p.decision === null && now - p.submittedAtMs < this.proposalTtlMs)
      .map((p) => ({ proposalId: p.pkg.proposalId, repo: `${p.pkg.repo.owner}/${p.pkg.repo.name}`, diffHash: p.pkg.diffHash }));
  }

  /** The signed decision, once there is one. The agent polls this. */
  decisionFor(proposalId: string): SignedDecision | null {
    return this.proposals.get(proposalId)?.decision ?? null;
  }

  has(proposalId: string): boolean {
    return this.proposals.has(proposalId);
  }

  /** The evidence references of one proposal, so a route can serve only those. */
  evidenceItems(proposalId: string): EvidenceItem[] {
    const p = this.proposals.get(proposalId);
    if (!p) throw new GateError('UNKNOWN_PROPOSAL', 'unknown proposal');
    const mk = (kind: EvidenceItem['kind'], refs: readonly ArtifactRef[]): EvidenceItem[] =>
      refs.map((ref, index) => ({ kind, index, ref, verified: this.o.evidence.verify(ref) }));
    return [...mk('before', p.pkg.before), ...mk('after', p.pkg.after), ...mk('layout', p.pkg.layoutDiffs)];
  }

  /**
   * Renders the review page and, only if the whole diff and its hash are in the page, marks the proposal
   * displayed. This is the only way a proposal becomes signable.
   */
  present(proposalId: string, opts: PresentOptions): Presented {
    const p = this.live(proposalId);
    const evidence = this.evidenceItems(proposalId);
    const hasShot = (k: EvidenceItem['kind']) => evidence.some((e) => e.kind === k && e.verified);
    const allVerified = evidence.every((e) => e.verified);
    const approveAllowed = hasShot('before') && hasShot('after') && allVerified;
    const shownDiffHash = hashDiff(p.pkg.diff);
    const html = renderReviewHtml({
      pkg: p.pkg,
      evidence,
      csrfToken: opts.csrfToken,
      action: opts.action,
      evidenceUrl: opts.evidenceUrl,
      approveAllowed,
    });
    if (!html.includes(escapeHtml(p.pkg.diff)) || !html.includes(escapeHtml(shownDiffHash))) {
      throw new GateError('NOT_DISPLAYED', 'the page does not contain the whole diff and its hash, so it is not marked as displayed');
    }
    p.displayed = { diffHash: shownDiffHash, approveAllowed };
    return { html, shownDiffHash, approveAllowed };
  }

  /** Signs a decision for a diff that was displayed. Throws `GateError` otherwise. */
  decide(proposalId: string, req: { readonly decision: unknown; readonly confirmedDiffHash: unknown }): SignedDecision {
    const p = this.live(proposalId);
    if (p.decision !== null) throw new GateError('ALREADY_DECIDED', 'this proposal already has a decision');
    if (req.decision !== 'approve' && req.decision !== 'refuse' && req.decision !== 'defer') {
      throw new GateError('BAD_DECISION', 'the decision must be approve, refuse or defer');
    }
    const decision: DecisionKind = req.decision;
    if (p.displayed === null) throw new GateError('NOT_DISPLAYED', 'this diff was not displayed to a person, so it will not be signed');
    // The hash that gets signed is recomputed from the text that was displayed, not read from the package field.
    const signedHash = hashDiff(p.pkg.diff);
    if (signedHash !== p.displayed.diffHash) throw new GateError('NOT_DISPLAYED', 'the diff changed after it was displayed');
    if (req.confirmedDiffHash !== signedHash) {
      throw new GateError('HASH_NOT_CONFIRMED', 'the hash sent back is not the hash that was displayed');
    }
    if (decision === 'approve' && !p.displayed.approveAllowed) {
      throw new GateError('EVIDENCE_UNVERIFIED', 'approval needs before and after screenshots that match their recorded hashes');
    }

    const now = this.o.clock.now();
    const fields = {
      schema: 'a11yproof.decision.v1' as const,
      decision,
      runId: p.pkg.runId,
      proposalId: p.pkg.proposalId,
      repo: p.pkg.repo,
      headBranch: p.pkg.headBranch,
      baseBranch: p.pkg.baseBranch,
      diffHash: signedHash,
      decidedAt: now.toISOString(),
      expiresAt: new Date(now.getTime() + this.approvalTtlMs).toISOString(),
      approverId: this.o.approverId,
      nonce: this.rand(16).toString('base64url'),
    };
    const signed: SignedDecision = { ...fields, keyId: this.o.signer.keyId, signature: this.o.signer.sign(approvalSigningPayload(fields)) };

    if (decision === 'approve') {
      // Self-check with the same code the agent runs. If this fails the gate has a bug: never hand the result out.
      const check = verifyApproval(signed, {
        diff: p.pkg.diff,
        runId: p.pkg.runId,
        repo: p.pkg.repo,
        headBranch: p.pkg.headBranch,
        baseBranch: p.pkg.baseBranch,
        trustedKeys: [{ keyId: this.o.signer.keyId, publicKeyPem: this.o.signer.publicKeyPem }],
        now,
        consumedNonces: new Set(),
      });
      if (!check.ok) throw new Error(`the gate produced an approval that does not verify (${check.reason})`);
    }
    p.decision = signed;
    return signed;
  }

  private live(proposalId: string): Proposal {
    const p = this.proposals.get(proposalId);
    if (!p) throw new GateError('UNKNOWN_PROPOSAL', 'unknown proposal');
    if (this.o.clock.now().getTime() - p.submittedAtMs >= this.proposalTtlMs && p.decision === null) {
      throw new GateError('PROPOSAL_EXPIRED', 'this proposal waited too long for a decision');
    }
    return p;
  }
}
