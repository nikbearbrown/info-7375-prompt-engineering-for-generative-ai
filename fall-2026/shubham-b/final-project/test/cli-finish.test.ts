/**
 * How the `a11yproof` entry point ends a run (src/cli/finish.ts).
 * Regressions for two findings of the post-fix PF-04 run of 2026-12-20:
 *  - the CLI never closed the shared browser, so the process did not exit after the run had ended;
 *  - the summary printed only the stop kind, `stopped (refusal)`, which read as a person's refusal when the
 *    run had stopped because nothing eligible was left (ADR-0021).
 * The real-browser check that the process exits is in test/adapters/cli-exit.test.ts.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { describeStop, runThenClose, summaryLine } from '../src/cli/finish';
import type { RunResult, StopReason } from '../src/types';

const result = (stop: StopReason, over: Partial<RunResult> = {}): RunResult => ({
  runId: 'run_0001',
  stop,
  gate: 'not_reached',
  pullRequest: null,
  verifiedFixes: 0,
  budget: { limits: { maxSteps: 3, maxUsdMicros: 1_000_000, reserveUsdMicrosPerModelCall: 100_000 }, stepsUsed: 3, usdMicrosUsed: 0 },
  ...over,
});

describe('the browser is always closed when a run ends', () => {
  it('after a run that returns: the result comes back, and close runs after the run has finished', async () => {
    const order: string[] = [];
    const warnings: string[] = [];
    const r = await runThenClose(
      async () => {
        order.push('run');
        return 42;
      },
      async () => {
        order.push('close');
      },
      (m) => warnings.push(m),
    );
    expect(r).toBe(42);
    expect(order).toEqual(['run', 'close']);
    expect(warnings).toEqual([]);
  });

  it('after a run that throws: close still runs, and the run’s own error is what the caller sees', async () => {
    let closed = 0;
    const boom = new Error('scanner failed');
    await expect(
      runThenClose(
        async () => {
          throw boom;
        },
        async () => {
          closed += 1;
        },
        () => {},
      ),
    ).rejects.toBe(boom);
    expect(closed).toBe(1);
  });

  it('a failure to close is reported and hides neither the result nor the run’s error', async () => {
    const warnings: string[] = [];
    const failingClose = async () => {
      throw new Error('browser already gone');
    };
    expect(await runThenClose(async () => 'done', failingClose, (m) => warnings.push(m))).toBe('done');
    const boom = new Error('gate unreachable');
    await expect(
      runThenClose(
        async () => {
          throw boom;
        },
        failingClose,
        (m) => warnings.push(m),
      ),
    ).rejects.toBe(boom);
    expect(warnings).toEqual(['could not close the browser: browser already gone', 'could not close the browser: browser already gone']);
  });

  it('the entry point runs executeRun only inside runThenClose, with closeBrowser (a check of the source text)', () => {
    const cli = readFileSync(new URL('../src/cli/a11yproof.ts', import.meta.url), 'utf8');
    expect(cli).toContain('runThenClose(() => executeRun(ports, config), closeBrowser,');
    expect(cli.match(/executeRun\(/g)).toHaveLength(1);
    expect(cli).toContain('summaryLine(result)');
    expect(cli).not.toContain('stopped (${result.stop.kind})');
  });
});

describe('the summary line says why the run stopped, and only a person’s refusal reads as one', () => {
  it('nothing eligible left: says so, says no person refused, and keeps the raw kind and cause', () => {
    const line = summaryLine(result({ kind: 'refusal', cause: 'nothing_eligible', detail: 'every remaining violation was refused, abandoned, or is already in an opened pull request' }));
    expect(line).toBe(
      'run run_0001: stopped because no violation is left to try (each remaining one was refused before, abandoned, or is already in an opened pull request); no person refused anything in this run [refusal / nothing_eligible], gate not_reached, 0 verified fix(es)',
    );
    expect(line).not.toMatch(/a person refused|stopped \(refusal\)/);
  });

  it('a person refused: says a person refused', () => {
    expect(summaryLine(result({ kind: 'refusal', cause: 'human_refused' }, { gate: 'refused', verifiedFixes: 1 }))).toBe(
      'run run_0001: stopped because a person refused the proposed change [refusal / human_refused], gate refused, 1 verified fix(es)',
    );
  });

  it('the other stops are named for what they are, and none of them mentions a person', () => {
    const cases: [StopReason, string][] = [
      [{ kind: 'refusal', cause: 'policy_denied', code: 'URL_NOT_ALLOW_LISTED' }, 'the permission policy refused an action (URL_NOT_ALLOW_LISTED)'],
      [{ kind: 'refusal', cause: 'policy_denied' }, 'the permission policy refused an action'],
      [{ kind: 'clean_rescan', scanId: 'scan_1' }, 'the re-scan is clean'],
      [{ kind: 'budget_exhausted', dimension: 'steps' }, 'the step budget is used up'],
      [{ kind: 'budget_exhausted', dimension: 'dollars' }, 'the dollar budget is used up'],
    ];
    for (const [stop, words] of cases) {
      expect(describeStop(stop)).toBe(words);
      expect(describeStop(stop)).not.toMatch(/person/);
    }
  });
});
