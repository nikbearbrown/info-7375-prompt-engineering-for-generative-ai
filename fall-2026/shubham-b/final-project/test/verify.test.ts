/**
 * Fix verification (docs/CONTRACT.md section 1.4): judged in code from axe and screenshot output.
 * No model text is an input, so the model cannot talk a bad fix into passing.
 */
import { describe, expect, it } from 'vitest';
import { judgeFix } from '../src/verify';
import type { VerificationConfig, VerificationPair } from '../src/types';
import { DESKTOP, makeRescan, makeScan, makeViolation, MOBILE, V1, V2, V3 } from './support/builders';

const config: VerificationConfig = { maxLayoutDiffRatio: 0.005 };
const pair = (
  baseline: Parameters<typeof makeScan>[0],
  after: Parameters<typeof makeRescan>[0],
  layout: { diffRatio?: number; overflow?: boolean } = {},
  viewport = DESKTOP,
): VerificationPair => ({ baseline: makeScan(baseline, { viewport }), after: makeRescan(after, { ...layout, viewport }) });

describe('a fix that passes', () => {
  it('passes when the target is gone, nothing new appeared and the layout held', () => {
    expect(judgeFix(V1.key, [pair([V1, V2], [V2])], config)).toEqual({
      passed: true,
      failures: [],
      newViolationKeys: [],
      remainingViolationKeys: [V2.key],
    });
  });

  it('passes with nothing remaining at all', () => {
    expect(judgeFix(V1.key, [pair([V1], [])], config)).toMatchObject({ passed: true, remainingViolationKeys: [] });
  });

  it('does not count a violation that was already there at baseline as new', () => {
    expect(judgeFix(V1.key, [pair([V1, V2], [V2])], config).newViolationKeys).toEqual([]);
  });
});

describe('a fix that fails', () => {
  it('fails with TARGET_NOT_RESOLVED when the violation is still there', () => {
    expect(judgeFix(V1.key, [pair([V1], [V1])], config)).toMatchObject({
      passed: false,
      failures: ['TARGET_NOT_RESOLVED'],
    });
  });

  it('fails with NEW_VIOLATIONS when axe finds something that was not there before, and names it', () => {
    expect(judgeFix(V1.key, [pair([V1], [V3])], config)).toMatchObject({
      passed: false,
      failures: ['NEW_VIOLATIONS'],
      newViolationKeys: [V3.key],
    });
  });

  it('fails with LAYOUT_BROKEN when too many pixels changed outside the changed nodes', () => {
    expect(judgeFix(V1.key, [pair([V1], [], { diffRatio: 0.0051 })], config)).toMatchObject({
      passed: false,
      failures: ['LAYOUT_BROKEN'],
    });
  });

  it('passes a layout change that is exactly at the limit', () => {
    expect(judgeFix(V1.key, [pair([V1], [], { diffRatio: 0.005 })], config).passed).toBe(true);
  });

  it('fails with LAYOUT_BROKEN when the fix introduced horizontal overflow, however few pixels moved', () => {
    expect(judgeFix(V1.key, [pair([V1], [], { diffRatio: 0, overflow: true })], config)).toMatchObject({
      passed: false,
      failures: ['LAYOUT_BROKEN'],
    });
  });

  it.each([Number.NaN, Number.POSITIVE_INFINITY, -0.1])(
    'fails with LAYOUT_UNCHECKED when the layout measurement is unusable (%s), because no evidence cannot pass',
    (diffRatio) => {
      expect(judgeFix(V1.key, [pair([V1], [], { diffRatio })], config)).toMatchObject({
        passed: false,
        failures: ['LAYOUT_UNCHECKED'],
      });
    },
  );

  it('reports every failure, not only the first', () => {
    const verdict = judgeFix(V1.key, [pair([V1], [V1, V3], { diffRatio: 0.2 })], config);
    expect([...verdict.failures].sort()).toEqual(['LAYOUT_BROKEN', 'NEW_VIOLATIONS', 'TARGET_NOT_RESOLVED']);
  });
});

describe('several pages and viewports', () => {
  const v1Mobile = makeViolation({ ruleId: 'image-alt', target: ['img.logo'], viewport: 'mobile', key: V1.key });

  it('passes only if the target is resolved in every pair', () => {
    const verdict = judgeFix(V1.key, [pair([V1], []), pair([v1Mobile], [v1Mobile], {}, MOBILE)], config);
    expect(verdict).toMatchObject({ passed: false, failures: ['TARGET_NOT_RESOLVED'] });
  });

  it('fails if the layout broke on any one viewport', () => {
    const verdict = judgeFix(V1.key, [pair([V1], []), pair([v1Mobile], [], { diffRatio: 0.3 }, MOBILE)], config);
    expect(verdict).toMatchObject({ passed: false, failures: ['LAYOUT_BROKEN'] });
  });

  it('judges "new" against the baseline of the same page and viewport only', () => {
    const mobileOnly = makeViolation({ ruleId: 'target-size', target: ['a.nav'], viewport: 'mobile' });
    const verdict = judgeFix(V1.key, [pair([V1], []), pair([v1Mobile, mobileOnly], [mobileOnly], {}, MOBILE)], config);
    expect(verdict).toMatchObject({ passed: true, newViolationKeys: [] });
  });
});

describe('"new" is judged per page and viewport', () => {
  it('flags a violation that was in the other viewport\u2019s baseline but not in this one', () => {
    const v1Mobile = makeViolation({ ruleId: 'image-alt', target: ['img.logo'], viewport: 'mobile', key: V1.key });
    const verdict = judgeFix(
      V1.key,
      [pair([V1, V2], [V2]), pair([v1Mobile], [V2], {}, MOBILE)], // V2 is new on mobile only
      config,
    );
    expect(verdict).toMatchObject({ passed: false, failures: ['NEW_VIOLATIONS'], newViolationKeys: [V2.key] });
  });
});

describe('bad calls', () => {
  it('throws RangeError when there is nothing to judge, instead of passing on no evidence', () => {
    expect(() => judgeFix(V1.key, [], config)).toThrow(RangeError);
  });

  it.each([1, 1.5, -0.1, Number.NaN])('throws RangeError for a layout tolerance of %s, so the layout check can never be switched off', (maxLayoutDiffRatio) => {
    const pair = { baseline: makeScan([V1]), after: makeRescan([]) };
    expect(() => judgeFix(V1.key, [pair], { maxLayoutDiffRatio })).toThrow(RangeError);
  });
});
