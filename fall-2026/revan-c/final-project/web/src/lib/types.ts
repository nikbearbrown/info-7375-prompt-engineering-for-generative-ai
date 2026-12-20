// Types for the parts of the Reminx Go API that the page uses.
// Source of truth: backend/openapi.yaml. Money and rates are decimal strings.
// null means "unknown". Times are UTC ISO strings.

export type Decimal = string;

export interface Corridor {
  code: string;
  source_country: string;
  destination_country: string;
  source_currency: string;
  destination_currency: string;
}

export interface JobStatus {
  job: string;
  last_run: { id: string; status: string; started_at: string; finished_at: string | null } | null;
  last_success_at: string | null;
  // Newest run that stored data (success or partial). Optional: older API versions do not send it.
  last_data_at?: string | null;
  stale: boolean;
  // Errors of the newest finished run: sources that did not report all their data.
  // null when the API could not read them; absent from older API versions.
  issues?: JobIssue[] | null;
}

export interface JobIssue {
  provider: string;
  message: string;
}

export interface DataStatus {
  checked_at: string;
  stale_after_hours: number;
  data: JobStatus[];
}

export interface Method {
  code: string;
  category: string | null;
}

export interface Quote {
  id: number;
  provider: string;
  provider_name: string;
  corridor: string;
  variant: string;
  send_currency: string;
  receive_currency: string;
  sender_total: Decimal | null;
  recipient_amount: Decimal | null;
  rate: Decimal | null;
  fee: { amount: Decimal | null; currency: string | null; inclusion: string | null } | null;
  pay_in: Method | null;
  pay_out: Method | null;
  payout_service: string | null;
  delivery: { min_minutes: number | null; max_minutes: number | null; speed_label: string | null } | null;
  quote_type: string;
  observed_at: string;
  stale: boolean;
}

export interface Reference {
  id: number;
  source: string;
  base: string;
  quote: string;
  rate: Decimal;
  is_fallback: boolean;
  provider_timestamp: string | null;
  observed_at: string;
}

export type CompareFlag = "stale" | "negative_cost" | "outlier" | "reference_fallback";

export interface CompareResult {
  rank: number;
  quote_id: number;
  effective_rate: Decimal;
  benchmark_recipient: Decimal;
  implied_cost_pct: Decimal;
  implied_cost: Decimal;
  flags: CompareFlag[];
  quote: Quote;
}

export type ExcludedReason =
  | "currency_mismatch"
  | "quality_not_ok"
  | "stale"
  | "sender_total_unknown"
  | "invalid_amount"
  | "no_reference_rate"
  | "reference_out_of_window";

export interface Excluded {
  quote_id: number;
  provider: string;
  variant: string;
  reason: ExcludedReason;
}

export type RouteFlag =
  | "estimated"
  | "top_of_book"
  | "depth_unknown"
  | "fee_unknown"
  | "fee_model_unknown"
  | "fee_date_unknown"
  | "parallel_market"
  | CompareFlag;

export interface RouteLeg {
  leg: "onramp" | "transfer" | "offramp";
  venue: string;
  chain: string | null;
  in_amount: Decimal;
  in_currency: string;
  out_amount: Decimal;
  out_currency: string;
  fee: Decimal | null;
  fee_currency: string | null;
  rate: Decimal | null;
  evidence: string[];
  checked_on: string | null;
}

export interface Route {
  rank: number;
  direct_rank: number;
  route_id: string;
  funding_method: "ach" | "card";
  timing?: { summary: string; funding: string; network?: string; payout?: string };
  asset: "USDC" | "USDT";
  chain: string;
  offramp: string;
  sender_total: Decimal;
  recipient_amount: Decimal;
  effective_rate: Decimal;
  benchmark_recipient: Decimal;
  implied_cost_pct: Decimal;
  implied_cost: Decimal;
  fees_checked_on: string | null;
  flags: RouteFlag[];
  legs: RouteLeg[];
  alternatives: { route_id: string; chain: string; recipient_amount: Decimal; effective_rate: Decimal }[];
}

export type RouteExcludedReason =
  | "chain_not_supported"
  | "missing_leg_data"
  | "stale_leg"
  | "insufficient_liquidity"
  | "below_minimum"
  | "no_reference_rate"
  | "reference_out_of_window";

export interface Routes {
  results: Route[];
  excluded: { route_id: string; reason: RouteExcludedReason }[];
  no_route_reason: "no_offramp" | "invalid_amount" | null;
  notes: string[];
}

export interface FeeRange {
  min: Decimal;
  typical: Decimal;
  max: Decimal;
}

export type BankFlag =
  | "estimated"
  | "spread_estimated"
  | "fee_date_unknown"
  | CompareFlag;

export interface Bank {
  rank: number;
  direct_rank: number;
  bank_id: string;
  bank: string;
  product: string;
  name: string;
  sender_total: Decimal;
  recipient_amount: Decimal;
  recipient_min: Decimal;
  recipient_max: Decimal;
  effective_rate: Decimal;
  benchmark_recipient: Decimal;
  implied_cost_pct: Decimal;
  implied_cost: Decimal;
  total_cost: FeeRange;
  breakdown: { kind: "send" | "receive" | "swift" | "fx_spread"; cost: FeeRange; pct: FeeRange | null }[];
  speed: string | null;
  fx_note: string | null;
  source: string | null;
  fees_checked_on: string | null;
  flags: BankFlag[];
  evidence: string[];
}

export type BankExcludedReason =
  | "usd_payout"
  | "above_maximum"
  | "below_minimum"
  | "fees_exceed_amount"
  | "missing_leg_data";

export interface Banks {
  results: Bank[];
  excluded: { bank_id: string; reason: BankExcludedReason }[];
  no_bank_reason: "invalid_amount" | "no_banks" | "no_reference_rate" | "reference_out_of_window" | null;
  notes: string[];
}

export interface CompareRequest {
  corridor: string;
  amount: string;
  provider?: string;
  pay_in?: string[];
  pay_out?: string[];
  include_stale?: boolean;
  include_routes?: boolean;
  include_banks?: boolean;
}

export interface CompareResponse {
  checked_at: string;
  corridor: string;
  amount: string;
  stale_after_hours: number;
  reference_window_hours: number;
  reference: Reference | null;
  results: CompareResult[];
  excluded: Excluded[];
  notes: string[];
  routes?: Routes;
  banks?: Banks;
}

export interface QuotePage {
  checked_at: string;
  stale_after_hours: number;
  data: Quote[];
  next_cursor: string | null;
}

export interface HistoryPage extends QuotePage {
  from: string;
  to: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

// The stored quote amounts (same list as ingestion/src/config.ts).
export const QUOTE_AMOUNTS = ["1", "10", "50", "100", "200", "500", "1000", "5000", "10000"] as const;

export interface RouteHistory {
  from: string;
  to: string;
  currency: string;
  data: {
    route_id: string;
    as_of: string;
    recipient_amount: Decimal;
    sender_total: Decimal;
  }[];
}
