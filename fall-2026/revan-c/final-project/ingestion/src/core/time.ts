// Provider timestamps come as unix seconds, milliseconds, microseconds,
// nanoseconds or ISO text. We store them only when they make sense.

/** Allowed clock skew into the future before a provider time is ignored. */
const MAX_FUTURE_MS = 10 * 60_000;

/**
 * Converts a provider timestamp to a Date. Numbers: < 1e12 seconds, < 1e15 ms,
 * < 1e18 µs, else ns. Returns null for a missing, invalid, pre-2009 or
 * future value (the row keeps observed_at, which we always know).
 */
export function parseProviderTime(value: unknown, now: Date): Date | null {
  let ms: number;
  if (typeof value === 'number' || (typeof value === 'string' && /^\d+(\.\d+)?$/.test(value.trim()))) {
    const n = Number(value);
    if (!Number.isFinite(n) || n <= 0) return null;
    ms = n < 1e12 ? n * 1000 : n < 1e15 ? n : n < 1e18 ? n / 1e3 : n / 1e6;
  } else if (typeof value === 'string' && value.trim() !== '') {
    ms = Date.parse(value);
  } else {
    return null;
  }
  if (!Number.isFinite(ms)) return null;
  if (ms < Date.UTC(2009, 0, 1) || ms > now.getTime() + MAX_FUTURE_MS) return null;
  return new Date(Math.round(ms));
}
