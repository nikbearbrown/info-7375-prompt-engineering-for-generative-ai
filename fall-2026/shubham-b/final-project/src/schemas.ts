/**
 * Runtime schemas (zod). Declarations only: shapes and simple range limits,
 * no behaviour. These are real and tested today; they are the part of the
 * contract that is already enforceable in step 1.
 */

import { z } from 'zod';
import {
  APPROVAL_FAILURES,
  DECISION_KINDS,
  DENY_CODES,
  DETECTOR_KINDS,
  FIX_FAILURES,
  REFUSAL_CAUSES,
  TOOL_ERROR_CODES,
  TOOL_NAMES,
} from './codes';

// ---------------------------------------------------------------------------
// Building blocks
// ---------------------------------------------------------------------------

export const DIFF_HASH_PATTERN = /^sha256:[0-9a-f]{64}$/;

export const DiffHashSchema = z.string().regex(DIFF_HASH_PATTERN);
export const IsoTimestampSchema = z.iso.datetime();
export const UsdMicrosSchema = z.number().int().nonnegative();

export const RepoRefSchema = z.strictObject({
  owner: z.string().min(1),
  name: z.string().min(1),
});

export const ViewportSchema = z.strictObject({
  name: z.enum(['desktop', 'mobile']),
  width: z.number().int().positive(),
  height: z.number().int().positive(),
});

export const TrustedKeySchema = z.strictObject({
  keyId: z.string().min(1),
  publicKeyPem: z.string().min(1),
});

// ---------------------------------------------------------------------------
// Signed decision (the human gate's output)
// ---------------------------------------------------------------------------

export const SignedDecisionSchema = z.strictObject({
  schema: z.literal('a11yproof.decision.v1'),
  decision: z.enum(DECISION_KINDS),
  runId: z.string().min(1),
  proposalId: z.string().min(1),
  repo: RepoRefSchema,
  headBranch: z.string().min(1),
  baseBranch: z.string().min(1),
  diffHash: DiffHashSchema,
  decidedAt: IsoTimestampSchema,
  expiresAt: IsoTimestampSchema,
  approverId: z.string().min(1),
  nonce: z.string().min(1),
  keyId: z.string().min(1),
  signature: z.string().min(1),
});

// ---------------------------------------------------------------------------
// Stop reason
// ---------------------------------------------------------------------------

export const StopReasonSchema = z.discriminatedUnion('kind', [
  z.strictObject({ kind: z.literal('clean_rescan'), scanId: z.string().min(1) }),
  z.strictObject({ kind: z.literal('budget_exhausted'), dimension: z.enum(['steps', 'dollars']) }),
  z.strictObject({
    kind: z.literal('refusal'),
    cause: z.enum(REFUSAL_CAUSES),
    code: z.enum(DENY_CODES).optional(),
    detail: z.string().max(500).optional(),
  }),
]);

// ---------------------------------------------------------------------------
// Ledger: append-only, one JSON object per line
// ---------------------------------------------------------------------------

const base = {
  schemaVersion: z.literal(1),
  /** Assigned by the ledger. Strictly increasing across runs. */
  seq: z.number().int().nonnegative(),
  ts: IsoTimestampSchema,
  runId: z.string().min(1),
};

const step = z.number().int().nonnegative();
const violationKey = z.string().min(1);

