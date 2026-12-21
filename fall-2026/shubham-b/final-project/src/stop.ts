/**
 * Stop conditions. The only reasons a run ends:
 *   refusal, clean_rescan, budget_exhausted.
 * "The model said it's done" is not one of them: `agentClaim` is accepted as input
 * only so that tests can prove it is ignored.
 */

import { exhaustedDimension } from './budget';
import type { StopInputs, StopReason } from './types';

/**
 * Precedence: refusal, then clean_rescan, then budget_exhausted. Returns null to keep going.
 *  - clean_rescan needs `latestScan` (tool output) with zero violations. Null scan is never clean.
 *  - budget_exhausted names the dimension via `exhaustedDimension`.
 *  - `agentClaim` is never read.
 */
export function evaluateStop(inputs: StopInputs): StopReason | null {
  const { refusal, latestScan, budget } = inputs;
  if (refusal) {
    return {
      kind: 'refusal',
      cause: refusal.cause,
      ...(refusal.code !== undefined ? { code: refusal.code } : {}),
      ...(refusal.detail !== undefined ? { detail: refusal.detail } : {}),
    };
  }
  if (latestScan !== null && latestScan.violations.length === 0) {
    return { kind: 'clean_rescan', scanId: latestScan.scanId };
  }
  const dimension = exhaustedDimension(budget);
  if (dimension !== null) return { kind: 'budget_exhausted', dimension };
  return null;
}
