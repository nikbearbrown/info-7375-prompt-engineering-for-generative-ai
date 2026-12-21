// Thin client for the local DayThread API (server/app.py). Every call reaches the real backend;
// errors keep the backend's reason code so the UI can show it verbatim.

export class ApiError extends Error {
  code: string
  status: number
  constructor(code: string, status: number) {
    super(code)
    this.code = code
    this.status = status
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const text = await res.text()
  const data = text ? JSON.parse(text) : null
  if (!res.ok) {
    const code = data?.code ?? data?.detail?.code ?? (typeof data?.detail === "string" ? data.detail : null)
    throw new ApiError(code ?? `http_${res.status}`, res.status)
  }
  return data as T
}

export const api = {
  get: <T,>(path: string) => call<T>("GET", path),
  post: <T,>(path: string, body?: unknown) => call<T>("POST", path, body ?? {}),
}

export type Rate = { num: number; den: number; value: number | null }
export type Metrics = {
  TP: number; FP: number; TN: number; FN: number
  precision: Rate; recall: Rate; fpr: Rate; f2: Rate
}

export type SentenceRow = {
  turn_id: string; sentence: string; char_start: number; char_end: number
  model_score: number | null; threshold: number | null; model_revision: string | null
  model_flag: boolean | null; rules: Record<string, boolean>; rule_reasons: string[]
  final: "concern" | "no_concern" | "needs_review"; keyword_baseline?: string[]
}

export type TraceEntry = {
  step: number; kind: "tool_call" | "notice" | "stop"; name: string; outcome: string
  turns_used: number; tool_calls_used: number; detail: Record<string, unknown>
}

export type Turn = { turn_id: string; speaker: string; text: string; turn_index: number; sha256: string }

export type SessionDetail = {
  session_id: string
  turns: Turn[]
  report: { status: string | null; reasons?: string[]; review_item_ids?: string[]; sentences?: SentenceRow[]; not_checked?: string }
  run: null | { exit_reason: string; trace: TraceEntry[]; max_turns: number; max_tool_calls: number; turns_unprocessed: number; at: string }
  integrity: { ok: boolean; problems: string[] }
}

export type Proposal = {
  proposal_id: string; proposal_version: number; review_item_id: string; status: string
  action: { type: string; target: string; payload: Record<string, unknown> }; created_at: string; expires_at: string
}

export type ReviewItem = {
  review_item_id: string; client_id: string; session_id: string; day: string; turn_id: string
  concern_type: string; current_proposal_id: string; created_at: string; sentence: string
  model_score: string | null; threshold: string | null; proposal: Proposal | null; versions: Proposal[]
  decisions: { decision_id: string; proposal_id: string; decision: string; reviewer: string; note: string; decided_at: string; expires_at: string | null; snapshot_request_id: string; snapshot_digest: string }[]
  receipts: Record<string, unknown>[]
}

export type Snapshot = {
  review_item_id: string; proposal_id: string; digest: string; request_id: string; requested_at: string
  content: {
    proposal_version: number; client_id: string; session_id: string; day: string; proposal_created_at: string; expires_at: string
    evidence: { observation_id: string; turn_id: string; speaker: string; quote: string; char_start: number; char_end: number; interpretation: string; turn_sha256: string; context: { before: { turn_id: string; speaker: string; text: string }[]; after: { turn_id: string; speaker: string; text: string }[] } }[]
    checks: { sentence: string; model_score: string | null; threshold: string | null; model_revision: string | null; model_flag: boolean | null; rules: Record<string, boolean>; rule_reasons: string[]; final: string }[]
    proposed_action: { type: string; target: string; payload: Record<string, unknown> }
  }
}
