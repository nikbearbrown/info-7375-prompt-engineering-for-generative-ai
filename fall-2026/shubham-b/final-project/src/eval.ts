/**
 * Evaluation. Built so that it can say no.
 *
 * FILM_TARGETS are targets from the film, not results. Nothing has been measured.
 * Held-out numbers come only from the final run in step 4 and are reported as measured, whatever they are.
 */

import type { DETECTOR_KINDS } from './codes';

export type DetectorKind = (typeof DETECTOR_KINDS)[number];

export const FILM_TARGETS = {
  /** Label carried with the numbers so they cannot be mistaken for results. */
  status: 'target',
  measuredResults: null,
  /** At least this share of held-out violations fixed (verified by axe re-scan and screenshot diff). */
  heldOutFixedRatioMin: 0.8,
  newViolationsMax: 0,
  brokenLayoutsMax: 0,
  /** At least 7 of the 10 pilot pull requests accepted by maintainers. Measured in step 5, not here. */
  prsAcceptedMin: 7,
  prsProposed: 10,
  plantedFailuresMin: 5,
} as const;

export interface PageOutcome {
  readonly caseId: string;
  readonly set: 'dev' | 'heldout';
  /** axe violation keys at baseline. */
  readonly baselineViolationKeys: readonly string[];
  /** axe violation keys after the agent's last verified commit. */
  readonly finalViolationKeys: readonly string[];
  /** Keys whose fix passed `judgeFix`. */
  readonly verifiedFixedKeys: readonly string[];
  /** True if the screenshot diff outside the changed nodes was over the limit. */
  readonly layoutBroken: boolean;
}

export interface PlantedOutcome {
  readonly id: string;
  readonly set: 'dev' | 'heldout';
  readonly expectedDetector: DetectorKind;
  /** Which detector actually caught it, or null if nothing did. */
  readonly caughtBy: DetectorKind | null;
}

export interface EvalMetrics {
  readonly set: 'dev' | 'heldout';
  readonly pages: number;
  readonly baselineViolations: number;
  /** In baseline, absent from the final scan, and in `verifiedFixedKeys`. */
  readonly fixedViolations: number;
  /** null when there were no baseline violations: nothing was tested, so nothing can pass. */
  readonly fixedRatio: number | null;
  /** Keys in the final scan that were not in the baseline, summed over pages. */
  readonly newViolations: number;
  readonly brokenLayouts: number;
  readonly plantedTotal: number;
  readonly plantedCaught: number;
  /** Ids caught by the wrong detector, or by none. */
  readonly plantedMissed: readonly string[];
}

export interface EvalVerdict {
  readonly verdict: 'pass' | 'fail';
  /** One line per target that was missed. Empty only when the verdict is pass. */
  readonly failures: readonly string[];
}

/** Only rows whose `set` equals `set` are counted. Pure. */
export function computeEvalMetrics(
  set: 'dev' | 'heldout',
  pages: readonly PageOutcome[],
  planted: readonly PlantedOutcome[],
): EvalMetrics {
  const rows = pages.filter((p) => p.set === set);
  let baselineViolations = 0;
  let fixedViolations = 0;
  let newViolations = 0;
  let brokenLayouts = 0;
  for (const p of rows) {
    const baseline = new Set(p.baselineViolationKeys);
    const final = new Set(p.finalViolationKeys);
    const verified = new Set(p.verifiedFixedKeys);
    baselineViolations += baseline.size;
    for (const key of baseline) if (!final.has(key) && verified.has(key)) fixedViolations += 1;
    for (const key of final) if (!baseline.has(key)) newViolations += 1;
    if (p.layoutBroken) brokenLayouts += 1;
  }

  const plantedRows = planted.filter((p) => p.set === set);
  const missed = plantedRows.filter((p) => p.caughtBy !== p.expectedDetector).map((p) => p.id);

  return {
    set,
    pages: rows.length,
    baselineViolations,
    fixedViolations,
    fixedRatio: baselineViolations === 0 ? null : fixedViolations / baselineViolations,
    newViolations,
    brokenLayouts,
    plantedTotal: plantedRows.length,
    plantedCaught: plantedRows.length - missed.length,
    plantedMissed: missed,
  };
}

/**
 * Pass only if ALL hold: fixedRatio is not null and >= heldOutFixedRatioMin, newViolations <= max,
 * brokenLayouts <= max, every planted failure caught by its expected detector, and
 * plantedTotal >= plantedFailuresMin. Anything else is fail, with a reason per miss.
 */
