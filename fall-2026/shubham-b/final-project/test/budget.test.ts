/**
 * Budget caps (docs/CONTRACT.md section 5): a hard cap in steps and in dollars, both required.
 */
import { describe, expect, it } from 'vitest';
import { canAfford, canStartStep, chargeBudget, createBudget, exhaustedDimension } from '../src/budget';
import { BudgetLimitsSchema } from '../src/schemas';
import type { BudgetLimits, BudgetState } from '../src/types';

const limits: BudgetLimits = { maxSteps: 3, maxUsdMicros: 1_000_000, reserveUsdMicrosPerModelCall: 100_000 };
const state = (over: Partial<BudgetState> = {}): BudgetState => ({ limits, stepsUsed: 0, usdMicrosUsed: 0, ...over });

describe('limits schema (real today): no cap, no run', () => {
  it('accepts sane limits', () => {
    expect(BudgetLimitsSchema.safeParse(limits).success).toBe(true);
  });

  it.each([
    ['zero steps', { ...limits, maxSteps: 0 }],
    ['fractional steps', { ...limits, maxSteps: 2.5 }],
    ['zero dollars', { ...limits, maxUsdMicros: 0 }],
    ['negative dollars', { ...limits, maxUsdMicros: -1 }],
    ['fractional micro-dollars', { ...limits, maxUsdMicros: 1.5 }],
    ['a reserve above the whole budget', { ...limits, reserveUsdMicrosPerModelCall: 2_000_000 }],
    ['a missing dollar cap', { maxSteps: 3, reserveUsdMicrosPerModelCall: 1 }],
    ['a missing step cap', { maxUsdMicros: 1, reserveUsdMicrosPerModelCall: 1 }],
    ['an empty object (there are no defaults)', {}],
  ])('rejects %s', (_name, bad) => {
    expect(BudgetLimitsSchema.safeParse(bad).success).toBe(false);
  });
});

describe('createBudget', () => {
  it('starts at zero used', () => {
    expect(createBudget(limits)).toEqual({ limits, stepsUsed: 0, usdMicrosUsed: 0 });
  });

  it.each([
    { ...limits, maxSteps: 0 },
    { ...limits, maxSteps: 1.5 },
    { ...limits, maxUsdMicros: Number.NaN },
    { ...limits, maxUsdMicros: Number.POSITIVE_INFINITY },
    { ...limits, reserveUsdMicrosPerModelCall: 5_000_000 },
  ])('throws RangeError for an invalid cap: %j', (bad) => {
    expect(() => createBudget(bad)).toThrow(RangeError);
  });
});

describe('chargeBudget', () => {
  it('adds steps and dollars and returns a new state', () => {
    const before = state();
    const after = chargeBudget(before, { steps: 1, usdMicros: 250_000 });
    expect(after).toEqual({ limits, stepsUsed: 1, usdMicrosUsed: 250_000 });
    expect(before).toEqual({ limits, stepsUsed: 0, usdMicrosUsed: 0 });
  });

  it('treats a missing field as zero', () => {
    expect(chargeBudget(state(), { steps: 1 })).toMatchObject({ stepsUsed: 1, usdMicrosUsed: 0 });
    expect(chargeBudget(state(), { usdMicros: 5 })).toMatchObject({ stepsUsed: 0, usdMicrosUsed: 5 });
  });

  it('adds up exactly: ten charges of 100,000 micro-USD is exactly 1 USD, with no float drift', () => {
    let s = state();
    for (let i = 0; i < 10; i++) s = chargeBudget(s, { usdMicros: 100_000 });
    expect(s.usdMicrosUsed).toBe(1_000_000);
  });

  it('records a charge that goes over the cap, so an overshoot is visible rather than hidden', () => {
    expect(chargeBudget(state(), { usdMicros: 1_500_000 }).usdMicrosUsed).toBe(1_500_000);
  });

  it.each([-1, 0.5, Number.NaN, Number.POSITIVE_INFINITY])('throws RangeError for the steps charge %s', (steps) => {
    expect(() => chargeBudget(state(), { steps })).toThrow(RangeError);
  });

  it.each([-1, 0.5, Number.NaN, Number.POSITIVE_INFINITY])('throws RangeError for the dollar charge %s', (usdMicros) => {
    expect(() => chargeBudget(state(), { usdMicros })).toThrow(RangeError);
  });
});

describe('step cap', () => {
  it.each([
    [0, true],
    [2, true],
    [3, false],
    [4, false],
  ])('with %i steps used of 3, canStartStep is %s', (stepsUsed, expected) => {
    expect(canStartStep(state({ stepsUsed }))).toBe(expected);
  });
});

describe('dollar cap (pre-flight, before a model call is made)', () => {
  it.each([
    [0, 1_000_000, true],
    [900_000, 100_000, true], // lands exactly on the cap
    [900_000, 100_001, false], // one micro-dollar over
    [1_000_000, 1, false],
    [1_000_000, 0, true],
  ])('with %i used, can afford %i: %s', (used, ask, expected) => {
    expect(canAfford(state({ usdMicrosUsed: used }), ask)).toBe(expected);
  });
});

describe('exhaustedDimension', () => {
  it('is null while both caps have room', () => {
    expect(exhaustedDimension(state({ stepsUsed: 2, usdMicrosUsed: 999_999 }))).toBeNull();
  });

  it('reports steps when the step cap is reached', () => {
    expect(exhaustedDimension(state({ stepsUsed: 3 }))).toBe('steps');
  });

  it('reports dollars when the dollar cap is reached or passed', () => {
    expect(exhaustedDimension(state({ usdMicrosUsed: 1_000_000 }))).toBe('dollars');
    expect(exhaustedDimension(state({ usdMicrosUsed: 1_200_000 }))).toBe('dollars');
  });

  it('reports steps first when both are spent', () => {
    expect(exhaustedDimension(state({ stepsUsed: 3, usdMicrosUsed: 1_000_000 }))).toBe('steps');
  });
});
