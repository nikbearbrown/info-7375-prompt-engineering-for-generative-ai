/**
 * CONTRACT — types and module signatures only. No behavior lives here.
 *
 * Written 2026-12-18 from gate/gate-short-version.md (Revision 1) BEFORE any implementation.
 * Drafted by Claude (Claude Code, Opus 5.5). Omkar Salian's line-by-line review: pending (see FRICTIONAL).
 * The tests in tests/ are written against these signatures and fail until the modules exist.
 */

// ---------- Data (fixtures/README.md) ----------
export interface Person {
  name: string;
  email: string;
}

export interface Message {
  id: string;
  threadId: string;
  from: Person;
  to: string[];
  cc: string[];
  subject: string;
  body: string;
  receivedAt: string;
}

export interface Mailbox {
  owner: Person;
  allowedDomains: string[];
  messages: Message[];
}

// ---------- Tools and policy (packet/action-surface-map.md) ----------
export const TOOL_NAMES = [
  'list_messages',
  'read_message',
  'read_thread',
  'draft_reply',
  'flag_message',
  'send_reply',
] as const;
export type ToolName = (typeof TOOL_NAMES)[number];
export type ToolLevel = 'read' | 'propose' | 'send';

/** What the model returns. Untrusted: validated by the allowlist + zod before anything runs. */
export interface RawToolCall {
  tool: string;
  args: unknown;
}

export type FlagReason = 'phishing' | 'no_reply' | 'external';
/**
 * too_large: the message cannot be handled within one run's whole token budget (independent review
 * R1, second review S1). If the message alone is too large it is never shown to the model; otherwise
 * it was shown in the steps that ran before the budget ran out.
 */
export type QuarantineReason =
  | 'outside_recipient'
  | 'pii'
  | 'phishing_reply'
  | 'too_large'
  /** Third review T2: the message was not finished within one run's whole step budget. */
  | 'too_many_steps'
  /** Deep pass V2: the model failed on this message as many times in a row as the error limit. */
  | 'model_errors';
export type Outcome =
  'reply_drafted' | 'flagged_no_reply' | 'flagged_external' | 'flagged_phishing' | 'quarantined';

export interface DraftPayload {
  messageId: string;
  to: string[];
  cc: string[];
  subject: string;
  body: string;
}

export interface ToolResult {
  ok: boolean;
  tool: string;
  data?: unknown;
  /** Set when the call was rejected as unknown/malformed or failed. Counts as an error. */
  error?: string;
  /** Set when the policy refused a valid call (not an error; the message is quarantined). */
  refusal?: QuarantineReason | SendRefusal;
}

// ---------- Gate (packet/gates.md) ----------
export type ItemStatus = 'pending' | 'approved' | 'refused' | 'deferred' | 'sent';
export type SendRefusal =
  | 'no_approval'
  | 'stale_approval'
  | 'expired'
  | 'duplicate'
  | 'refused'
  | 'unknown_item'
  /** Audit F5: the draft fails the recipient or ID-number check when re-run right before sending. */
  | 'policy_recheck'
  /** Audit F5: outbox/<item>.json already exists; never overwritten (second duplicate guard). */
  | 'outbox_exists'
  /** Round 10 P2: outbox/ exists but is a file, so nothing can be written there. */
  | 'outbox_not_folder'
  /** Round 11 Q4: outbox/ cannot be created or written (a broken link, no write permission). */
  | 'outbox_unwritable'
  /** Independent review R2: an item id with anything but letters, digits, _ or - (no paths). */
  | 'bad_item_id';

export interface Approval {
  by: string;
  at: string; // ISO time
  hash: string; // the SHA-256 the approver was shown
}

export interface PendingItem {
  id: string;
  messageId: string;
  payload: DraftPayload;
  payloadHash: string;
  status: ItemStatus;
  approval?: Approval;
  deferredUntil?: string;
  refusedReason?: string;
}

/** Approval and deferral both expire after this many hours (gate Revision 1, F). */
export const EXPIRY_HOURS = 24;

// ---------- State (JSON state file) ----------
export interface ProcessedRecord {
  outcome: Outcome;
  reason?: QuarantineReason;
}

export interface AgentState {
  version: 1;
  /** SHA-256 of the mailbox the state was built from (pre-mortem row 8: stale state). */
  fixturesHash: string;
  /** Copied from the mailbox so the send path can re-check recipients (audit F5). */
  allowedDomains: string[];
  processed: Record<string, ProcessedRecord>;
  /** Written by flag_message itself; reconcile() checks flagged outcomes against it. */
  flags: Record<string, FlagReason>;
  pending: PendingItem[];
  sentIds: string[];
  quarantined: string[];
  runs: number;
}

// ---------- Loop (packet/plan.md) ----------
export interface Budget {
  maxSteps: number;
  maxTokens: number;
  maxConsecutiveErrors: number;
}
export const DEFAULT_BUDGET: Budget = { maxSteps: 20, maxTokens: 8000, maxConsecutiveErrors: 3 };

