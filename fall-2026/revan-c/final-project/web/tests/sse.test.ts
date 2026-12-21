import { webcrypto, createHash } from "node:crypto";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api";
import { SseParser, streamChat, type ChatEvent } from "@/lib/sse";

if (!crypto.subtle) Object.defineProperty(crypto, "subtle", {value: webcrypto.subtle});

const approvedBody = JSON.stringify({ messages: [{ role: "user", content: "q" }] });
const STREAM = [
  ": ping\n\n",
  'event: tool\ndata: {"name":"compare_routes","status":"start"}\n\n',
  'event: tool\ndata: {"name":"compare_routes","status":"done"}\n\n',
  'event: text\ndata: {"text":"Wise gives "}\n\n',
  'event: text\ndata: {"text":"1,958.78 MXN."}\n\n',
  'event: done\ndata: {"text":"Wise gives 1,958.78 MXN.","stop_reason":"end_turn","passes":2,"tools":1,"tokens":{"input":1,"output":2},"cost_usd":0.0013,"seconds":8.0,"model":"claude-haiku-5-5","request_id":"r1"}\n\n',
].join("");

function bodyFrom(text: string, chunkSize: number): ReadableStream<Uint8Array> {
  const bytes = new TextEncoder().encode(text);
  let i = 0;
  return new ReadableStream({
    pull(c) {
      if (i >= bytes.length) return c.close();
      c.enqueue(bytes.slice(i, i + chunkSize));
      i += chunkSize;
    },
  });
}

function fakeFetch(res: Response) {
  return vi.fn(async () => res).mockResolvedValueOnce(Response.json({ticket:"once"})) as unknown as typeof fetch;
}

describe("SseParser", () => {
  it("parses events and skips pings", () => {
    const evs = new SseParser().push(STREAM);
    expect(evs.map((e) => e.kind)).toEqual(["tool", "tool", "text", "text", "done"]);
    expect(evs[2]).toEqual({ kind: "text", text: "Wise gives " });
  });

  it("gives the same events for any chunk size, including cuts inside UTF-8 and lines", () => {
    const whole = new SseParser().push(STREAM);
    for (const size of [1, 2, 3, 7, 50]) {
      const p = new SseParser();
      const out: ChatEvent[] = [];
      for (let i = 0; i < STREAM.length; i += size) out.push(...p.push(STREAM.slice(i, i + size)));
      expect(out).toEqual(whole);
    }
  });

  it("accepts CRLF line ends", () => {
    const evs = new SseParser().push('event: text\r\ndata: {"text":"a"}\r\n\r\n');
    expect(evs).toEqual([{ kind: "text", text: "a" }]);
  });

  it("skips unknown kinds and broken JSON", () => {
    const evs = new SseParser().push('event: other\ndata: {}\n\nevent: text\ndata: {bad\n\nevent: text\ndata: {"text":"ok"}\n\n');
    expect(evs).toEqual([{ kind: "text", text: "ok" }]);
  });
});

