/**
 * How the `a11yproof` entry point ends a run: the browser is always closed, and the summary line says why the
 * run stopped in words that cannot be mistaken for a person's decision. Kept apart from the entry point so it
 * can be tested without a real run.
 */

import { APIError } from '@anthropic-ai/sdk';
import type { RunResult, StopReason } from '../types';

/**
 * Runs `run`, then always calls `close`, also when `run` throws. The shared browser otherwise keeps the
 * process alive after the run has ended. A failure to close is reported but never hides the run's own result
 * or error.
 */
export async function runThenClose<T>(run: () => Promise<T>, close: () => Promise<void>, warn: (message: string) => void): Promise<T> {
  try {
    return await run();
  } finally {
    try {
      await close();
    } catch (e) {
      warn(`could not close the browser: ${String((e as Error)?.message ?? e).slice(0, 200)}`);
    }
  }
}

/** Why the run stopped, in words. Only `human_refused` speaks of a person (ADR-0021). */
export function describeStop(stop: StopReason): string {
  switch (stop.kind) {
    case 'clean_rescan':
      return 'the re-scan is clean';
    case 'budget_exhausted':
      return `the ${stop.dimension === 'steps' ? 'step' : 'dollar'} budget is used up`;
    case 'refusal':
      switch (stop.cause) {
        case 'human_refused':
          return 'a person refused the proposed change';
        case 'policy_denied':
          return `the permission policy refused an action${stop.code ? ` (${stop.code})` : ''}`;
        case 'nothing_eligible':
          // A refusal at this run's gate always ends as human_refused (loop.ts), so none happened in this run.
          return 'no violation is left to try (each remaining one was refused before, abandoned, or is already in an opened pull request); no person refused anything in this run';
      }
  }
}

/**
 * The CLI's last line when the run threw. It never prints the error object, a stack, the request or the response
 * headers. For a model API error it prints only the status, the error class and type, and the request id; other
 * errors print their name and message, clipped and with control characters removed (the message can quote page
 * text). Any of `secrets` that still appears is replaced by "[redacted]".
 */
export function failureLine(e: unknown, secrets: readonly (string | undefined)[]): string {
  let what: string;
  if (e instanceof APIError && e.status === 401) {
    what = 'the model API refused the credentials (HTTP 401, authentication_error). Check ANTHROPIC_API_KEY; its value is not printed.';
  } else if (e instanceof APIError) {
    const status = e.status === undefined ? 'no HTTP response' : `HTTP ${e.status}`;
    what = `the model API call failed (${status}, ${e.name}${e.type ? `, ${e.type}` : ''})${e.requestID ? `, request id ${e.requestID}` : ''}.`;
  } else {
    const name = e instanceof Error ? e.name || 'Error' : 'NonError';
    what = `${name}: ${e instanceof Error ? e.message : String(e)}`;
  }
  const clean = what.replace(/[\u0000-\u001f\u007f-\u009f]+/g, ' ').slice(0, 500);
  const safe = secrets.reduce<string>((acc, x) => (x ? acc.split(x).join('[redacted]') : acc), clean);
  return `run failed: ${safe}\nThe browser was closed. If the run had started, its last ledger entry is run_aborted.`;
}

/**
 * Waits for the run, prints how it ended, and returns the process exit status: 0 when the run returned a result
 * (whatever its stop reason), 1 when it threw. Cleanup is `runThenClose`'s job and has happened before this returns.
 */
export async function reportRun(outcome: Promise<RunResult>, io: { log: (m: string) => void; error: (m: string) => void }, secrets: readonly (string | undefined)[]): Promise<0 | 1> {
  let result: RunResult;
  try {
    result = await outcome;
  } catch (e) {
    io.error(`\n${failureLine(e, secrets)}`);
    return 1;
  }
  io.log(`\n${summaryLine(result)}`);
  if (result.pullRequest) io.log(`pull request: ${result.pullRequest.url}`);
  return 0;
}

/** The CLI's last line. The raw stop kind and cause stay in brackets so the line can be matched to the ledger. */
export function summaryLine(r: RunResult): string {
  const raw = r.stop.kind === 'refusal' ? `refusal / ${r.stop.cause}` : r.stop.kind;
  return `run ${r.runId}: stopped because ${describeStop(r.stop)} [${raw}], gate ${r.gate}, ${r.verifiedFixes} verified fix(es)`;
}
