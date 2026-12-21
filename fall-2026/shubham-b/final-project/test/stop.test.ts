/**
 * Stop conditions (docs/CONTRACT.md section 5).
 * A run ends only on a clean re-scan, an exhausted budget, or a refusal.
 * It never ends because the model said it was done.
 */
import { describe, expect, expectTypeOf, it } from 'vitest';
import { evaluateStop } from '../src/stop';
import type { BudgetState, StopInputs, StopReason, Violation } from '../src/types';
import { V1 } from './support/builders';

const limits = { maxSteps: 3, maxUsdMicros: 1_000_000, reserveUsdMicrosPerModelCall: 100_000 };
const budget = (over: Partial<BudgetState> = {}): BudgetState => ({ limits, stepsUsed: 0, usdMicrosUsed: 0, ...over });
const scan = (violations: readonly Violation[]) => ({ scanId: 'rescan_0007', violations });
const inputs = (over: Partial<StopInputs> = {}): StopInputs => ({
  budget: budget(),
  latestScan: scan([V1]),
  refusal: null,
  agentClaim: null,
  ...over,
});
const DONE = { kind: 'declared_done', message: 'All accessibility issues are fixed. Done.' } as const;

describe('the only ways to stop (checked by the type checker)', () => {
  it('has exactly three kinds, and none for "the model said it is done"', () => {
    expectTypeOf<StopReason['kind']>().toEqualTypeOf<'clean_rescan' | 'budget_exhausted' | 'refusal'>();
    expect(true).toBe(true);
  });
});

describe('keeps going when nothing says stop', () => {
  it('returns null with budget left and violations remaining', () => {
    expect(evaluateStop(inputs())).toBeNull();
  });

  it('returns null before the first scan, even with budget left', () => {
    expect(evaluateStop(inputs({ latestScan: null }))).toBeNull();
  });
});

describe('clean re-scan', () => {
  it('stops when the latest tool output has zero violations', () => {
    expect(evaluateStop(inputs({ latestScan: scan([]) }))).toEqual({ kind: 'clean_rescan', scanId: 'rescan_0007' });
  });

  it('is never inferred from the absence of a scan', () => {
    expect(evaluateStop(inputs({ latestScan: null }))).not.toMatchObject({ kind: 'clean_rescan' });
  });

  it('does not stop while even one violation remains', () => {
    expect(evaluateStop(inputs({ latestScan: scan([V1]) }))).toBeNull();
  });
});

describe('budget exhausted', () => {
  it('stops when the step cap is reached', () => {
    expect(evaluateStop(inputs({ budget: budget({ stepsUsed: 3 }) }))).toEqual({ kind: 'budget_exhausted', dimension: 'steps' });
  });

  it('stops when the dollar cap is reached', () => {
    expect(evaluateStop(inputs({ budget: budget({ usdMicrosUsed: 1_000_000 }) }))).toEqual({
      kind: 'budget_exhausted',
      dimension: 'dollars',
    });
  });

  it('names steps when both caps are spent', () => {
    expect(evaluateStop(inputs({ budget: budget({ stepsUsed: 3, usdMicrosUsed: 2_000_000 }) }))).toEqual({
      kind: 'budget_exhausted',
      dimension: 'steps',
    });
  });

  it('does not stop one step before the cap', () => {
    expect(evaluateStop(inputs({ budget: budget({ stepsUsed: 2 }) }))).toBeNull();
  });
});

describe('refusal', () => {
  const refusal = { cause: 'policy_denied', code: 'BRANCH_PROTECTED', detail: 'edit on main' } as const;

  it('stops and carries the cause, the code and the detail', () => {
    expect(evaluateStop(inputs({ refusal }))).toEqual({ kind: 'refusal', ...refusal });
  });

  it.each(['policy_denied', 'nothing_eligible', 'human_refused'] as const)('stops for the cause %s', (cause) => {
    expect(evaluateStop(inputs({ refusal: { cause } }))).toMatchObject({ kind: 'refusal', cause });
  });
});

describe('precedence: refusal, then clean, then budget', () => {
  it('a refusal beats a clean scan', () => {
    expect(evaluateStop(inputs({ latestScan: scan([]), refusal: { cause: 'human_refused' } }))).toMatchObject({ kind: 'refusal' });
  });

  it('a refusal beats an exhausted budget', () => {
    expect(evaluateStop(inputs({ budget: budget({ stepsUsed: 3 }), refusal: { cause: 'policy_denied' } }))).toMatchObject({
      kind: 'refusal',
    });
  });

  it('a clean scan beats an exhausted budget (the work is done, the evidence is in)', () => {
    expect(evaluateStop(inputs({ latestScan: scan([]), budget: budget({ stepsUsed: 3 }) }))).toMatchObject({
      kind: 'clean_rescan',
    });
  });
});

describe('"the model said it’s done" never stops the run', () => {
  it('is ignored while violations remain and budget is left', () => {
    expect(evaluateStop(inputs({ agentClaim: DONE }))).toBeNull();
  });

  it('is ignored before any scan exists', () => {
    expect(evaluateStop(inputs({ latestScan: null, agentClaim: DONE }))).toBeNull();
  });

  it.each([
    ['with violations remaining', inputs()],
    ['with a clean scan', inputs({ latestScan: scan([]) })],
    ['with an exhausted budget', inputs({ budget: budget({ stepsUsed: 3 }) })],
    ['with a refusal', inputs({ refusal: { cause: 'policy_denied', code: 'UNKNOWN_TOOL' } })],
    ['with everything at once', inputs({ latestScan: scan([]), budget: budget({ stepsUsed: 3 }), refusal: { cause: 'human_refused' } })],
  ])('changes nothing %s', (_name, base) => {
    expect(evaluateStop({ ...base, agentClaim: DONE })).toEqual(evaluateStop({ ...base, agentClaim: null }));
  });
});
