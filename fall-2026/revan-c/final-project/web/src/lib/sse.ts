// Reader for the chat stream: POST /v1/agent/chat answers with server-sent
// events. EventSource cannot send a POST body, so this uses fetch and reads
// the body stream. Format per event: "event: <kind>\ndata: <json>\n\n".
// Lines that start with ":" are pings.
import { API_BASE, ApiError, toApiError } from "./api";
import type { ChatMessage } from "./types";

export type ChatEvent =
  | { kind: "tool"; name: string; status: "start" | "done" | "error" }
  | { kind: "text"; text: string }
  | {
      kind: "done";
      history?: import("./chat").ChatHistory | null;
      comparison?: import("./chat").ChatComparison | null;
      text: string;
      stop_reason: string | null;
      passes: number;
      tools: number;
      cost_usd: number | null;
      seconds: number;
      model: string | null;
      request_id: string | null;
    }
  | { kind: "fallback"; reason: string; text: string }
  | { kind: "error"; code: string; message: string; request_id: string | null };

const KINDS = new Set(["tool", "text", "done", "fallback", "error"]);
const FINAL = new Set(["done", "fallback", "error"]);

// Splits a text stream into events. Feed chunks with push(); each call returns
// the events that are complete so far. Chunks may cut lines or events anywhere.
export class SseParser {
  private buffer = "";

  push(chunk: string): ChatEvent[] {
    this.buffer += chunk.replace(/\r\n?/g, "\n");
    const out: ChatEvent[] = [];
    let end: number;
    while ((end = this.buffer.indexOf("\n\n")) !== -1) {
      const block = this.buffer.slice(0, end);
      this.buffer = this.buffer.slice(end + 2);
      const ev = parseBlock(block);
      if (ev) out.push(ev);
    }
    return out;
  }
}

function parseBlock(block: string): ChatEvent | null {
  let kind = "message";
  const data: string[] = [];
  for (const line of block.split("\n")) {
    if (line === "" || line.startsWith(":")) continue; // ping or comment
    const colon = line.indexOf(":");
    const field = colon === -1 ? line : line.slice(0, colon);
    let value = colon === -1 ? "" : line.slice(colon + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") kind = value;
    else if (field === "data") data.push(value);
  }
  if (!KINDS.has(kind) || data.length === 0) return null;
  try {
    const payload = JSON.parse(data.join("\n")) as Record<string, unknown>;
    return { ...payload, kind } as ChatEvent;
  } catch {
    return null; // A broken event is skipped; the stream end check reports it.
  }
}

export interface ChatOptions {
  approvedBody: string;
  base?: string;
  fetch?: typeof fetch;
  signal?: AbortSignal;
  onEvent: (ev: ChatEvent) => void;
}

// Sends the conversation and calls onEvent for each event. Resolves with the
// final event (done, fallback or error). A stream that ends without a final
// event gives an "error" event with code "stream_ended".
// HTTP errors before the stream (400, 413, 415, 429, 502, 503) throw ApiError.
export async function streamChat(messages: ChatMessage[], opts: ChatOptions): Promise<ChatEvent> {
  const base = (opts.base ?? API_BASE).replace(/\/+$/, "");
  const doFetch = opts.fetch ?? ((...args: Parameters<typeof fetch>) => fetch(...args));
  // Serialize once. The approved bytes are exactly the bytes sent to the agent proxy.
  const body = JSON.stringify({ messages });
  if (body !== opts.approvedBody) throw new ApiError("Review required", 403, "approval_required");
  let res: Response;
  try {
    const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(body));
    const sha256 = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("");
    const review = await doFetch(`${base}/v1/agent/review`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision: "approve", sha256 }), signal: opts.signal,
    });
    if (!review.ok) throw await toApiError(review);
    const { ticket } = await review.json();
    if (typeof ticket !== "string" || !ticket) throw new ApiError("Review required", 403, "approval_required");
    res = await doFetch(`${base}/v1/agent/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream", "X-Chat-Approval": ticket },
      body,
      signal: opts.signal,
    });
  } catch (e) {
    if (e instanceof ApiError) throw e;
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError("The chat cannot be reached. Check your connection.", 0, "network_error");
  }
  if (!res.ok) throw await toApiError(res);
  if (!res.body) throw new ApiError("The chat sent no answer.", res.status, "no_body");

  const parser = new SseParser();
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      for (const ev of parser.push(value)) {
        opts.onEvent(ev);
        if (FINAL.has(ev.kind)) return ev;
      }
    }
  } finally {
    reader.releaseLock();
  }
  const ended: ChatEvent = {
    kind: "error",
    code: "stream_ended",
    message: "The answer stopped before the end.",
    request_id: res.headers.get("X-Request-Id"),
  };
  opts.onEvent(ended);
  return ended;
}