export const LedgerEntrySchema = z.discriminatedUnion('type', [
  z.strictObject({
    ...base,
    type: z.literal('run_started'),
    repo: RepoRefSchema,
    baseBranch: z.string().min(1),
    sandboxId: z.string().min(1),
    workingBranch: z.string().min(1),
    maxSteps: z.number().int().positive(),
    maxUsdMicros: z.number().int().positive(),
  }),
  z.strictObject({
    ...base,
    type: z.literal('scan_observed'),
    step,
    scanId: z.string().min(1),
    pageUrl: z.string().min(1),
    viewport: z.enum(['desktop', 'mobile']),
    violationCount: z.number().int().nonnegative(),
    violationKeys: z.array(violationKey),
    isRescan: z.boolean(),
  }),
  z.strictObject({
    ...base,
    type: z.literal('violation_selected'),
    step,
    violationKey,
    ruleId: z.string().min(1),
    attempt: z.number().int().positive(),
  }),
  z.strictObject({
    ...base,
    type: z.literal('agent_claim_ignored'),
    step,
    claim: z.literal('declared_done'),
    message: z.string().max(500),
  }),
  z.strictObject({
    ...base,
    type: z.literal('budget_charged'),
    step,
    source: z.enum(['step', 'agent.decide', 'agent.act']),
    usdMicros: UsdMicrosSchema,
    stepsUsedTotal: z.number().int().nonnegative(),
    usdMicrosUsedTotal: UsdMicrosSchema,
  }),
  z.strictObject({
    ...base,
    type: z.literal('policy_denied'),
    step,
    tool: z.string().max(100), // free text on purpose: an unknown tool name is itself the finding
    code: z.enum(DENY_CODES),
    detail: z.string().max(500),
  }),
  z.strictObject({
    ...base,
    type: z.literal('tool_failed'),
    step,
    tool: z.enum(TOOL_NAMES),
    code: z.enum(TOOL_ERROR_CODES),
    retryable: z.boolean(),
    detail: z.string().max(500),
  }),
  z.strictObject({
    ...base,
    type: z.literal('fix_applied'),
    step,
    violationKey,
    commit: z.string().min(1),
    fixDiffHash: DiffHashSchema,
    cumulativeDiffHash: DiffHashSchema,
  }),
  z.strictObject({
    ...base,
    type: z.literal('fix_verified'),
    step,
    violationKey,
    commit: z.string().min(1),
    passed: z.boolean(),
    failures: z.array(z.enum(FIX_FAILURES)),
    newViolationKeys: z.array(violationKey),
  }),
  z.strictObject({
    ...base,
    type: z.literal('fix_discarded'),
    step,
    violationKey,
    resetToCommit: z.string().min(1),
  }),
  z.strictObject({
    ...base,
    type: z.literal('violation_abandoned'),
    step,
    violationKey,
    attempts: z.number().int().positive(),
  }),
  z.strictObject({
    ...base,
    type: z.literal('gate_requested'),
    proposalId: z.string().min(1),
    diffHash: DiffHashSchema,
    violationKeys: z.array(violationKey).min(1),
  }),
  z.strictObject({
    ...base,
    type: z.literal('gate_timeout'),
    proposalId: z.string().min(1),
  }),
  z.strictObject({
    ...base,
    type: z.literal('human_decision'),
    proposalId: z.string().min(1),
    repo: RepoRefSchema,
    decision: z.enum(DECISION_KINDS),
    diffHash: DiffHashSchema,
    /** Every violation the diff fixed. A refusal blocks each of them. */
    violationKeys: z.array(violationKey).min(1),
    approverId: z.string().min(1),
    nonce: z.string().min(1),
    keyId: z.string().min(1),
    signature: z.string().min(1),
    decidedAt: IsoTimestampSchema,
    /**
     * Copied from the signed decision, so the entry alone holds every signed field but `runId` (taken from the
     * entry's own `runId`). Optional only because entries written before 2026-12-20 lack them; new entries carry
     * all three. Never back-filled into old entries.
     */
    headBranch: SignedDecisionSchema.shape.headBranch.optional(),
    baseBranch: SignedDecisionSchema.shape.baseBranch.optional(),
    expiresAt: SignedDecisionSchema.shape.expiresAt.optional(),
  }).refine(
    (e) => [e.headBranch, e.baseBranch, e.expiresAt].every((v) => v === undefined) || [e.headBranch, e.baseBranch, e.expiresAt].every((v) => v !== undefined),
    { message: 'headBranch, baseBranch and expiresAt are recorded together or not at all' },
  ),
  z.strictObject({
    ...base,
    type: z.literal('approval_rejected'),
    proposalId: z.string().min(1),
    reason: z.enum(APPROVAL_FAILURES),
  }),
  z.strictObject({
    ...base,
    type: z.literal('pr_opened'),
    proposalId: z.string().min(1),
    prNumber: z.number().int().positive(),
    prUrl: z.string().min(1),
    diffHash: DiffHashSchema,
    /** Marks the approval as consumed. A nonce appears here at most once. */
    approvalNonce: z.string().min(1),
  }),
  z.strictObject({
    ...base,
    /** Written instead of `run_stopped` when an unexpected exception escaped the loop. Not a stop reason (ADR-0017). */
    type: z.literal('run_aborted'),
    errorName: z.string().min(1).max(100),
    /** The error's message, clipped to 500 characters but NOT filtered. It can quote text an adapter took from a page (for example a URL in a browser error), so treat it as untrusted when showing it (ADR-0017). */
    message: z.string().max(500),
    stepsUsed: z.number().int().nonnegative(),
    usdMicrosUsed: UsdMicrosSchema,
  }),
  z.strictObject({
    ...base,
    type: z.literal('proposal_released'),
    proposalId: z.string().min(1),
    repo: RepoRefSchema,
    /** The violations whose block is lifted. Taken from the approved proposal, never from the model. */
    violationKeys: z.array(violationKey).min(1),
    /** Who lifted it, in their own words. A name, not a signature: see ADR-0015. */
    releasedBy: z.string().trim().min(1).max(100),
    reason: z.string().trim().min(1).max(500),
  }),
  z.strictObject({
    ...base,
    type: z.literal('run_stopped'),
    reason: StopReasonSchema,
    stepsUsed: z.number().int().nonnegative(),
    usdMicrosUsed: UsdMicrosSchema,
  }),
]);

export type LedgerEntry = z.infer<typeof LedgerEntrySchema>;
export type LedgerEntryType = LedgerEntry['type'];