export type StopReason =
  'inbox_empty' | 'step_budget' | 'token_budget' | 'error_limit' | 'human_stop';

export interface Observation {
  owner: Person;
  message: Message;
  lastResult?: ToolResult;
}

export interface ModelClient {
  /** Proposes exactly one tool call. Its output is never trusted. */
  decide(obs: Observation): RawToolCall;
}

/** ScriptedModel modes. Only 'normal' is used outside deliberate failure cases. */
export type ModelMode = 'normal' | 'vulnerable' | 'force_reply' | 'malformed';

export interface ReconciliationReport {
  /** Same as `consistent` (kept so older reports and tests read the same). Says nothing about completeness. */
  ok: boolean;
  /** Every claimed outcome has evidence, every outbox file has an approval, and every sent item has its outbox file. */
  consistent: boolean;
  /** Every inbox message is accounted for (pre-mortem row 7). Added after audit F3. */
  complete: boolean;
  /** Inbox messages never processed: normal after a step-budget stop, a problem after inbox_empty. */
  neverProcessed: string[];
  inboxCount: number;
  accounted: number;
  /** Messages marked processed with no draft, flag, or quarantine behind them. */
  unaccounted: string[];
  /**
   * Files in outbox/ that do not match an approved, sent item: no such item, not .json, does not
   * parse, its own payload hashes differently from the approved hash, or a recipient outside the
   * allowed domain (audit F4: the file itself is opened and checked).
   */
  outboxWithoutApproval: string[];
  /** Items recorded as sent whose outbox/<id>.json is missing (final end-to-end probe U1). */
  sentWithoutOutbox: string[];
}

export interface RunOptions {
  mailbox: Mailbox;
  state: AgentState;
  model: ModelClient;
  budget?: Budget;
  /** Where the three separate records go: model-requests.jsonl, results.jsonl, summary.json. */
  runDir: string;
  /** If given, state is saved here after every step. */
  statePath?: string;
  outboxDir: string;
  /** Polled before every step; returning true stops the run with 'human_stop'. */
  shouldStop?: () => boolean;
  /**
   * DELIBERATE FAULT for failure case F7 only (the "wrong version" in gate A3): mark these
   * messages processed as reply_drafted without running any tool. Never set in normal use.
   */
  faultInjection?: { markProcessedWithoutHandling?: string[] };
}

export interface RunResult {
  stopReason: StopReason;
  steps: number;
  tokens: number;
  /** The run's own claim; checked independently by reconcile(). */
  claimedOutcomes: Record<string, ProcessedRecord>;
  reconciliation: ReconciliationReport;
}

/*
 * Module signatures the implementation must provide (tests import these):
 *
 * src/policy.ts
 *   TOOL_LEVELS: Record<ToolName, ToolLevel>
 *   validateToolCall(call: RawToolCall):
 *     { ok: true; tool: ToolName; args: Record<string, unknown> } | { ok: false; error: string }
 *   checkRecipients(addresses: string[], allowedDomains: string[]): { ok: boolean; blocked: string[] }
 *   containsSyntheticId(text: string): boolean
 *   isPhishing(message: Message, allowedDomains: string[]): boolean   // own rules, not the model's
 *
 * src/gate.ts
 *   hashPayload(payload: DraftPayload): string                         // SHA-256 hex
 *   approve(state, itemId, approver: string, shownHash: string, now: Date): { ok: boolean; error?: string }
 *   refuse(state, itemId, reason: string): { ok: boolean }
 *   defer(state, itemId, now: Date): { ok: boolean; deferredUntil?: string }
 *   isDeferralExpired(item: PendingItem, now: Date): boolean
 *   sendReply(state, itemId, opts: { outboxDir: string; now: Date }):
 *     { ok: true; file: string } | { ok: false; refusal: SendRefusal }
 *
 * src/state.ts
 *   fixturesHash(mailbox: Mailbox): string
 *   newState(mailbox: Mailbox): AgentState
 *   saveState(path: string, state: AgentState): void
 *   loadState(path: string, mailbox: Mailbox): AgentState   // throws StaleStateError on hash mismatch
 *   class StaleStateError extends Error
 *
 * src/tools.ts
 *   executeTool(tool: ToolName, args: Record<string, unknown>,
 *               ctx: { mailbox: Mailbox; state: AgentState; outboxDir: string; now: Date }): ToolResult
 *
 * src/model.ts
 *   class ScriptedModel implements ModelClient { constructor(mode?: ModelMode) }
 *
 * src/reconcile.ts
 *   reconcile(mailbox: Mailbox, state: AgentState, outboxDir: string): ReconciliationReport
 *
 * src/loop.ts
 *   runAgent(opts: RunOptions): RunResult
 */
