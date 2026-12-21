/**
 * Pull request title and body, built in code from structured fields only (counts, rule ids, scan ids,
 * the diff hash). Page text is never interpolated into them.
 */

import type { DiffHash } from './types';

const safeId = (s: string): string => s.replace(/[^A-Za-z0-9._-]/g, '_').slice(0, 60);

export function buildPrTitle(fixedCount: number): string {
  return `Fix ${fixedCount} accessibility ${fixedCount === 1 ? 'violation' : 'violations'} (A11yProof)`;
}

export interface PrBodyFields {
  readonly fixedCount: number;
  readonly remainingCount: number;
  readonly ruleIds: readonly string[];
  readonly scanIds: readonly string[];
  readonly diffHash: DiffHash;
  readonly stepsUsed: number;
}

export function buildPrBody(f: PrBodyFields): string {
  const rules = [...new Set(f.ruleIds.map(safeId))].sort();
  return [
    `This change fixes ${f.fixedCount} axe-core ${f.fixedCount === 1 ? 'violation' : 'violations'}. ${f.remainingCount} detected ${f.remainingCount === 1 ? 'violation remains' : 'violations remain'} on the scanned pages.`,
    '',
    `Rules: ${rules.length > 0 ? rules.join(', ') : 'none'}`,
    `Re-scan ids: ${f.scanIds.map(safeId).join(', ') || 'none'}`,
    `Diff hash: ${f.diffHash}`,
    `Steps used: ${f.stepsUsed}`,
    '',
    'A person approved exactly this diff. The approval is bound to the diff hash above.',
    '',
    'Automated checks see only part of the problem: axe-core cannot judge whether alt text is meaningful, and a clean re-scan is not a claim of legal compliance. Please review the change as you would any other.',
  ].join('\n');
}

// ---------------------------------------------------------------------------
// Checking text that is about to be published (step 3)
// ---------------------------------------------------------------------------

/**
 * Reads the structured fields back out of a body that `buildPrBody` produced, or returns null.
 * The PR opener uses it to check that a title and body are exactly what the code would have built:
 * it extracts the fields, rebuilds the text, and requires the rebuilt text to be identical. Any extra
 * character, line or reordering (for example text that came from a page) makes the round trip fail.
 */
export function parsePrBody(body: string): PrBodyFields | null {
  const lines = body.split('\n');
  const first = /^This change fixes (\d+) axe-core violations?\. (\d+) detected violations? remains? on the scanned pages\.$/.exec(lines[0] ?? '');
  const rules = /^Rules: (.*)$/.exec(lines[2] ?? '');
  const scans = /^Re-scan ids: (.*)$/.exec(lines[3] ?? '');
  const hash = /^Diff hash: (sha256:[0-9a-f]{64})$/.exec(lines[4] ?? '');
  const steps = /^Steps used: (\d+)$/.exec(lines[5] ?? '');
  if (!first || !rules || !scans || !hash || !steps) return null;
  const list = (s: string): string[] => (s === 'none' ? [] : s.split(', '));
  return {
    fixedCount: Number(first[1]),
    remainingCount: Number(first[2]),
    ruleIds: list(rules[1]!),
    scanIds: list(scans[1]!),
    diffHash: hash[1]!,
    stepsUsed: Number(steps[1]),
  };
}

/** True only if `title` and `body` are exactly what `buildPrTitle` / `buildPrBody` produce for the same diff hash. */
export function isCanonicalPrText(title: string, body: string, diffHash: DiffHash): boolean {
  const t = /^Fix (\d+) accessibility violations? \(A11yProof\)$/.exec(title);
  const fields = parsePrBody(body);
  if (!t || !fields) return false;
  if (fields.diffHash !== diffHash) return false;
  if (buildPrTitle(Number(t[1])) !== title) return false;
  return buildPrBody(fields) === body;
}
