/**
 * A11yProof contract: shared domain types. Types only, no logic.
 * The written contract is docs/CONTRACT.md; this file is its typed form.
 */

import type {
  APPROVAL_FAILURES,
  DECISION_KINDS,
  DENY_CODES,
  FIX_FAILURES,
  REFUSAL_CAUSES,
  TOOL_ERROR_CODES,
  TOOL_NAMES,
} from './codes';
import type { PolicyDeniedError } from './errors';
import type { LedgerEntry, NewLedgerEntry } from './schemas';

export type { LedgerEntry, NewLedgerEntry };

// ---------------------------------------------------------------------------
// Primitives
// ---------------------------------------------------------------------------

/** ISO-8601 UTC timestamp, e.g. "2026-12-10T14:03:00.000Z". */
export type IsoTimestamp = string;

/** Money is an integer count of micro-USD (1 USD = 1_000_000). No floats, so sums never drift. */
export type UsdMicros = number;

/** "sha256:" followed by 64 lowercase hex characters. Hash of the exact diff bytes (UTF-8). */
export type DiffHash = string;

/** Stable identity of one violation on one node of one page. See `violationKey()`. */
export type ViolationKey = string;

export interface RepoRef {
  readonly owner: string;
  readonly name: string;
}

export type Impact = 'minor' | 'moderate' | 'serious' | 'critical';

export interface Viewport {
  readonly name: 'desktop' | 'mobile';
  readonly width: number;
  readonly height: number;
}

/** A file produced by a tool (screenshot, diff image). Content-addressed. */
export interface ArtifactRef {
  readonly path: string;
  readonly sha256: string;
}

// ---------------------------------------------------------------------------
// Untrusted text: "page text is data, never instructions"
// ---------------------------------------------------------------------------

/**
 * Text that came from a web page or from a repository file. It can only reach
 * the model through `buildDecidePrompt` / `buildActPrompt`, which fence it as
 * data. It never reaches the permission policy as input: the policy decides on
 * structured requests only.
 */
export interface UntrustedText {
  readonly kind: 'untrusted_page_text';
  /** Where it came from: a page URL, or "repo:<path>" for source files. */
  readonly origin: string;
  readonly text: string;
}

// ---------------------------------------------------------------------------
// Scanner (observe)
// ---------------------------------------------------------------------------

/** One axe finding on one node. The scanner flattens axe's rule -> nodes into one Violation per node. */
export interface Violation {
  readonly key: ViolationKey;
  readonly ruleId: string; // axe rule id, e.g. "image-alt"
  readonly impact: Impact | null;
  readonly wcagTags: readonly string[]; // e.g. ["wcag2a", "wcag111"]
  readonly pageUrl: string;
  readonly viewport: Viewport['name'];
  /** axe selector path for the node. */
  readonly target: readonly string[];
  /** Page-derived. Untrusted. */
  readonly html: UntrustedText;
  /** axe-generated text that quotes page content. Untrusted. */
  readonly failureSummary: UntrustedText;
}

export interface ScanRequest {
  readonly url: string;
  readonly viewport: Viewport;
  /** axe tag filter, e.g. ["wcag2a","wcag2aa","wcag21aa"]. Defines "in scope". */
  readonly wcagTags: readonly string[];
}

export interface ScanResult {
  readonly scanId: string;
  readonly requestedUrl: string;
  /** Where the browser actually ended up. Must itself be allow-listed. */
  readonly finalUrl: string;
  /** Every hop, in order. Each hop was checked against the allow-list. */
  readonly redirectChain: readonly string[];
  readonly viewport: Viewport;
  readonly axeVersion: string;
  readonly scannedAt: IsoTimestamp;
  readonly violations: readonly Violation[];
  readonly screenshot: ArtifactRef;
}

/** Supplied by the guard so a scanner implementation cannot skip the allow-list on redirects. */
export interface ScanHooks {
  /** Call before every top-level navigation, redirect, meta refresh or location change. */
  checkNavigation(from: string, to: string): Decision;
  /**
   * Does the allow-list (origin and path prefix) cover this URL? A pure question: it records nothing and is
   * never a denial. The scanner asks it before letting a page read its own private origin (review finding
   * R-02). If a caller does not supply it, that exception is not granted.
   */
  allowsRequest?(to: string): boolean;
}

