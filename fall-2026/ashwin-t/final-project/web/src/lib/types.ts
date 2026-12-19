/**
 * Shapes the read-only adapter returns (C-014).
 *
 * Deliberately permissive where the backend is honest about not knowing:
 * `number | null` rather than `number`, and three-valued `truncated` rather
 * than a boolean. A type that cannot express "we did not measure this" pushes
 * the client into inventing a default, which is the whole failure mode this
 * project is arguing against.
 */

export type CitationStatus = "verified" | "mismatched" | "missing";
export type GateState = "valid" | "invalid" | "no_proposal";
export type StopReason =
  | "supported"
  | "insufficient_evidence"
  | "step_budget"
  | "time_budget"
  | "tool_error"
  | "refused"
  | string;

export interface AdapterProvenance {
  adapter: string | null;
  label: "replay" | "live" | "unknown";
  live: boolean | null;
  model: string | null;
  means: string;
}

export interface ScenarioProvenance {
  synthetic: boolean | null;
  injector?: string | null;
  split?: string | null;
  answerable?: boolean | null;
  deliberate_failure?: boolean | null;
  note: string;
}

export interface Duration {
  wall_s: number | null;
  model_s: number | null;
  unaccounted_s: number | null;
  telemetry_recorded: boolean;
  note: string | null;
}

export interface Action {
  name: string;
  target: string;
  params?: Record<string, unknown>;
}

/** Whether a run counts for the evaluation. Declared in eval/RUN-MANIFEST.json. */
export interface Selection {
  status: "selected" | "excluded" | "undeclared";
  scenario_id: string | null;
  arm: string | null;
  experiment: string | null;
  /** Why an excluded run was excluded. Always present when status is excluded. */
  reason: string | null;
  counts_toward_evaluation: boolean;
}

export interface RunSummary {
  run_id: string;
  scenario_id: string | null;
  catalogue_scenario_id: string | null;
  scenario_note: string | null;
  title: string | null;
  family: string | null;
  split: string | null;
  started_at: string | null;
  ended_at: string | null;
  steps_used: number | null;
  step_budget: number | null;
  evidence_count: number | null;
  stop_reason: StopReason | null;
  exit_code: number | null;
  proposal_id: string | null;
  /** proposal.json exists: the gate accepted the draft and built a Proposal. */
  has_proposal: boolean;
  /** draft.json exists: the agent concluded with a diagnosis and an action. */
  has_draft: boolean;
  /** Why the gate would refuse this draft, or null if it would not. */
  gate_refusal_reason: string | null;
  /**
   * Whether this run's latest approval is spent. `null` means there is no
   * approval to ask about, which is NOT the same as `false`. Not derivable
   * from `gate_refusal_reason`: that reports what the gate's show path
   * objects to, and after the 2026-12-18 restore it objects to nothing on
   * this run while release still refuses (C-018).
   */
  approval_spent: boolean | null;
  action: Action | null;
  diagnosis: string | null;
  repeats_suppressed: number | null;
  any_step_truncated: boolean | null;
  duration: Duration;
  provenance: AdapterProvenance;
  scenario_provenance: ScenarioProvenance;
  selection: Selection;
  unreadable?: string;
}

export interface Claim {
  claim_id: string;
  text: string;
  cites: string[];
  citation_status: CitationStatus | null;
  /** Human judgement against the frozen rubric. Never computed. */
  support_label: string | null;
}

export interface RunConfig {
  adapter_resolved?: string;
  model_requested?: string;
  num_ctx?: number;
  num_predict?: number;
  temperature?: number;
  seed?: number;
  input_token_ceiling?: number;
  prompt_char_budget?: number;
  step_budget?: number;
  time_budget_s?: number;
  per_call_timeout_s?: number;
  repeats_suppressed?: number;
  any_step_truncated?: boolean | null;
  [key: string]: unknown;
}

export interface Proposal {
  proposal_id: string;
  run_id: string;
  diagnosis: string;
  claims: string[];
  action: Action;
  evidence_version: string;
  world_version: string;
  fingerprint: string;
  built_at: string;
}

export interface RunDetail extends RunSummary {
  manifest: Record<string, unknown>;
  run_config: RunConfig | null;
  draft: { proposal_id: string; diagnosis: string; action: Action; claims: string[] } | null;
  claims: Claim[];
  proposal: Proposal | null;
  tools: Record<string, { summary: string; kind: string; read_only: boolean }>;
}

export interface Telemetry {
  prompt_chars: number | null;
  prompt_char_budget: number | null;
  prompt_tokens: number | null;
  input_token_ceiling: number | null;
  /** Three-valued: measured false, measured true, or never measured. */
  truncated: boolean | null;
  completion_tokens: number | null;
  latency_s: number | null;
  load_duration_s: number | null;
  prompt_eval_duration_s: number | null;
  eval_duration_s: number | null;
  served_by: string | null;
  call_deadline_s: number | null;
  evidence_total: number | null;
  evidence_included_full: number | null;
  evidence_included_ref: number | null;
  evidence_omitted: number | null;
  evidence_omitted_ids: string[];
  evidence_duplicates_dropped: string[];
  prompt_over_budget: boolean | null;
  model_error: string | null;
}

