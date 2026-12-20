// Chat rules (pure, no network). The API is stateless: the page sends the
// earlier questions and answers as plain text with each new question.
import { ApiError } from "./api";
import type { ChatMessage } from "./types";

// Limits from POST /v1/agent/chat (backend/openapi.yaml).
export const MAX_USER_MESSAGES = 20;
export const MAX_QUESTION_CHARS = 2000;
export const MAX_ANSWER_CHARS = 8000;
export const MAX_BODY_BYTES = 60_000; // API limit is 64 KB; keep a margin

export interface Turn {
  history?: ChatHistory | null;
  comparison?: ChatComparison | null;
  id: number;
  question: string;
  answer: string; // streamed text, then the final text
  status: "streaming" | "done" | "fallback" | "error" | "stopped";
  tool: string | null; // the tool running now
  error: string | null;
  meta: { seconds: number; model: string | null } | null;
}

// Earlier turns with a full answer, then the new question. Failed and stopped
// turns are left out (roles must alternate). Long answers are cut to the API
// limit. The oldest turns are dropped until the body fits.
export function buildHistory(turns: Turn[], question: string): ChatMessage[] {
  const pairs: ChatMessage[][] = turns
    .filter((t) => (t.status === "done" || t.status === "fallback") && t.answer.trim() !== "")
    .map((t) => [
      { role: "user", content: t.question },
      { role: "assistant", content: t.answer.slice(0, MAX_ANSWER_CHARS) },
    ]);
  const last: ChatMessage = { role: "user", content: question };
  while (pairs.length > MAX_USER_MESSAGES - 1) pairs.shift();
  const size = (m: ChatMessage[]) => new TextEncoder().encode(JSON.stringify({ messages: m })).length;
  let messages = [...pairs.flat(), last];
  while (pairs.length > 0 && size(messages) > MAX_BODY_BYTES) {
    pairs.shift();
    messages = [...pairs.flat(), last];
  }
  return messages;
}

// Questions asked in this chat (all turns count, as the page shows them).
export function questionsLeft(turns: Turn[]): number {
  return Math.max(0, MAX_USER_MESSAGES - turns.length);
}

export const TOOL_TEXT: Record<string, string> = {
  list_supported_corridors: "Checking the supported countries…",
  get_data_status: "Checking how fresh the data is…",
  get_latest_quotes: "Reading the latest quotes…",
  compare_routes: "Comparing providers, routes and banks…",
  get_quote_history: "Reading the price history…",
};

export function toolText(name: string): string {
  return TOOL_TEXT[name] ?? "Looking up data…";
}

// Plain-word text for chat errors: stream error codes and HTTP errors.
export function chatErrorText(code: string, retryAfter?: number | null): string {
  switch (code) {
    case "approval_required":
      return "Approval expired or the request changed. Review and approve the question again.";
    case "budget_exhausted":
      return "The chat has reached its daily limit. Try again tomorrow. The comparison on this page still works.";
    case "rate_limited":
      return retryAfter
        ? `Too many questions. Wait ${retryAfter} seconds, then ask again.`
        : "Too many questions. Wait a minute, then ask again.";
    case "busy":
      return "The chat is busy. Try again in a moment.";
    case "timeout":
      return "The answer took too long. Try a shorter question.";
    case "agent_unavailable":
      return "The chat is off at the moment. The comparison on this page still works.";
    case "network_error":
      return "The chat cannot be reached. Check your connection.";
    case "model_request_error":
      return "The AI model is not available at the moment. Try again later.";
    case "limit_reached":
      return "The question needed too many steps. Try a simpler question.";
    case "stream_ended":
    case "agent_stream_error":
      return "The answer stopped before the end. Try again.";
    case "invalid_body":
    case "invalid_parameter":
    case "body_too_large":
      return "The question could not be sent. Try a shorter question or start a new chat.";
    default:
      return "The chat had a problem. Try again.";
  }
}

export function errorFrom(e: unknown): string {
  if (e instanceof ApiError) return chatErrorText(e.code, e.retryAfterSeconds);
  return chatErrorText("internal");
}

// Example questions for the selected corridor and amount.
export function exampleQuestions(country: string, amountLabel: string): string[] {
  return [
    `What is the cheapest way to send ${amountLabel} to ${country}?`,
    `Is a stablecoin route cheaper than Wise for ${amountLabel} to ${country}?`,
    "How fresh is the data?",
  ];
}

interface Payout {
  difference?: {provider:string; amount:string};
  sender_total: string;
  recipient_amount: string;
  effective_rate: string;
  flags: string[];
}
export type Payment = Payout & (
  | {provider_name: string; pay_in_method: string | null; pay_in: string | null;
     pay_out: string | null; payout_service?: string | null; fee: string | null; fee_currency: string | null; observed_at: string; delivery?: string | null; delivery_minutes?: [number | null, number | null]}
  | {asset: string; chain: string; funding_method: string; offramp: string;
     timing?: {summary: string; funding?: string; network?: string; payout?: string} | null; fees_checked_on: string | null;
     legs: {out_amount?:string; out_currency?:string; leg: string; venue: string; fee: string | null; fee_currency: string}[]}
  | {name: string; speed?: string; total_cost_usd?: {typical:string}; recipient_min: string; recipient_max: string; fees_checked_on: string | null}
);
interface HistoryValue {recipient_amount:string; observed_at:string}
export interface ChatHistory {
  hours?: number;
  lines?: {provider_name?: string; route_id?: string; pay_in?: string; pay_out?: string;
           currency: string; samples:[string,string,string|null][]}[];
  amount: string;
  corridor: string;
  from: string;
  to: string;
  partial: boolean;
  series: {provider_name:string; pay_in:string; pay_out:string; receive_currency:string;
           lowest:HistoryValue; highest:HistoryValue; last:HistoryValue; points:number}[];
}
export interface ChatComparison {
  view?: "compare" | "flow" | "fees" | "recipient" | "time";
  reference?: string | null;
  amount: string;
  corridor: string;
  checked_at: string;
  currency: string;
  rows: Payment[];
  filtered: boolean;
}