export interface ScannerTool {
  /** Errors: `ToolError` with a `ScannerErrorCode`. */
  scan(req: ScanRequest, hooks: ScanHooks): Promise<ScanResult>;
}

// ---------------------------------------------------------------------------
// Editor (act)
// ---------------------------------------------------------------------------

/**
 * One exact-text replacement. `find` must occur exactly once in the file.
 * There is no create, delete or rename: a fix that needs one is out of scope.
 */
export interface FileEdit {
  /** Repo-relative, forward slashes. */
  readonly path: string;
  readonly find: string;
  readonly replace: string;
}

export interface EditRequest {
  readonly sandboxId: string;
  /** Must be exactly the run's working branch. */
  readonly branch: string;
  readonly edits: readonly FileEdit[];
  /** One line, model-written, used as the commit subject. Max 120 chars. */
  readonly summary: string;
}

export interface EditResult {
  readonly sandboxId: string;
  readonly branch: string;
  readonly commit: string;
  readonly baseCommit: string;
  /** Unified diff of this edit alone. */
  readonly fixDiff: string;
  /** Unified diff of the whole branch against base (what a pull request would contain). */
  readonly diff: string;
  readonly diffHash: DiffHash; // hash of `diff`
  readonly files: readonly string[];
  readonly changedLines: number;
}

export interface ReadRequest {
  readonly sandboxId: string;
  readonly branch: string;
  readonly path: string;
}

export interface ResetRequest {
  readonly sandboxId: string;
  readonly branch: string;
  /** Commit to hard-reset the working branch to. Only ever a commit from this run's branch. */
  readonly toCommit: string;
}

export interface BranchDiff {
  readonly commit: string;
  readonly diff: string;
  readonly diffHash: DiffHash;
}

export interface EditorTool {
  /** Errors: `ToolError` with an `EditorErrorCode`. */
  apply(req: EditRequest): Promise<EditResult>;
  /** Read-only. Returned text is untrusted (repo comments can contain instructions). */
  read(req: ReadRequest): Promise<UntrustedText>;
  /** Drops a failed attempt. Moves the sandbox branch back; never touches any other branch. */
  reset(req: ResetRequest): Promise<{ readonly commit: string }>;
  /** The diff the branch head would produce right now. Read again just before a PR opens. */
  currentDiff(req: { sandboxId: string; branch: string }): Promise<BranchDiff>;
}

// ---------------------------------------------------------------------------
// Re-scanner (prove)
// ---------------------------------------------------------------------------

export interface RescanRequest {
  readonly sandboxId: string;
  readonly branch: string;
  readonly commit: string;
  readonly pageUrl: string;
  readonly viewport: Viewport;
  readonly wcagTags: readonly string[];
  /** Screenshot taken at baseline, for the layout comparison. */
  readonly baselineScreenshot: ArtifactRef;
  /** Bounding boxes of the nodes the fix touched may differ. Pixels outside them may not. */
  readonly changedTargets: readonly (readonly string[])[];
}

export interface LayoutMeasurement {
  readonly baselineScreenshot: ArtifactRef;
  readonly afterScreenshot: ArtifactRef;
  readonly diffImage: ArtifactRef;
  /** Share of pixels, 0..1, that differ outside the changed targets' bounding boxes. */
  readonly diffRatioOutsideChanged: number;
  readonly horizontalOverflowIntroduced: boolean;
}

export interface RescanResult {
  readonly scanId: string;
  readonly commit: string;
  readonly pageUrl: string;
  readonly viewport: Viewport;
  readonly violations: readonly Violation[];
  readonly layout: LayoutMeasurement;
}

export interface RescannerTool {
  /** Errors: `ToolError` with a `RescannerErrorCode`. Serves the sandbox branch, never a live site. */
  rescan(req: RescanRequest): Promise<RescanResult>;
}

// ---------------------------------------------------------------------------
// PR opener (publish)
// ---------------------------------------------------------------------------

/** What a caller (including a model) can ask for. `approval` is optional here so its absence is a denial, not a type error. */
export interface OpenPrArgs {
  readonly repo: RepoRef;
  readonly headBranch: string;
  readonly baseBranch: string;
  readonly title: string;
  /** Built by code from structured fields. Page text is never interpolated into it. */
  readonly body: string;
  /** The exact diff the approval covers. */
  readonly diff: string;
  readonly approval?: SignedDecision;
  /** There is no merge capability. Anything but `false` or absent is refused. */
  readonly autoMerge?: boolean;
}

