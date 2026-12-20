// Freshness of the data for the badge. Pure logic, no network.
import type { DataStatus, JobStatus } from "./types";

export type FreshnessLevel = "ok" | "warn" | "stale" | "unknown";

export interface FreshnessIssue {
  job: string;
  provider: string;
  message: string;
}

export interface Freshness {
  level: FreshnessLevel;
  // Oldest last data time of the provider quote jobs: all providers have data from this time or newer.
  quotesUpdatedAt: string | null;
  staleJobs: string[];
  // Sources that did not report all their data in the newest run. The data of the other sources is still new.
  issues: FreshnessIssue[];
}

// A partial run stored the data of every source that worked, so it counts as new data.
// Older API versions send only last_success_at.
export function dataAt(j: JobStatus): string | null {
  return j.last_data_at !== undefined ? j.last_data_at : j.last_success_at;
}

const QUOTE_JOB = /^remittance:/;

// "stale": a provider quote job stored no data in the stale window.
// "warn": only the reference-rate or network-fee job is stale (cost % and routes may be older),
//         or some sources did not report in the newest run.
export function freshnessOf(status: DataStatus | null): Freshness {
  if (!status || status.data.length === 0) return { level: "unknown", quotesUpdatedAt: null, staleJobs: [], issues: [] };
  const quoteJobs = status.data.filter((j) => QUOTE_JOB.test(j.job));
  const staleJobs = status.data.filter((j) => j.stale).map((j) => j.job);
  let oldest: string | null = null;
  let missing = false;
  for (const j of quoteJobs) {
    const at = dataAt(j);
    if (!at) {
      missing = true;
      continue;
    }
    if (oldest === null || Date.parse(at) < Date.parse(oldest)) oldest = at;
  }
  const issues = status.data.flatMap((j) => (j.issues ?? []).map((i) => ({ job: j.job, provider: i.provider, message: i.message })));
  const quoteStale = quoteJobs.some((j) => j.stale) || missing || quoteJobs.length === 0;
  const level: FreshnessLevel = quoteStale ? "stale" : staleJobs.length > 0 || issues.length > 0 ? "warn" : "ok";
  return { level, quotesUpdatedAt: oldest, staleJobs, issues };
}

export const JOB_TEXT: Record<string, string> = {
  "remittance:wise": "Wise quotes",
  "remittance:western_union": "Western Union quotes",
  fx: "reference exchange rates and exchange prices",
  "network-fees": "blockchain network fees",
};

export function jobText(job: string): string {
  return JOB_TEXT[job] ?? job;
}
