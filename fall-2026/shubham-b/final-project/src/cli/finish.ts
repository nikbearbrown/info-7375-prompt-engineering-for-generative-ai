/**
 * How the `a11yproof` entry point ends a run: the browser is always closed, and the summary line says why the
 * run stopped in words that cannot be mistaken for a person's decision. Kept apart from the entry point so it
 * can be tested without a real run.
 */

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

/** The CLI's last line. The raw stop kind and cause stay in brackets so the line can be matched to the ledger. */
export function summaryLine(r: RunResult): string {
  const raw = r.stop.kind === 'refusal' ? `refusal / ${r.stop.cause}` : r.stop.kind;
  return `run ${r.runId}: stopped because ${describeStop(r.stop)} [${raw}], gate ${r.gate}, ${r.verifiedFixes} verified fix(es)`;
}