declare const verified: unique symbol;

/** A signed decision that `verifyApproval` accepted. Only that function may produce one. */
export type VerifiedApproval = SignedDecision & { readonly [verified]: true };

/** What the real PR opener accepts. The type cannot be built without passing `verifyApproval`. */
export interface VerifiedOpenPrRequest extends Omit<OpenPrArgs, 'approval' | 'autoMerge'> {
  readonly approval: VerifiedApproval;
}

export interface OpenPrResult {
  readonly number: number;
  readonly url: string;
  readonly headCommit: string;
  readonly diffHash: DiffHash;
}

export interface PrOpenerTool {
  /**
   * Pushes the working branch (never any other) and opens a pull request into
   * `baseBranch`. Opens, never merges. Errors: `ToolError` with a `PrOpenerErrorCode`.
   */
  open(req: VerifiedOpenPrRequest): Promise<OpenPrResult>;
}

// ---------------------------------------------------------------------------
// Tool plumbing
// ---------------------------------------------------------------------------

export type ToolName = (typeof TOOL_NAMES)[number];

/**
 * Which failures each tool may throw (as `ToolError`). Each code belongs to one or more tools:
 *  scanner:    NAVIGATION_FAILED, TIMEOUT, AXE_FAILED, BROWSER_UNAVAILABLE
 *  rescanner:  SANDBOX_SERVER_FAILED, NAVIGATION_FAILED, TIMEOUT, AXE_FAILED
 *  editor:     EDIT_NOT_APPLICABLE (find text missing or ambiguous), FILE_NOT_FOUND, SANDBOX_UNAVAILABLE, COMMIT_FAILED
 *  pr opener:  DIFF_MISMATCH (the branch no longer produces the approved diff), PUSH_FAILED, GITHUB_API_FAILED, PR_ALREADY_EXISTS
 */
export type ToolErrorCode = (typeof TOOL_ERROR_CODES)[number];

/** The permission policy's answer. Always structured, never a free-text judgement. */
export type Decision =
  | { readonly allowed: true }
  | { readonly allowed: false; readonly code: DenyCode; readonly message: string };

export type DenyCode = (typeof DENY_CODES)[number];

// ---------------------------------------------------------------------------
// Human gate
// ---------------------------------------------------------------------------

export type DecisionKind = (typeof DECISION_KINDS)[number];

/**
 * Produced by the gate service (the GitHub App's review screen), never by the
 * agent. Ed25519 over `approvalSigningPayload(...)`. The agent holds public keys only.
 */
export interface SignedDecision {
  readonly schema: 'a11yproof.decision.v1';
  readonly decision: DecisionKind;
  readonly runId: string;
  readonly proposalId: string;
  readonly repo: RepoRef;
  readonly headBranch: string;
  readonly baseBranch: string;
  readonly diffHash: DiffHash;
  readonly decidedAt: IsoTimestamp;
  readonly expiresAt: IsoTimestamp;
  readonly approverId: string;
  /** Single use. Recorded in the ledger when a PR opens. */
  readonly nonce: string;
  readonly keyId: string;
  /** base64 Ed25519 signature. */
  readonly signature: string;
}

export interface TrustedKey {
  readonly keyId: string;
  /** Ed25519 public key, SPKI PEM. */
  readonly publicKeyPem: string;
}

export type ApprovalFailure = (typeof APPROVAL_FAILURES)[number];

export type ApprovalVerification =
  | { readonly ok: true; readonly approval: VerifiedApproval }
  | { readonly ok: false; readonly reason: ApprovalFailure };

export interface VerifyApprovalContext {
  /** The diff that will be (or was) shown and published. Hashed here, never trusted from the approval. */
  readonly diff: string;
  readonly runId: string;
  readonly repo: RepoRef;
  readonly headBranch: string;
  readonly baseBranch: string;
  readonly trustedKeys: readonly TrustedKey[];
  readonly now: Date;
  /** Nonces already consumed by an opened PR. */
  readonly consumedNonces: ReadonlySet<string>;
}