export interface Step {
  step: number;
  at: string;
  kind: string;
  thought: string | null;
  tool: string | null;
  args?: Record<string, unknown>;
  allowed: boolean | null;
  evidence_added: string[];
  repeat_of_step?: number | null;
  telemetry?: Telemetry | null;
  [key: string]: unknown;
}

export interface StepsPayload {
  run_id: string;
  steps: Step[];
  /** Wall seconds between consecutive steps. NOT model latency. */
  step_gaps_s: (number | null)[];
  latency_max_s: number | null;
  latency_total_s: number | null;
  telemetry_present: boolean;
}

export interface EvidenceRecord {
  evidence_id: string;
  kind: "log_line" | "trace_span" | "deploy_event" | string;
  source: string;
  locator: Record<string, unknown>;
  observed_at: string;
  content: string;
  sha256: string;
  cited: boolean;
  cited_by: string[];
  level: string | null;
}

export interface EvidencePayload {
  run_id: string;
  records: EvidenceRecord[];
  total: number;
  cited: number;
  uncited: number;
  by_kind: Record<string, number>;
  /** Levels among the records the agent COLLECTED. */
  by_level: Record<string, number>;
  /** Levels among the log lines that were THERE. The gap is what it skipped. */
  available: {
    log_files: number;
    log_lines: number;
    by_level: Record<string, number>;
    note: string;
  };
}

export interface ResolvedEvidence {
  run_id: string;
  record: EvidenceRecord;
  recorded_sha256: string;
  live_sha256: string | null;
  status: CitationStatus;
  resolved_text: string | null;
  resolved_truncated: boolean;
  resolve_error: string | null;
  context: {
    file: string;
    cited_line: number;
    first_line: number;
    total_lines: number;
    lines: { number: number; text: string; cited: boolean }[];
  } | null;
  note: string;
}

export interface FingerprintInput {
  name: "diagnosis" | "action" | "evidence_version" | "world_version";
  approved: unknown;
  live: unknown;
  changed: boolean;
}

export interface Approval {
  approval_id: string;
  proposal_id: string;
  fingerprint: string;
  approver: string;
  statement: string;
  approved_at: string;
  window_expires_at: string;
  run_id: string;
  /**
   * Whether this approval has already been refused once at release and is
   * therefore permanently dead (C-015). NOT derivable from the fingerprint:
   * ap-0001 is spent while its fingerprint matches, because the evidence was
   * restored and the authorization was not.
   */
  spent: boolean;
  usable: boolean;
  /** Every genuine refusal against it, oldest first. */
  refusals: { at: string | null; step: string | null; reason: string | null }[];
}

export interface GatePayload {
  run_id: string;
  state: GateState;
  has_proposal: boolean;
  proposal_id: string | null;
  approved_fingerprint: string | null;
  live_fingerprint: string | null;
  matches: boolean;
  inputs: FingerprintInput[];
  changed: string[];
  citations: { evidence_id: string; status: CitationStatus }[];
  approval: Approval | null;
  window: {
    state: "open" | "expired" | "unknown";
    expires_at: string | null;
    basis: string | null;
    seconds_left: number | null;
    window_seconds?: number;
  };
  gate_refusal: { reason: string; message: string; claims: Record<string, string> } | null;
  formula: string;
  note: string;
}

export interface ControlledFailure {
  run_id: string;
  planted: boolean;
  plant: {
    planted_at: string;
    target: { evidence_id: string; kind: string; locator: Record<string, unknown>; selection_rule: string };
    file: string;
    change: string;
    file_sha256_before: string;
    file_sha256_after: string;
    fingerprint_before: string;
    fingerprint_after: string;
  } | null;
  history: Record<string, unknown>[];
  restore_command: string;
  plant_command: string;
  note: string;
}

export interface Overview {
  api_version: string;
  counts: Record<string, number>;
  stop_reasons: Record<string, number>;
  /** The run list is a development history. This says so, in the payload. */
  selection: {
    available: boolean;
    frozen: boolean | null;
    manifest: string;
    policy: string | null;
    note: string;
  };
  not_measured: { what: string; state: string; detail: string }[];
}

export interface Health {
  api_version: string;
  read_only: boolean;
  write_endpoints: number;
  project_root: string;
  runs: number;
  note: string;
}

/* ---------------------------------------------------------- phase 2 */

export type Standing = "live" | "invalidated" | "spent" | "expired" | "unknown";

