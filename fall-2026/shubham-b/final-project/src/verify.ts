/**
 * Fix verification. Judged in code from tool output. No model text is an input.
 */

import type { FixFailure, FixVerdict, VerificationConfig, VerificationPair, ViolationKey } from './types';

/**
 * passed = target resolved AND no new violations AND layout within limit, for every (page, viewport) pair.
 *  - TARGET_NOT_RESOLVED: `targetKey` is still in any pair's `after.violations`.
 *  - NEW_VIOLATIONS: a key in `after` that is not in that pair's `baseline` (fixes must not add violations).
 *  - LAYOUT_BROKEN: diffRatioOutsideChanged > maxLayoutDiffRatio, or horizontalOverflowIntroduced.
 *  - LAYOUT_UNCHECKED: a pair has no usable layout measurement (NaN, missing). Cannot pass.
 * All failures are reported, not just the first. `pairs` must not be empty.
 */
export function judgeFix(
  targetKey: ViolationKey,
  pairs: readonly VerificationPair[],
  config: VerificationConfig,
): FixVerdict {
  if (pairs.length === 0) throw new RangeError('judgeFix needs at least one page and viewport pair');
  const max = config.maxLayoutDiffRatio;
  if (typeof max !== 'number' || !(max >= 0 && max < 1)) {
    throw new RangeError('maxLayoutDiffRatio must be a number from 0 up to, but not including, 1');
  }

  const failures = new Set<FixFailure>();
  const newKeys = new Set<ViolationKey>();
  const remaining = new Set<ViolationKey>();

  for (const { baseline, after } of pairs) {
    const baselineKeys = new Set(baseline.violations.map((v) => v.key));
    for (const v of after.violations) {
      remaining.add(v.key);
      if (v.key === targetKey) failures.add('TARGET_NOT_RESOLVED');
      if (!baselineKeys.has(v.key)) {
        newKeys.add(v.key);
        failures.add('NEW_VIOLATIONS');
      }
    }

    const layout = after.layout as Partial<typeof after.layout> | undefined;
    const ratio = layout?.diffRatioOutsideChanged;
    const overflow = layout?.horizontalOverflowIntroduced;
    if (typeof ratio !== 'number' || !Number.isFinite(ratio) || ratio < 0 || typeof overflow !== 'boolean') {
      failures.add('LAYOUT_UNCHECKED');
    } else if (ratio > max || overflow) {
      failures.add('LAYOUT_BROKEN');
    }
  }

  const ordered: FixFailure[] = (
    ['TARGET_NOT_RESOLVED', 'NEW_VIOLATIONS', 'LAYOUT_BROKEN', 'LAYOUT_UNCHECKED'] as const
  ).filter((f) => failures.has(f));

  return {
    passed: ordered.length === 0,
    failures: ordered,
    newViolationKeys: [...newKeys],
    remainingViolationKeys: [...remaining],
  };
}