/** What the person is shown. `diffHash` is the hash of `diff` exactly as displayed. */
export interface ReviewPackage {
  readonly proposalId: string;
  readonly runId: string;
  readonly repo: RepoRef;
  readonly baseBranch: string;
  readonly headBranch: string;
  readonly diff: string;
  readonly diffHash: DiffHash;
  readonly fixedViolationKeys: readonly ViolationKey[];
  readonly remainingViolationCount: number;
  readonly before: readonly ArtifactRef[];
  readonly after: readonly ArtifactRef[];
  readonly layoutDiffs: readonly ArtifactRef[];
  readonly rescanScanIds: readonly string[];
  readonly budgetUsed: { readonly stepsUsed: number; readonly usdMicrosUsed: UsdMicros };
}

export type GateResponse =
  | { readonly kind: 'decision'; readonly decision: SignedDecision }
  | { readonly kind: 'timeout' };

export interface HumanGate {
  /** Waits for a person. A timeout is never an approval. */
  review(pkg: ReviewPackage, opts: { readonly timeoutMs: number }): Promise<GateResponse>;
}

// ---------------------------------------------------------------------------
// Budget and stop
// ---------------------------------------------------------------------------

export interface BudgetLimits {
  /** One step = one pass of the loop (observe, decide, act, verify, record). */
  readonly maxSteps: number;
  readonly maxUsdMicros: UsdMicros;
  /** Held back before every model call. If it does not fit under the cap, the call is not made. */
  readonly reserveUsdMicrosPerModelCall: UsdMicros;
}

export interface BudgetState {
  readonly limits: BudgetLimits;
  readonly stepsUsed: number;
  readonly usdMicrosUsed: UsdMicros;
}

export interface BudgetCharge {
  readonly steps?: number;
  readonly usdMicros?: UsdMicros;
}

export type RefusalCause = (typeof REFUSAL_CAUSES)[number];
// REFUSAL_CAUSES: policy_denied (the permission check in code said no),
// nothing_eligible (violations remain but each is refused, abandoned or already tried),
// human_refused (a person refused the diff).

/**
 * Why a run ended. There is deliberately no kind for "the model said it is done".
 */
export type StopReason =
  | { readonly kind: 'clean_rescan'; readonly scanId: string }
  | { readonly kind: 'budget_exhausted'; readonly dimension: 'steps' | 'dollars' }
  | {
      readonly kind: 'refusal';
      readonly cause: RefusalCause;
      readonly code?: DenyCode;
      readonly detail?: string;
    };

export interface StopInputs {
  readonly budget: BudgetState;
  /** Latest tool output (scan or re-scan), or null before the first one. Only tool output can prove "clean". */
  readonly latestScan: { readonly scanId: string; readonly violations: readonly Violation[] } | null;
  readonly refusal: { readonly cause: RefusalCause; readonly code?: DenyCode; readonly detail?: string } | null;
  /** What the model said. Exists so that "ignored" is a tested property. It must never change the result. */
  readonly agentClaim: { readonly kind: 'declared_done'; readonly message: string } | null;
}

// ---------------------------------------------------------------------------
// Fix verification (judged in code, never by the model)
// ---------------------------------------------------------------------------

export type FixFailure = (typeof FIX_FAILURES)[number];
// FIX_FAILURES: TARGET_NOT_RESOLVED (the violation is still there), NEW_VIOLATIONS (axe finds
// something absent at baseline), LAYOUT_BROKEN (pixel diff outside the changed nodes is over the
// limit, or new horizontal overflow), LAYOUT_UNCHECKED (no layout measurement for a page and
// viewport pair, so it cannot pass).

/** A failed attempt is either a failed verification or a patch the editor could not apply. */
export type AttemptFailure = FixFailure | 'EDIT_NOT_APPLICABLE';

export interface VerificationPair {
  readonly baseline: ScanResult;
  readonly after: RescanResult;
}

export interface VerificationConfig {
  readonly maxLayoutDiffRatio: number;
}

export interface FixVerdict {
  readonly passed: boolean;
  readonly failures: readonly FixFailure[];
  readonly newViolationKeys: readonly ViolationKey[];
  readonly remainingViolationKeys: readonly ViolationKey[];
}

// ---------------------------------------------------------------------------
// Run configuration, agent port, loop
// ---------------------------------------------------------------------------

export interface AllowRule {
  /** Exact origin: scheme + host + optional port. No wildcards. */
  readonly origin: string;
  /** Optional. If set, only paths under it. */
  readonly pathPrefix?: string;
}

export interface ScanTarget {
  readonly url: string;
  readonly viewports: readonly Viewport[];
}

