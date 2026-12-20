// Checks that the saved live API responses have the fields the page types
// expect. The fixtures come from the public API (2026-12-17); real ids were
// replaced. If the API changes a field, this test shows it.
import { describe, expect, it } from "vitest";
import type { CompareResponse, Corridor, DataStatus, HistoryPage } from "@/lib/types";
import { QUOTE_AMOUNTS } from "@/lib/types";
import compareMxRaw from "./fixtures/compare-us-mx-100.json";
import compareGtRaw from "./fixtures/compare-us-gt-100.json";
import corridorsRaw from "./fixtures/corridors.json";
import statusRaw from "./fixtures/data-status.json";
import historyRaw from "./fixtures/history-us-mx-100-wise.json";

const DEC = /^-?\d+(\.\d+)?$/;
const isDec = (v: unknown) => typeof v === "string" && DEC.test(v);
const isDecOrNull = (v: unknown) => v === null || isDec(v);
const isTime = (v: unknown) => typeof v === "string" && !Number.isNaN(Date.parse(v));

const compareMx = compareMxRaw as unknown as CompareResponse;
const compareGt = compareGtRaw as unknown as CompareResponse;

describe("fixtures match the page types", () => {
  it("corridors", () => {
    const list = (corridorsRaw as { data: Corridor[] }).data;
    expect(list).toHaveLength(10);
    for (const c of list) {
      expect(c.code).toMatch(/^US-[A-Z]{2}$/);
      expect(c.source_currency).toBe("USD");
      expect(c.destination_currency).toMatch(/^[A-Z]{3}$/);
    }
  });

  it("data status", () => {
    const s = statusRaw as DataStatus;
    expect(isTime(s.checked_at)).toBe(true);
    expect(s.data.length).toBeGreaterThan(0);
    for (const j of s.data) {
      expect(typeof j.job).toBe("string");
      expect(typeof j.stale).toBe("boolean");
    }
  });

  it("compare results: decimals as strings, quote fields present", () => {
    expect(compareMx.results.length).toBeGreaterThan(0);
    expect(isDec(compareMx.reference!.rate)).toBe(true);
    compareMx.results.forEach((r, i) => {
      expect(r.rank).toBe(i + 1);
      for (const v of [r.effective_rate, r.benchmark_recipient, r.implied_cost_pct, r.implied_cost]) expect(isDec(v)).toBe(true);
      expect(Array.isArray(r.flags)).toBe(true);
      const q = r.quote;
      expect(typeof q.provider_name).toBe("string");
      expect(isDecOrNull(q.recipient_amount)).toBe(true);
      expect(isDecOrNull(q.sender_total)).toBe(true);
      expect(isTime(q.observed_at)).toBe(true);
    });
  });

  it("routes and banks", () => {
    const routes = compareMx.routes!;
    expect(routes.results.length).toBeGreaterThan(0);
    for (const r of routes.results) {
      expect(r.legs.map((l) => l.leg)).toEqual(["onramp", "transfer", "offramp"]);
      expect(r.flags).toContain("estimated");
      expect(isDec(r.recipient_amount)).toBe(true);
    }
    const banks = compareMx.banks!;
    expect(banks.results.length).toBeGreaterThan(0);
    for (const b of banks.results) {
      expect(b.flags).toContain("estimated");
      for (const v of [b.recipient_min, b.recipient_amount, b.recipient_max, b.total_cost.typical]) expect(isDec(v)).toBe(true);
    }
  });

  it("no route reason for Guatemala", () => {
    expect(compareGt.routes!.results).toHaveLength(0);
    expect(compareGt.routes!.no_route_reason).toBe("no_offramp");
  });

  it("history page", () => {
    const h = historyRaw as unknown as HistoryPage;
    expect(isTime(h.from) && isTime(h.to)).toBe(true);
    expect(h.data.length).toBeGreaterThan(0);
    expect(h.next_cursor === null || typeof h.next_cursor === "string").toBe(true);
  });

  it("the amount list matches the ingestion config", async () => {
    const fs = await import("node:fs");
    const path = await import("node:path");
    const src = fs.readFileSync(path.resolve(process.cwd(), "../ingestion/src/config.ts"), "utf8");
    const line = /export const AMOUNTS[^=]*=\s*\[([^\]]*)\]/.exec(src);
    expect(line).not.toBeNull();
    const amounts = line![1]!.split(",").map((s) => s.trim().replace(/^'|'$/g, ""));
    expect(amounts).toEqual([...QUOTE_AMOUNTS]);
  });
});
