"use client";
import { ApiError } from "@/lib/api";
import styles from "./StatusMessage.module.css";

export function errorText(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 429) {
      return err.retryAfterSeconds
        ? `Too many requests. Wait ${err.retryAfterSeconds} seconds, then try again.`
        : "Too many requests. Wait a minute, then try again.";
    }
    if (err.code === "network_error") return err.message;
    if (err.code === "unknown_corridor") return "Reminx has no data for this country.";
    if (err.code === "timeout") return "The database took too long to answer. Try again.";
    return `The request failed (${err.code}).`;
  }
  return "Something went wrong.";
}

export function ErrorMessage({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const requestId = error instanceof ApiError ? error.requestId : null;
  return (
    <div className={`${styles.box} ${styles.error}`} role="alert">
      <p>{errorText(error)}</p>
      {requestId && <p className={styles.small}>Request id: <code>{requestId}</code></p>}
      {onRetry && (
        <button type="button" className={styles.button} onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

export function EmptyMessage({ children }: { children: React.ReactNode }) {
  return <div className={styles.box}>{children}</div>;
}

export function LoadingRows({ label }: { label: string }) {
  return (
    <div className={styles.loading} role="status" aria-busy="true" aria-label={label}>
      <span className={styles.sr}>{label}</span>
      {Array.from({ length: 5 }, (_, i) => (
        <div key={i} className={styles.bar} aria-hidden="true" />
      ))}
    </div>
  );
}