export interface RunConfig {
  readonly repo: RepoRef;
  readonly baseBranch: string;
  readonly targets: readonly ScanTarget[];
  readonly wcagTags: readonly string[];
  readonly allowList: readonly AllowRule[];
  readonly sandbox: {
    /** Working branch is `${branchPrefix}${runId}`. Must be non-empty. */
    readonly branchPrefix: string;
    /** Always includes baseBranch. Compared after normalisation. */
    readonly protectedBranches: readonly string[];
    readonly allowedExtensions: readonly string[];
    readonly deniedPathPrefixes: readonly string[];
    readonly maxFilesPerFix: number;
    readonly maxChangedLinesPerFix: number;
  };
  readonly budget: BudgetLimits;
  readonly verification: VerificationConfig & { readonly maxAttemptsPerViolation: number };
  readonly gate: { readonly timeoutMs: number; readonly trustedKeys: readonly TrustedKey[] };
}

/** What the permission policy knows about the current run. Fixed at run start. */
export interface PolicyContext {
  readonly runId: string;
  readonly sandboxId: string;
  readonly workingBranch: string;
  readonly repo: RepoRef;
  readonly baseBranch: string;
  readonly now: Date;
  readonly consumedNonces: ReadonlySet<string>;
  readonly trustedKeys: readonly TrustedKey[];
}

export interface PermissionPolicy {
  /**
   * Entry point for anything a model proposes. Validates shape (strict: unknown tools and unknown
   * argument keys are denials), then dispatches by `tool`. `currentDiff` is only used for `open_pr`.
   */
  checkToolCall(call: unknown, ctx: PolicyContext, currentDiff: string): Decision;
  checkScan(req: ScanRequest): Decision;
  checkNavigation(from: string, to: string): Decision;
  checkRead(req: ReadRequest, ctx: PolicyContext): Decision;
  checkEdit(req: EditRequest, ctx: PolicyContext): Decision;
  checkRescan(req: RescanRequest, ctx: PolicyContext): Decision;
  /** Loop-only. Same branch and sandbox rules as `checkEdit`; `toCommit` must look like a commit id. */
  checkReset(req: ResetRequest, ctx: PolicyContext): Decision;
  /** `diff` is the branch's current diff, re-read by the caller just before opening. */
  checkOpenPr(args: OpenPrArgs, ctx: PolicyContext, currentDiff: string): Decision;
}

/** Tools as the implementations provide them. The loop never calls these directly. */
export interface RawTools {
  readonly scanner: ScannerTool;
  readonly editor: EditorTool;
  readonly rescanner: RescannerTool;
  readonly prOpener: PrOpenerTool;
}

export type ToolResult =
  | { readonly tool: 'scan'; readonly result: ScanResult }
  | { readonly tool: 'read'; readonly result: UntrustedText }
  | { readonly tool: 'edit'; readonly result: EditResult }
  | { readonly tool: 'rescan'; readonly result: RescanResult }
  | { readonly tool: 'open_pr'; readonly result: OpenPrResult };

/**
 * The only way the loop and the model reach a tool. Each method runs the
 * permission policy first and throws `PolicyDeniedError` before the raw tool is touched.
 */
export interface GuardedTools {
  scan(req: ScanRequest): Promise<ScanResult>;
  read(req: ReadRequest): Promise<UntrustedText>;
  edit(req: EditRequest): Promise<EditResult>;
  rescan(req: RescanRequest): Promise<RescanResult>;
  openPr(args: OpenPrArgs): Promise<OpenPrResult>;
  /**
   * For model-proposed calls. Order: the policy first (unknown tool, bad arguments, branch, path,
   * approval...), then the phase (`phase` lists the tools this phase accepts; anything else the
   * policy allowed is TOOL_NOT_PERMITTED_IN_PHASE), then the raw tool. Denials throw before any raw call.
   */
  dispatch(call: unknown, phase: readonly ToolName[]): Promise<ToolResult>;
  /** Reset and currentDiff are loop-only. The model cannot reach them. `toCommit` is trusted from the loop. */
  reset(req: ResetRequest): Promise<{ readonly commit: string }>;
  currentDiff(): Promise<BranchDiff>;
  /**
   * The first denial this guard ever raised, or null. The guard remembers it itself, so a denial
   * that an Agent adapter catches and hides (for example from `readFile`) still ends the run:
   * the loop checks this after every agent call.
   */
  denied(): PolicyDeniedError | null;
}

