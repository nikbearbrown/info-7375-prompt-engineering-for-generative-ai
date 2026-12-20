/**
 * Budget: a cap in steps and a cap in dollars. Both are required. There is no default.
 * Money is integer micro-USD. Functions are pure and never mutate their input.
 */

import type { BudgetCharge, BudgetLimits, BudgetState } from './types';

const isCount = (n: unknown): n is number => typeof n === 'number' && Number.isInteger(n) && n >= 0;
const isPositiveCount = (n: unknown): n is number => isCount(n) && n > 0;

/** Throws RangeError for a non-positive, non-integer or NaN cap, or a reserve larger than the cap. */
export function createBudget(limits: BudgetLimits): BudgetState {
  const { maxSteps, maxUsdMicros, reserveUsdMicrosPerModelCall } = limits;
  if (!isPositiveCount(maxSteps)) throw new RangeError('maxSteps must be a positive integer');
  if (!isPositiveCount(maxUsdMicros)) throw new RangeError('maxUsdMicros must be a positive integer');
  if (!isPositiveCount(reserveUsdMicrosPerModelCall)) {
    throw new RangeError('reserveUsdMicrosPerModelCall must be a positive integer');
  }
  if (reserveUsdMicrosPerModelCall > maxUsdMicros) {
    throw new RangeError('the per-call reserve cannot exceed the whole budget');
  }
  return { limits: { maxSteps, maxUsdMicros, reserveUsdMicrosPerModelCall }, stepsUsed: 0, usdMicrosUsed: 0 };
}

/** Returns a new state. Throws RangeError for a negative, fractional, NaN or infinite charge. */
export function chargeBudget(state: BudgetState, charge: BudgetCharge): BudgetState {
  const steps = charge.steps ?? 0;
  const usdMicros = charge.usdMicros ?? 0;
  if (!isCount(steps)) throw new RangeError('a steps charge must be a non-negative integer');
  if (!isCount(usdMicros)) throw new RangeError('a dollar charge must be a non-negative integer count of micro-USD');
  return { limits: state.limits, stepsUsed: state.stepsUsed + steps, usdMicrosUsed: state.usdMicrosUsed + usdMicros };
}

/** A new step may start only while stepsUsed < maxSteps. */
export function canStartStep(state: BudgetState): boolean {
  return state.stepsUsed < state.limits.maxSteps;
}

/** True only if usdMicrosUsed + amount <= maxUsdMicros. Used before each model call, with the reserve. */
export function canAfford(state: BudgetState, usdMicros: number): boolean {
  return state.usdMicrosUsed + usdMicros <= state.limits.maxUsdMicros;
}

/** Which cap is spent, or null. Steps are checked first. Spent means used >= cap. */
export function exhaustedDimension(state: BudgetState): 'steps' | 'dollars' | null {
  if (state.stepsUsed >= state.limits.maxSteps) return 'steps';
  if (state.usdMicrosUsed >= state.limits.maxUsdMicros) return 'dollars';
  return null;
}