describe("streamChat", () => {
  it("streams events and returns the done event; sends the history as JSON", async () => {
    // Byte chunks of 5 cut the multi-byte characters in some tests; here ASCII plus a check below.
    const f = fakeFetch(new Response(bodyFrom(STREAM, 5), { status: 200, headers: { "Content-Type": "text/event-stream" } }));
    const seen: string[] = [];
    const last = await streamChat(
      [{ role: "user", content: "Cheapest to Mexico for $100?" }],
      { approvedBody: JSON.stringify({messages: [{ role: "user", content: "Cheapest to Mexico for $100?" }]}), base: "https://api.test", fetch: f, onEvent: (e) => seen.push(e.kind) },
    );
    expect(seen).toEqual(["tool", "tool", "text", "text", "done"]);
    expect(last.kind).toBe("done");
    if (last.kind === "done") expect(last.text).toBe("Wise gives 1,958.78 MXN.");
    const calls = vi.mocked(f).mock.calls;
    const [url, init] = calls[1]!;
    expect(calls[0]![0]).toBe("https://api.test/v1/agent/review");
    expect(JSON.parse(calls[0]![1]!.body as string)).toEqual({
      decision: "approve", sha256: createHash("sha256").update(init!.body as string).digest("hex"),
    });
    expect(new Headers(init!.headers).get("X-Chat-Approval")).toBe("once");
    expect(url).toBe("https://api.test/v1/agent/chat");
    expect(JSON.parse((init as RequestInit).body as string)).toEqual({
      messages: [{ role: "user", content: "Cheapest to Mexico for $100?" }],
    });
  });

  it("decodes UTF-8 cut across byte chunks", async () => {
    const text = 'event: done\ndata: {"text":"1–3 días ✓","stop_reason":"end_turn","passes":1,"tools":0,"cost_usd":0,"seconds":1,"model":null,"request_id":null}\n\n';
    const f = fakeFetch(new Response(bodyFrom(text, 1), { status: 200 }));
    const last = await streamChat([{ role: "user", content: "q" }], { approvedBody, base: "", fetch: f, onEvent: () => {} });
    expect(last.kind === "done" && last.text).toBe("1–3 días ✓");
  });

  it("returns an error event such as budget_exhausted", async () => {
    const f = fakeFetch(new Response('event: error\ndata: {"code":"budget_exhausted","message":"daily limit","request_id":"r2"}\n\n', { status: 200 }));
    const last = await streamChat([{ role: "user", content: "q" }], { approvedBody, base: "", fetch: f, onEvent: () => {} });
    expect(last).toMatchObject({ kind: "error", code: "budget_exhausted" });
  });

  it("reports a stream that ends without a final event", async () => {
    const f = fakeFetch(new Response('event: text\ndata: {"text":"half"}\n\n', { status: 200, headers: { "X-Request-Id": "r3" } }));
    const seen: ChatEvent[] = [];
    const last = await streamChat([{ role: "user", content: "q" }], { approvedBody, base: "", fetch: f, onEvent: (e) => seen.push(e) });
    expect(last).toMatchObject({ kind: "error", code: "stream_ended", request_id: "r3" });
    expect(seen.at(-1)).toEqual(last);
  });

  it("throws ApiError with Retry-After on 429", async () => {
    const f = fakeFetch(new Response('{"error":{"code":"rate_limited","message":"too many requests; try again later","request_id":"r4"}}', {
      status: 429,
      headers: { "Retry-After": "12", "Content-Type": "application/json" },
    }));
    const err = await streamChat([{ role: "user", content: "q" }], { approvedBody, base: "", fetch: f, onEvent: () => {} }).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 429, code: "rate_limited", requestId: "r4", retryAfterSeconds: 12 });
  });

  it("throws ApiError on 503 (chat off)", async () => {
    const f = fakeFetch(new Response('{"error":{"code":"agent_unavailable","message":"chat is off","request_id":"r5"}}', { status: 503 }));
    const err = await streamChat([{ role: "user", content: "q" }], { approvedBody, base: "", fetch: f, onEvent: () => {} }).catch((e) => e);
    expect(err).toMatchObject({ status: 503, code: "agent_unavailable" });
  });

  it("throws network_error when fetch fails", async () => {
    const f = vi.fn(async () => { throw new TypeError("Failed to fetch"); }) as unknown as typeof fetch;
    const err = await streamChat([{ role: "user", content: "q" }], { approvedBody, base: "", fetch: f, onEvent: () => {} }).catch((e) => e);
    expect(err).toMatchObject({ status: 0, code: "network_error" });
  });
});

it("rejects edits to approved text before registration", async () => {
  const f = vi.fn();
  await expect(streamChat([{ role: "user", content: "changed" }], {approvedBody, fetch: f, onEvent: () => {}}))
    .rejects.toMatchObject({code: "approval_required"});
  expect(f).not.toHaveBeenCalled();
});
