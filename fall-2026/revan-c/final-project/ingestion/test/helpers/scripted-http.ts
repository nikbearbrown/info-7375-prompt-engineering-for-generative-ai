// An HttpClient that answers from a script: per endpoint, a list of
// responses or errors, used in order. For failure-path tests.

import { IngestError } from '../../src/core/errors.ts';
import type { HttpClient, HttpRequest, HttpResponse } from '../../src/core/http.ts';

export type Step = { json: unknown } | { error: IngestError } | ((req: HttpRequest) => Promise<HttpResponse>);

export function createScriptedHttp(script: Record<string, Step[]>): HttpClient & { calls: HttpRequest[] } {
  const calls: HttpRequest[] = [];
  const used: Record<string, number> = {};
  return {
    calls,
    get requestCount() {
      return calls.length;
    },
    async request(req, signal) {
      if (signal.aborted) throw new IngestError('deadline_exceeded', 'deadline');
      calls.push(req);
      const steps = script[req.endpoint] ?? [];
      const i = used[req.endpoint] ?? 0;
      used[req.endpoint] = i + 1;
      const step = steps[Math.min(i, steps.length - 1)];
      if (!step) throw new IngestError('unsupported_route', `no script for ${req.endpoint}`);
      if (typeof step === 'function') return step(req);
      if ('error' in step) throw step.error;
      return { status: 200, json: step.json, bodySha256: 'f'.repeat(64), sanitizedUrl: `script://${req.endpoint}` };
    },
  };
}

export const noRetry = async <T>(fn: () => Promise<T>) => fn();
