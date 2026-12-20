// One HTTP JSON request with a timeout, the run deadline, and error
// classification. No retry here: retry.ts decides what to try again.

import { createHash } from 'node:crypto';

import { IngestError, truncate } from './errors.ts';

export interface HttpRequest {
  method: 'GET' | 'POST';
  url: string;
  body?: unknown;
  /** Short name for logs and source_ref, e.g. 'wise_v3'. */
  endpoint: string;
}

export interface HttpResponse {
  status: number;
  json: unknown;
  /** sha256 of the raw body, kept as evidence instead of the payload. */
  bodySha256: string;
  /** URL without query string. */
  sanitizedUrl: string;
}

export interface HttpClient {
  request(req: HttpRequest, signal: AbortSignal): Promise<HttpResponse>;
  readonly requestCount: number;
}

export type FetchLike = (url: string, init: RequestInit) => Promise<Response>;

const USER_AGENT = 'reminx-ingestion/0.1 (+personal research; contact via repository owner)';

export function createHttpClient(options: { timeoutMs: number; fetch?: FetchLike }): HttpClient {
  const doFetch: FetchLike = options.fetch ?? ((url, init) => fetch(url, init));
  let count = 0;

  return {
    get requestCount() {
      return count;
    },
    async request(req, runSignal) {
      if (runSignal.aborted) throw new IngestError('deadline_exceeded', 'Run deadline reached before the request');
      const timeout = AbortSignal.timeout(options.timeoutMs);
      const signal = AbortSignal.any([runSignal, timeout]);
      count += 1;

      let res: Response;
      try {
        res = await doFetch(req.url, {
          method: req.method,
          headers: {
            Accept: 'application/json',
            'User-Agent': USER_AGENT,
            ...(req.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
          },
          body: req.body !== undefined ? JSON.stringify(req.body) : undefined,
          signal,
        });
      } catch (err) {
        if (runSignal.aborted) throw new IngestError('deadline_exceeded', `${req.endpoint}: run deadline reached`, { cause: err });
        if (timeout.aborted) throw new IngestError('timeout', `${req.endpoint}: no response in ${options.timeoutMs} ms`, { cause: err });
        throw new IngestError('http_transient', `${req.endpoint}: network error`, { cause: err });
      }

      const text = await res.text().catch(() => '');
      const bodySha256 = createHash('sha256').update(text).digest('hex');
      const sanitizedUrl = req.url.split('?')[0] ?? req.url;
      classifyStatus(req.endpoint, res, text);

      const contentType = res.headers.get('content-type') ?? '';
      if (contentType.includes('text/html') || /^\s*</.test(text)) {
        // A challenge page or a login wall. Never try to get past it.
        throw new IngestError('blocked', `${req.endpoint}: HTML response instead of JSON (status ${res.status})`);
      }

      let json: unknown;
      try {
        json = JSON.parse(text);
      } catch {
        throw new IngestError('invalid_payload', `${req.endpoint}: response is not valid JSON`);
      }
      return { status: res.status, json, bodySha256, sanitizedUrl };
    },
  };
}

function classifyStatus(endpoint: string, res: Response, text: string): void {
  const s = res.status;
  if (s >= 200 && s < 300) return;
  const snippet = truncate(text.replace(/\s+/g, ' '), 120);
  if (s === 429) {
    throw new IngestError('throttled', `${endpoint}: HTTP 429`, { retryAfterMs: parseRetryAfter(res.headers.get('retry-after')) });
  }
  if (s === 401 || s === 403) throw new IngestError('blocked', `${endpoint}: HTTP ${s}`);
  if (s >= 500 || s === 408) throw new IngestError('http_transient', `${endpoint}: HTTP ${s}`);
  throw new IngestError('http_permanent', `${endpoint}: HTTP ${s} ${snippet}`);
}

/** Retry-After is seconds or an HTTP date. Returns ms, or undefined. */
export function parseRetryAfter(value: string | null, now: number = Date.now()): number | undefined {
  if (!value) return undefined;
  const seconds = Number(value);
  if (Number.isFinite(seconds) && seconds >= 0) return seconds * 1000;
  const date = Date.parse(value);
  if (Number.isFinite(date)) return Math.max(0, date - now);
  return undefined;
}