export interface ApprovalRecord {
  approval_id: string;
  run_id: string;
  proposal_id: string | null;
  approver: string | null;
  statement: string | null;
  at: string | null;
  fingerprint: string | null;
  /** C-015: refused once at release for a changed fingerprint, permanently dead. */
  spent: boolean;
  fingerprint_matches: boolean | null;
  changed: string[];
  window_state: string | null;
  window_expires_at: string | null;
  standing: Standing;
  permanent: boolean;
  /**
   * Where the EVIDENCE stands, reported separately from where the
   * AUTHORIZATION stands. Never derive one from the other: as of
   * 2026-12-18 `ap-0001` is `evidence_state: "matches"` and
   * `standing: "spent"` at the same time.
   */
  evidence_state: "matches" | "moved" | "unknown";
  /** Evidence restored to the approved bytes, approval still permanently dead. */
  restored_after_spend: boolean;
  /** Every genuine refusal against this approval, oldest first. Both are kept. */
  refusals: {
    at?: string | null;
    step?: string | null;
    reason?: string | null;
    spent_by?: string[] | null;
  }[];
}

export interface ApprovalsPayload {
  approvals: ApprovalRecord[];
  total: number;
  by_standing: Record<Standing, number>;
  releases: number;
  /** Genuine gate refusals. Excludes test-written entries (C-012). */
  refusals: number;
  /** Refusals written by a test run. Still in the log, never in the figure above. */
  refusals_flagged: number;
  refusal_reasons: string[];
  note: string;
}

export interface GateLogEntry {
  at?: string;
  event?: string;
  step?: string;
  run_id?: string;
  reason?: string;
  [key: string]: unknown;
  /** Kept, never removed. `see` points at the contract change that explains it. */
  _annotation?: { kind: string; note: string; see?: string } | null;
  _out_of_order?: boolean;
}

export interface GateLogPayload {
  /** Every entry on disk, in file order. Nothing is ever removed. */
  entries: GateLogEntry[];
  /** Entries on disk, flagged ones included. */
  total: number;
  /** Counts of GENUINE entries only -- the headline figures. */
  counts: Record<string, number>;
  /** Counts of the test-written entries, reported beside, never folded in. */
  counts_flagged: Record<string, number>;
  /** Counts over the whole file, for anyone reconciling against the raw log. */
  counts_all: Record<string, number>;
  total_genuine: number;
  flagged: number;
  refusals_genuine: number;
  refusals_flagged: number;
  note: string;
}

export interface Scenario {
  scenario_id: string;
  title: string;
  family: string;
  split: string;
  answerable: boolean;
  deliberate_failure: boolean;
  true_cause?: string;
  injector?: string;
}

export interface EvaluationPayload {
  report: {
    harness_version: string;
    rubric_version: string;
    split: string;
    experiment: string;
    freeze: Record<string, unknown>;
    caveats: string[];
    how_to_read: Record<string, unknown>;
    problems: string[];
    reportable_as_clean: boolean;
    arms: Record<
      string,
      {
        arm: string;
        scenarios_in_set: number;
        runs_found: number;
        citation_validity: Record<string, unknown>;
        claim_support: Record<string, unknown>;
        diagnosis: Record<string, number>;
        abstentions: Record<string, number>;
        context_telemetry: Record<string, unknown>;
        steps: Record<string, unknown>;
        per_scenario: Record<string, unknown>[];
      }
    >;
  } | null;
  /** Which report `report` is, and why that one. Never "the" evaluation. */
  chosen_file: string | null;
  chosen_experiment: string | null;
  chosen_because: string | null;
  /** Always false: `report` is never a C-023 corrected companion. */
  chosen_is_corrected: boolean | null;
  /** The corrected companion for the chosen report, if one exists. */
  chosen_corrected_by: string | null;
  /** Every report on disk: the frozen ones AND their corrected companions. */
  reports: EvaluationReportRow[];
  /** Just the companions, so a client can offer them without filtering. */
  corrected_companions: EvaluationReportRow[];
  available: string[];
  provenance: { state: string; path: string | null; note: string };
}

/**
 * One row in `reports`. A corrected companion is a SEPARATE file written by
 * `eval/report_correction.py` (C-023), never an edit of the frozen report, and
 * the two must never be shown as if they were the same thing.
 */
/** Three versions of the same run, and a reader must always know which is on screen. */
export type ReportVersion = "frozen" | "corrected" | "scored";

export interface EvaluationReportRow {
  version: ReportVersion;
  /** Set on a frozen row when a scored report derives from it. */
  scored_by_file?: string | null;
  summary: Pick<NonNullable<EvaluationPayload["report"]>,
    "experiment" | "split" | "harness_version" | "rubric_version" | "caveats" | "problems" | "reportable_as_clean"
  > & { arms: Record<string, Pick<NonNullable<EvaluationPayload["report"]>["arms"][string],
    "citation_validity" | "claim_support" | "diagnosis" | "runs_found" | "scenarios_in_set"> &
    { model?: { live_model_calls?: number }; reportable_as_clean?: boolean }> };
  file: string;
  experiment: string | null;
  split: string | null;
  modified_at: string | null;
  problems: number;
  corrected: boolean;
  kind: string;
  /** For a companion: the frozen report it corrects. */
  corrects: string | null;
  /** For a frozen report: its companion, if one exists. */
  corrected_by: string | null;
  correction_notes: string[] | null;
}
