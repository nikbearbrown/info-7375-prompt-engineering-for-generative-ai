import { describe, expect, it, vi } from "vitest";
import { ApiError, createClient, parseRetryAfter } from "@/lib/api";
import compareMx from "./fixtures/compare-us-mx-100.json";
import corridors from "./fixtures/corridors.json";

// A fetch fake that records (url, init) with types.
function fake(make: () => Response) {
  return vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(async () => make());
}

function json(body: unknown, status = 200, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...headers } });
}

describe("createClient", () => {
  it("gets corridors from data", async () => {
    const f = fake(() => json(corridors));
    const c = createClient({ base: "https://api.test/", fetch: f as unknown as typeof fetch });
    const list = await c.corridors();
    expect(list).toHaveLength(10);
    expect(f.mock.calls[0]![0]).toBe("https://api.test/v1/corridors");
  });

  it("posts compare with a JSON body and amount as a string", async () => {
    const f = fake(() => json(compareMx));
    const c = createClient({ base: "", fetch: f as unknown as typeof fetch });
    const r = await c.compare({ corridor: "US-MX", amount: "100", include_routes: true, include_banks: true });
    expect(r.results[0]!.rank).toBe(1);
    const init = f.mock.calls[0]![1] as RequestInit;
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ corridor: "US-MX", amount: "100", include_routes: true, include_banks: true });
  });

  it("builds the history query and skips undefined params", async () => {
    const f = fake(() => json({ data: [], next_cursor: null, from: "a", to: "b", checked_at: "c", stale_after_hours: 2 }));
    const c = createClient({ base: "", fetch: f as unknown as typeof fetch });
    await c.history({ corridor: "US-MX", amount: "100", provider: undefined, limit: 50 });
    expect(f.mock.calls[0]![0]).toBe("/v1/quotes/history?corridor=US-MX&amount=100&limit=50");
  });

  it("turns the API error format into ApiError", async () => {
    const f = vi.fn(async () => json({ error: { code: "unknown_corridor", message: "no such corridor", request_id: "abc" } }, 404));
    const c = createClient({ base: "", fetch: f as unknown as typeof fetch });
    const err = await c.compare({ corridor: "US-CA", amount: "100" }).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, code: "unknown_corridor", message: "no such corridor", requestId: "abc" });
  });

  it("handles a non-JSON error page", async () => {
    const f = vi.fn(async () => new Response("<html>Bad gateway</html>", { status: 502 }));
    const c = createClient({ base: "", fetch: f as unknown as typeof fetch });
    const err = await c.dataStatus().catch((e) => e);
    expect(err).toMatchObject({ status: 502, code: "http_502" });
  });

  it("reads Retry-After on 429", async () => {
    const f = vi.fn(async () => json({ error: { code: "rate_limited", message: "m", request_id: "x" } }, 429, { "Retry-After": "20" }));
    const c = createClient({ base: "", fetch: f as unknown as typeof fetch });
    const err = await c.dataStatus().catch((e) => e);
    expect(err).toMatchObject({ status: 429, retryAfterSeconds: 20 });
  });

  it("gives network_error when fetch throws, and passes abort through", async () => {
    const c1 = createClient({ base: "", fetch: (async () => { throw new TypeError("Failed to fetch"); }) as unknown as typeof fetch });
    expect(await c1.dataStatus().catch((e) => e)).toMatchObject({ status: 0, code: "network_error" });
    const c2 = createClient({ base: "", fetch: (async () => { throw new DOMException("aborted", "AbortError"); }) as unknown as typeof fetch });
    expect(await c2.dataStatus().catch((e) => e)).toMatchObject({ name: "AbortError" });
  });
});

describe("parseRetryAfter", () => {
  it("accepts whole seconds only", () => {
    expect(parseRetryAfter("12")).toBe(12);
    expect(parseRetryAfter(" 3 ")).toBe(3);
    expect(parseRetryAfter(null)).toBeNull();
    expect(parseRetryAfter("Wed, 21 Oct 2026 07:28:00 GMT")).toBeNull();
  });
});