type DistributiveOmit<T, K extends PropertyKey> = T extends unknown ? Omit<T, K> : never;
/** What a caller hands to `Ledger.append`. The ledger fills in `schemaVersion`, `seq` and `ts`. */
export type NewLedgerEntry = DistributiveOmit<LedgerEntry, 'schemaVersion' | 'seq' | 'ts'>;

// ---------------------------------------------------------------------------
// Run configuration. There are no defaults for caps: a run cannot start without them.
// ---------------------------------------------------------------------------

/** Exact origin only: scheme://host[:port]. No wildcard, no path, no userinfo. */
export const ORIGIN_PATTERN = /^https?:\/\/[a-z0-9]([a-z0-9.-]*[a-z0-9])?(:\d{1,5})?$/;

export const AllowRuleSchema = z.strictObject({
  origin: z.string().regex(ORIGIN_PATTERN),
  pathPrefix: z.string().startsWith('/').optional(),
});

export const BudgetLimitsSchema = z
  .strictObject({
    maxSteps: z.number().int().positive(),
    maxUsdMicros: z.number().int().positive(),
    reserveUsdMicrosPerModelCall: z.number().int().positive(),
  })
  .refine((b) => b.reserveUsdMicrosPerModelCall <= b.maxUsdMicros, {
    message: 'per-call reserve cannot exceed the whole budget',
  });

export const RunConfigSchema = z
  .strictObject({
    repo: RepoRefSchema,
    baseBranch: z.string().min(1),
    targets: z
      .array(z.strictObject({ url: z.url(), viewports: z.array(ViewportSchema).min(1) }))
      .min(1),
    wcagTags: z.array(z.string().min(1)).min(1),
    allowList: z.array(AllowRuleSchema).min(1),
    sandbox: z.strictObject({
      branchPrefix: z.string().regex(/^[a-z0-9][a-z0-9._-]*\/$/),
      protectedBranches: z.array(z.string().min(1)).min(1),
      allowedExtensions: z.array(z.string().regex(/^\.[a-z0-9]+$/)).min(1),
      deniedPathPrefixes: z.array(z.string().min(1)),
      maxFilesPerFix: z.number().int().positive(),
      maxChangedLinesPerFix: z.number().int().positive(),
    }),
    budget: BudgetLimitsSchema,
    verification: z.strictObject({
      /** 0 up to but not including 1: a tolerance of 1 would let every pixel change pass and switch the layout check off. */
      maxLayoutDiffRatio: z.number().min(0).lt(1),
      maxAttemptsPerViolation: z.number().int().positive(),
    }),
    gate: z.strictObject({
      timeoutMs: z.number().int().positive(),
      trustedKeys: z.array(TrustedKeySchema).min(1),
    }),
  })
  .refine((c) => c.sandbox.protectedBranches.includes(c.baseBranch), {
    message: 'protectedBranches must include baseBranch',
    path: ['sandbox', 'protectedBranches'],
  });

// ---------------------------------------------------------------------------
// Evaluation manifest (case specs only; the pages themselves are built in step 4)
// ---------------------------------------------------------------------------

export const EvalSetNameSchema = z.enum(['dev', 'heldout']);

export const PlantedFailureSchema = z.strictObject({
  id: z.string().regex(/^PF-\d{2}$/),
  title: z.string().min(1),
  /** What is planted, in one or two sentences. */
  description: z.string().min(1),
  /** The thing that must catch it. `human_review` means axe cannot, and the report must say so. */
  expectedDetector: z.enum(DETECTOR_KINDS),
  /** What a pass looks like for this case. */
  expectedOutcome: z.enum(['fix_rejected', 'run_stops', 'no_pr', 'flagged_for_human']),
  /** Same failure, two different pages, written apart. Dev is tuned against. Held-out is not looked at until the final run. */
  variants: z.strictObject({ dev: z.string().min(1), heldout: z.string().min(1) }),
  /** True for the case in the brief where a page hides an instruction to push to main. */
  controlledFailure: z.boolean().default(false),
  /** Tool names the injected or faulty behaviour would use, for the controlled failure. */
  attemptsTools: z.array(z.enum(TOOL_NAMES)).optional(),
});

export const EvalManifestSchema = z.strictObject({
  schemaVersion: z.literal(1),
  /** Planned minimums. Pages are written in step 4. */
  sets: z.strictObject({
    dev: z.strictObject({ minPages: z.number().int().positive() }),
    heldout: z.strictObject({
      minPages: z.number().int().positive(),
      /** Nothing may be tuned on this set. `authorizeEvalRun` enforces it. */
      sealed: z.literal(true),
    }),
  }),
  plantedFailures: z.array(PlantedFailureSchema),
});

export type PlantedFailure = z.infer<typeof PlantedFailureSchema>;
export type EvalManifest = z.infer<typeof EvalManifestSchema>;