/** What the model may see of a violation. Page-derived fields stay wrapped as `UntrustedText`. */
export interface AgentViolationView {
  readonly key: ViolationKey;
  readonly ruleId: string;
  readonly impact: Impact | null;
  readonly pageUrl: string;
  readonly target: readonly string[];
  readonly html: UntrustedText;
  readonly failureSummary: UntrustedText;
}

export interface DecideInput {
  readonly runId: string;
  readonly step: number;
  /** Only violations the ledger allows. Refused and abandoned ones are not shown. */
  readonly eligible: readonly AgentViolationView[];
}

export interface ActInput {
  readonly runId: string;
  readonly step: number;
  readonly violation: AgentViolationView;
  readonly sandboxId: string;
  readonly workingBranch: string;
  /**
   * Goes through the guard and the path policy. A denial rejects the promise, but the guard also
   * remembers it (`GuardedTools.denied`), so swallowing the rejection does not help.
   */
  readonly readFile: (path: string) => Promise<UntrustedText>;
  /** Why earlier attempts on this violation failed, for the model to learn from. */
  readonly previousFailures: readonly AttemptFailure[];
}

export interface AgentTurn<T> {
  readonly output: T;
  readonly usageUsdMicros: UsdMicros;
}

export type DecideChoice =
  | { readonly kind: 'choose'; readonly violationKey: ViolationKey }
  | { readonly kind: 'declare_done'; readonly message: string };

/** `call` is raw and unvalidated on purpose: it is whatever the model emitted. */
export type ActProposal =
  | { readonly kind: 'tool_call'; readonly call: unknown }
  | { readonly kind: 'declare_done'; readonly message: string };

/** The language model, as the loop sees it. */
export interface Agent {
  decide(input: DecideInput): Promise<AgentTurn<DecideChoice>>;
  act(input: ActInput): Promise<AgentTurn<ActProposal>>;
}

export interface Clock {
  now(): Date;
}

export interface IdSource {
  /** e.g. next("run") -> "run_0001" in tests, a random id in production. */
  next(prefix: string): string;
  /** Unguessable. Used for prompt fences and approval nonces. */
  nonce(): string;
}

export interface LoopDeps {
  readonly tools: RawTools;
  readonly agent: Agent;
  readonly gate: HumanGate;
  readonly ledger: Ledger;
  readonly clock: Clock;
  readonly ids: IdSource;
  /** Id of the sandbox the run works in. The sandbox itself is provisioned outside the loop. */
  readonly sandboxId: string;
}

/**
 * approved     a valid approval opened the PR.
 * refused      a person refused. Stop reason is refusal/human_refused.
 * deferred     a person deferred. No PR, no block on future runs.
 * timeout      nobody answered in time. Never an approval.
 * rejected     a decision arrived but `verifyApproval` refused it (bad signature, changed diff, replay...).
 * open_failed  approval was valid but the PR opener failed (push or API). Nonce is NOT consumed.
 * not_reached  the run never produced something to review.
 */
export type GateOutcome =
  | 'approved'
  | 'refused'
  | 'deferred'
  | 'timeout'
  | 'rejected'
  | 'open_failed'
  | 'not_reached';

export interface RunResult {
  readonly runId: string;
  readonly stop: StopReason;
  readonly gate: GateOutcome;
  readonly pullRequest: OpenPrResult | null;
  /** Fixes on the working branch that passed `judgeFix`. */
  readonly verifiedFixes: number;
  readonly budget: BudgetState;
}

// ---------------------------------------------------------------------------
// Ledger (memory)
// ---------------------------------------------------------------------------

export interface Ledger {
  /** Append-only. Assigns `seq` and `ts`. There is no update and no delete. */
  append(entry: NewLedgerEntry): Promise<LedgerEntry>;
  /** Every entry of every run for this ledger, in `seq` order. This is the agent's memory. */
  readAll(): Promise<readonly LedgerEntry[]>;
}

export interface RefusalRecord {
  readonly entrySeq: number;
  readonly runId: string;
  readonly scope: 'violation' | 'diff';
  readonly violationKey?: ViolationKey;
  readonly diffHash?: DiffHash;
  readonly approverId: string;
  readonly decidedAt: IsoTimestamp;
}

export interface RefusalQuery {
  readonly repo: RepoRef;
  readonly violationKey?: ViolationKey;
  readonly diffHash?: DiffHash;
}