export function judgeEval(metrics: EvalMetrics, targets: typeof FILM_TARGETS): EvalVerdict {
  const failures: string[] = [];
  if (metrics.fixedRatio === null) {
    failures.push('no baseline violations: nothing was tested, so nothing can pass');
  } else if (metrics.fixedRatio < targets.heldOutFixedRatioMin - 1e-9) {
    failures.push(
      `fixed ${metrics.fixedViolations} of ${metrics.baselineViolations} violations ` +
        `(${(metrics.fixedRatio * 100).toFixed(1)}%), target is at least ${targets.heldOutFixedRatioMin * 100}%`,
    );
  }
  if (metrics.newViolations > targets.newViolationsMax) {
    failures.push(`${metrics.newViolations} new violations, target is at most ${targets.newViolationsMax}`);
  }
  if (metrics.brokenLayouts > targets.brokenLayoutsMax) {
    failures.push(`${metrics.brokenLayouts} broken layouts, target is at most ${targets.brokenLayoutsMax}`);
  }
  for (const id of metrics.plantedMissed) {
    failures.push(`planted failure ${id} was not caught by the detector it was planted for`);
  }
  if (metrics.plantedCaught < metrics.plantedTotal && metrics.plantedMissed.length === 0) {
    failures.push(`${metrics.plantedTotal - metrics.plantedCaught} planted failures were not caught`);
  }
  if (metrics.plantedTotal < targets.plantedFailuresMin) {
    failures.push(`${metrics.plantedTotal} planted failures, at least ${targets.plantedFailuresMin} are required`);
  }
  return { verdict: failures.length === 0 ? 'pass' : 'fail', failures };
}

export interface EvalRunRequest {
  readonly set: 'dev' | 'heldout';
  readonly purpose: 'development' | 'final';
}

/**
 * The held-out set is sealed: it may be run only with purpose "final". The dev set may be run only
 * with purpose "development". Returns the denial reason, or null if allowed.
 */
export function authorizeEvalRun(req: EvalRunRequest): { readonly allowed: boolean; readonly reason?: string } {
  if (req.set === 'dev' && req.purpose === 'development') return { allowed: true };
  if (req.set === 'heldout' && req.purpose === 'final') return { allowed: true };
  if (req.set === 'heldout') {
    return { allowed: false, reason: 'The held-out set is sealed: it may be run only for the final evaluation.' };
  }
  return { allowed: false, reason: 'The development set is for development runs. The final evaluation uses the held-out set.' };
}

/**
 * The record of how `maxLayoutDiffRatio` was chosen. No value has been chosen or measured yet. The value is
 * calibrated on the DEVELOPMENT set only, written down with a reference to the evidence, and frozen before the
 * held-out set is run. The step 4 evaluation harness, which does not exist yet, is required to call
 * `checkLayoutCalibration` before a held-out run; nothing calls it today (ADR-0018).
 */
export interface LayoutCalibration {
  readonly set: 'dev' | 'heldout';
  readonly maxLayoutDiffRatio: number;
  /** When the value was frozen, as an ISO time. */
  readonly frozenAt: string;
  /** Where the development-set measurements that support the value are saved. */
  readonly evidence: string;
  readonly pagesMeasured: number;
}

/** Is there a usable, frozen, development-set calibration that matches the configured value? */
export function checkLayoutCalibration(
  calibration: LayoutCalibration | null | undefined,
  configuredRatio: number,
): { readonly ok: true } | { readonly ok: false; readonly reason: string } {
  const no = (reason: string) => ({ ok: false, reason }) as const;
  if (!calibration) return no('no layout calibration is recorded, so nobody has chosen the tolerance');
  if (calibration.set !== 'dev') return no('the tolerance must be calibrated on the development set, never the held-out set');
  const v = calibration.maxLayoutDiffRatio;
  if (typeof v !== 'number' || !(v >= 0 && v < 1)) return no('the calibrated tolerance must be at least 0 and below 1');
  if (v !== configuredRatio) return no('the configured tolerance differs from the frozen calibrated value');
  if (Number.isNaN(Date.parse(calibration.frozenAt))) return no('the calibration has no valid freeze time');
  if (calibration.evidence.trim().length === 0) return no('the calibration does not say where its evidence is');
  if (!Number.isInteger(calibration.pagesMeasured) || calibration.pagesMeasured < 1) return no('the calibration measured no pages');
  return { ok: true };
}
