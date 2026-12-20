"use client";
import type { DataStatus } from "@/lib/types";
import { freshnessOf, jobText, type FreshnessIssue } from "@/lib/freshness";
import { formatAge, formatLocalTime, formatUtcTime } from "@/lib/format";
import styles from "./FreshnessBadge.module.css";

interface Props {
  status: DataStatus | null;
  error: boolean;
  now?: Date;
}

export function FreshnessBadge({ status, error, now }: Props) {
  if (error) {
    return (
      <p className={`${styles.badge} ${styles.unknown}`} role="status">
        Data freshness is unknown: the status check failed.
      </p>
    );
  }
  if (!status) {
    return (
      <p className={`${styles.badge} ${styles.loading}`} role="status" aria-busy="true">
        Checking data freshness…
      </p>
    );
  }
  const f = freshnessOf(status);
  const when = f.quotesUpdatedAt;
  const time = when ? (
    <>
      <strong>{formatUtcTime(when)}</strong> ({formatLocalTime(when)} your time, {formatAge(when, now)})
    </>
  ) : (
    "an unknown time"
  );
  const stale = f.staleJobs.map(jobText).join(", ");
  return (
    <div className={`${styles.badge} ${styles[f.level]}`} role="status">
      <span className={styles.dot} aria-hidden="true" />
      <div>
        {f.level === "stale" && <p className={styles.title}>Warning: some quotes are old.</p>}
        <p>
          Quotes updated at {time}. Reminx checks providers every hour.
        </p>
        {f.staleJobs.length > 0 && <p>Not updated in the last {status.stale_after_hours} hours: {stale}.</p>}
        {f.issues.length > 0 && (
          <details className={styles.issues}>
            <summary>
              Some sources did not report in the last update: {issueSources(f.issues)}. Data from the other sources is up to date.
            </summary>
            <ul>
              {f.issues.map((i, n) => (
                <li key={n}>
                  <strong>{i.provider || jobText(i.job)}</strong>: {i.message}
                </li>
              ))}
            </ul>
          </details>
        )}
      </div>
    </div>
  );
}

// The sources once each, in order: "Quidax, Bitso".
function issueSources(issues: FreshnessIssue[]): string {
  return [...new Set(issues.map((i) => i.provider || jobText(i.job)))].join(", ");
}
