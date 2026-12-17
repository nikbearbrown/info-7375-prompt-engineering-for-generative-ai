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
  action: Action | null;
  diagnosis: string | null;
  repeats_suppressed: number | null;
  any_step_truncated: boolean | null;
  duration: Duration;
  provenance: AdapterProvenance;
  scenario_provenance: ScenarioProvenance;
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
  by_level: Record<string, number>;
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
