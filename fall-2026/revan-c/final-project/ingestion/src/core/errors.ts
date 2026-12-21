// Error categories match the CHECK constraint on ingestion_errors.error_category.

export type ErrorCategory =
  | 'timeout'
  | 'throttled'
  | 'blocked'
  | 'http_transient'
  | 'http_permanent'
  | 'invalid_payload'
  | 'provider_error'
  | 'unsupported_route'
  | 'validation_rejected'
  | 'db_error'
  | 'deadline_exceeded'
  | 'internal_error';

/** Categories worth another attempt inside the same run. */
const TRANSIENT: ReadonlySet<ErrorCategory> = new Set(['timeout', 'throttled', 'http_transient']);

/** Categories that stop all further requests to the provider for this run. */
const STOP_PROVIDER: ReadonlySet<ErrorCategory> = new Set(['blocked', 'deadline_exceeded']);

export class IngestError extends Error {
  readonly category: ErrorCategory;
  readonly retryAfterMs: number | undefined;
  attempts: number;

  constructor(category: ErrorCategory, safeMessage: string, options: { retryAfterMs?: number; cause?: unknown } = {}) {
    super(safeMessage, { cause: options.cause });
    this.name = 'IngestError';
    this.category = category;
    this.retryAfterMs = options.retryAfterMs;
    this.attempts = 1;
  }

  get transient(): boolean {
    return TRANSIENT.has(this.category);
  }

  get stopsProvider(): boolean {
    return STOP_PROVIDER.has(this.category);
  }
}

export function toIngestError(err: unknown, fallback: ErrorCategory = 'internal_error'): IngestError {
  if (err instanceof IngestError) return err;
  const message = err instanceof Error ? err.message : String(err);
  return new IngestError(fallback, truncate(message), { cause: err });
}

export function truncate(s: string, max = 300): string {
  return s.length > max ? `${s.slice(0, max)}…` : s;
}
