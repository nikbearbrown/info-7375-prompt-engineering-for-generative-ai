// Bounded retry for transient failures: exponential backoff with full jitter,
// honours Retry-After, and never waits past the run deadline.

import { IngestError, toIngestError } from './errors.ts';

export interface RetryOptions {
  maxAttempts: number;
  baseDelayMs: number;
  maxDelayMs: number;
  /** Absolute time (ms since epoch) after which no new attempt starts. */
  deadline: number;
  now?: () => number;
  sleep?: (ms: number) => Promise<void>;
  random?: () => number;
}

export interface RetryResult<T> {
  value: T;
  attempts: number;
}

export const defaultSleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

export async function withRetry<T>(fn: (attempt: number) => Promise<T>, opts: RetryOptions): Promise<RetryResult<T>> {
  const now = opts.now ?? Date.now;
  const sleep = opts.sleep ?? defaultSleep;
  const random = opts.random ?? Math.random;

  for (let attempt = 1; ; attempt += 1) {
    try {
      return { value: await fn(attempt), attempts: attempt };
    } catch (raw) {
      const err = toIngestError(raw);
      err.attempts = attempt;
      if (!err.transient || attempt >= opts.maxAttempts) throw err;

      const backoff = random() * Math.min(opts.maxDelayMs, opts.baseDelayMs * 2 ** (attempt - 1));
      const wait = Math.max(backoff, err.retryAfterMs ?? 0);
      if (now() + wait >= opts.deadline) {
        const stop = new IngestError('deadline_exceeded', `Retry wait of ${Math.round(wait)} ms passes the run deadline (${err.message})`);
        stop.attempts = attempt;
        throw stop;
      }
      await sleep(wait);
    }
  }
}
