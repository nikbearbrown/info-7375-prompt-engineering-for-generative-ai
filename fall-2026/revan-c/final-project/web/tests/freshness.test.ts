import { describe, expect, it } from "vitest";
import { freshnessOf, jobText } from "@/lib/freshness";
import type { DataStatus } from "@/lib/types";

import type { JobStatus } from "@/lib/types";

const job = (name: string, at: string | null, stale = false): JobStatus => ({
  job: name,
  last_run: null,
  last_success_at: at,
  stale,
});
const status = (...data: JobStatus[]): DataStatus => ({ checked_at: "2026-12-17T23:00:00Z", stale_after_hours: 2, data });

describe("freshnessOf", () => {
  it("is ok and gives the oldest provider success when nothing is stale", () => {
    const f = freshnessOf(status(
      job("remittance:wise", "2026-12-17T23:03:00Z"),
      job("remittance:western_union", "2026-12-17T23:02:00Z"),
      job("fx", "2026-12-17T22:08:00Z"),
    ));
    expect(f).toEqual({ level: "ok", quotesUpdatedAt: "2026-12-17T23:02:00Z", staleJobs: [], issues: [] });
  });
  it("warns when only fx or network fees are stale", () => {
    const f = freshnessOf(status(job("remittance:wise", "2026-12-17T23:03:00Z"), job("fx", "2026-12-17T19:00:00Z", true)));
    expect(f.level).toBe("warn");
    expect(f.staleJobs).toEqual(["fx"]);
  });
  it("is stale when a provider job is stale or never succeeded", () => {
    expect(freshnessOf(status(job("remittance:wise", "2026-12-17T19:00:00Z", true))).level).toBe("stale");
    expect(freshnessOf(status(job("remittance:wise", null), job("fx", "2026-12-17T23:00:00Z"))).level).toBe("stale");
  });
  it("counts a partial run as new data (last_data_at over last_success_at)", () => {
    const wise: JobStatus = { ...job("remittance:wise", "2026-12-17T18:00:00Z"), last_data_at: "2026-12-17T23:03:00Z" };
    const f = freshnessOf(status(wise));
    expect(f.level).toBe("ok");
    expect(f.quotesUpdatedAt).toBe("2026-12-17T23:03:00Z");
    // null last_data_at means no data yet, even with an old success field.
    expect(freshnessOf(status({ ...wise, last_data_at: null })).quotesUpdatedAt).toBeNull();
  });
  it("warns and lists the sources that did not report, without marking the data old", () => {
    const fx: JobStatus = { ...job("fx", "2026-12-17T20:00:00Z"), last_data_at: "2026-12-17T22:11:00Z",
      issues: [{ provider: "Quidax", message: "no usdcusdt buy price" }] };
    const f = freshnessOf(status(job("remittance:wise", "2026-12-17T23:03:00Z"), fx, { ...job("network-fees", "x"), issues: null }));
    expect(f.level).toBe("warn");
    expect(f.staleJobs).toEqual([]);
    expect(f.issues).toEqual([{ job: "fx", provider: "Quidax", message: "no usdcusdt buy price" }]);
  });
  it("is unknown with no data", () => {
    expect(freshnessOf(null).level).toBe("unknown");
    expect(freshnessOf(status()).level).toBe("unknown");
  });
  it("names jobs in plain words", () => {
    expect(jobText("remittance:wise")).toBe("Wise quotes");
    expect(jobText("other")).toBe("other");
  });
});
