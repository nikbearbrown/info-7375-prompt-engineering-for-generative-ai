// Typed client for the Reminx Go API (read-only endpoints).
// The chat stream is in sse.ts.
import type {
  CompareRequest,
  CompareResponse,
  Corridor,
  DataStatus,
  HistoryPage,
  RouteHistory,
} from "./types";

// Empty in the dev server: same origin, the dev proxy sends /v1/* to the API.
// Set at build time for production (not a secret).
export const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number, // 0 = no HTTP response (network error)
    readonly code: string,
    readonly requestId: string | null = null,
    readonly retryAfterSeconds: number | null = null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type FetchLike = typeof fetch;

export interface ClientOptions {
  base?: string;
  fetch?: FetchLike;
}

export function parseRetryAfter(value: string | null): number | null {
  if (value === null || !/^\d+$/.test(value.trim())) return null;
  return Number(value.trim());
}

// Turn a non-2xx response into an ApiError. Uses the API error format
// {"error":{"code","message","request_id"}} when the body has it.
export async function toApiError(res: Response): Promise<ApiError> {
  const retryAfter = parseRetryAfter(res.headers.get("Retry-After"));
  let code = `http_${res.status}`;
  let message = `The API answered with HTTP ${res.status}.`;
  let requestId = res.headers.get("X-Request-Id");
  try {
    const body: unknown = await res.json();
    const err = (body as { error?: { code?: unknown; message?: unknown; request_id?: unknown } }).error;
    if (err && typeof err.code === "string") code = err.code;
    if (err && typeof err.message === "string") message = err.message;
    if (err && typeof err.request_id === "string") requestId = err.request_id;
  } catch {
    // Not JSON (for example a proxy error page): keep the defaults.
  }
  return new ApiError(message, res.status, code, requestId, retryAfter);
}

export function createClient(opts: ClientOptions = {}) {
  const base = (opts.base ?? API_BASE).replace(/\/+$/, "");
  const doFetch: FetchLike = opts.fetch ?? ((...args) => fetch(...args));

  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    let res: Response;
    try {
      res = await doFetch(base + path, { ...init, headers: { Accept: "application/json", ...init.headers } });
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") throw e;
      throw new ApiError("The API cannot be reached. Check your connection.", 0, "network_error");
    }
    if (!res.ok) throw await toApiError(res);
    return (await res.json()) as T;
  }

  return {
    corridors(signal?: AbortSignal) {
      return request<{ data: Corridor[] }>("/v1/corridors", { signal }).then((r) => r.data);
    },
    dataStatus(signal?: AbortSignal) {
      return request<DataStatus>("/v1/data-status", { signal });
    },
    compare(body: CompareRequest, signal?: AbortSignal) {
      return request<CompareResponse>("/v1/compare", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal,
      });
    },
    routeHistory(params: { corridor: string; amount: string; from: string; to: string }, signal?: AbortSignal) {
      return request<RouteHistory>(`/v1/routes/history?${new URLSearchParams(params)}`, { signal });
    },
    history(
      params: { corridor: string; amount: string; provider?: string; variant?: string; from?: string; to?: string; limit?: number; cursor?: string },
      signal?: AbortSignal,
    ) {
      const q = new URLSearchParams();
      for (const [k, v] of Object.entries(params)) if (v !== undefined) q.set(k, String(v));
      return request<HistoryPage>(`/v1/quotes/history?${q.toString()}`, { signal });
    },
  };
}

export type ApiClient = ReturnType<typeof createClient>;
