/**
 * The only place that talks to the adapter.
 *
 * Every call is a GET. There is no mutation helper here, and there is nothing
 * to add one to: the adapter answers 405 to every other verb (C-014), so a
 * POST written here would fail at runtime rather than quietly work.
 */

import { useQuery, type UseQueryOptions } from "@tanstack/react-query";
import type {
  ApprovalsPayload,
  ControlledFailure,
  EvaluationPayload,
  EvidencePayload,
  GateLogPayload,
  GatePayload,
  Health,
  Overview,
  ResolvedEvidence,
  RunDetail,
  RunSummary,
  Scenario,
  StepsPayload,
} from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string,
    readonly path: string,
  ) {
    super(detail);
    this.name = "ApiError";
  }
}

async function get<T>(path: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { headers: { Accept: "application/json" } });
  } catch (cause) {
    // Almost always the adapter not running. Say that, rather than
    // "Failed to fetch", which sends people to the browser console.
    throw new ApiError(
      0,
      "Cannot reach the adapter. Start it with: python3 -m api.server",
      path,
    );
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      response.status,
      (body && (body.detail || body.error)) || response.statusText,
      path,
    );
  }
  return body as T;
}

type Options<T> = Omit<UseQueryOptions<T, ApiError>, "queryKey" | "queryFn">;

export function useHealth(options?: Options<Health>) {
  return useQuery<Health, ApiError>({
    queryKey: ["health"],
    queryFn: () => get<Health>("/api/health"),
    ...options,
  });
}

export function useOverview() {
  return useQuery<Overview, ApiError>({
    queryKey: ["overview"],
    queryFn: () => get<Overview>("/api/overview"),
  });
}

export function useRuns() {
  return useQuery<{ runs: RunSummary[] }, ApiError>({
    queryKey: ["runs"],
    queryFn: () => get<{ runs: RunSummary[] }>("/api/runs"),
  });
}

export function useRun(runId: string | undefined) {
  return useQuery<RunDetail, ApiError>({
    queryKey: ["run", runId],
    queryFn: () => get<RunDetail>(`/api/runs/${runId}`),
    enabled: Boolean(runId),
  });
}

export function useSteps(runId: string | undefined) {
  return useQuery<StepsPayload, ApiError>({
    queryKey: ["steps", runId],
    queryFn: () => get<StepsPayload>(`/api/runs/${runId}/steps`),
    enabled: Boolean(runId),
  });
}

export function useEvidence(runId: string | undefined) {
  return useQuery<EvidencePayload, ApiError>({
    queryKey: ["evidence", runId],
    queryFn: () => get<EvidencePayload>(`/api/runs/${runId}/evidence`),
    enabled: Boolean(runId),
  });
}

export function useResolvedEvidence(runId: string | undefined, evidenceId: string | null) {
  return useQuery<ResolvedEvidence, ApiError>({
    queryKey: ["evidence", runId, evidenceId],
    queryFn: () => get<ResolvedEvidence>(`/api/runs/${runId}/evidence/${evidenceId}`),
    enabled: Boolean(runId && evidenceId),
  });
}

/**
 * Polled, because the thing it reports changes from outside the browser.
 * `change-demo`, `approve` and `release` all happen at a terminal, and the
 * fingerprint strip is supposed to react to them within a couple of seconds.
 */
export function useGate(runId: string | undefined, pollMs = 2000) {
  return useQuery<GatePayload, ApiError>({
    queryKey: ["gate", runId],
    queryFn: () => get<GatePayload>(`/api/runs/${runId}/gate`),
    enabled: Boolean(runId),
    refetchInterval: pollMs,
    refetchIntervalInBackground: false,
  });
}

export function useControlledFailure(runId: string | undefined, pollMs = 2000) {
  return useQuery<ControlledFailure, ApiError>({
    queryKey: ["controlled-failure", runId],
    queryFn: () => get<ControlledFailure>(`/api/runs/${runId}/controlled-failure`),
    enabled: Boolean(runId),
    refetchInterval: pollMs,
  });
}

export function useApprovals(pollMs = 4000) {
  return useQuery<ApprovalsPayload, ApiError>({
    queryKey: ["approvals"],
    queryFn: () => get<ApprovalsPayload>("/api/approvals"),
    refetchInterval: pollMs,
  });
}

export function useGateLog() {
  return useQuery<GateLogPayload, ApiError>({
    queryKey: ["gate-log"],
    queryFn: () => get<GateLogPayload>("/api/gate-log"),
    refetchInterval: 4000,
  });
}

export function useEvaluation() {
  return useQuery<EvaluationPayload, ApiError>({
    queryKey: ["evaluation"],
    queryFn: () => get<EvaluationPayload>("/api/evaluation"),
  });
}

export function useScenarios() {
  return useQuery<{ scenarios: Scenario[] }, ApiError>({
    queryKey: ["scenarios"],
    queryFn: () => get<{ scenarios: Scenario[] }>("/api/scenarios"),
  });
}
