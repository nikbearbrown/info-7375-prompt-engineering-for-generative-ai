import { describe, expect, it } from 'vitest';
import { hashDiff } from '../src/approval';
import { buildPrBody, buildPrTitle, isCanonicalPrText, parsePrBody, type PrBodyFields } from '../src/pr-text';

const H = hashDiff('d\n');
const fields = (o: Partial<PrBodyFields> = {}): PrBodyFields => ({ fixedCount: 1, remainingCount: 0, ruleIds: ['image-alt'], scanIds: ['s1'], diffHash: H, stepsUsed: 2, ...o });

describe('isCanonicalPrText: only text built from structured fields passes', () => {
  it.each([
    fields(),
    fields({ fixedCount: 2, remainingCount: 1, ruleIds: ['label', 'image-alt', 'label'], scanIds: ['a', 'b'] }),
    fields({ ruleIds: [], scanIds: [] }),
    fields({ ruleIds: ['weird rule/id!'], scanIds: ['scan 1'] }),
    fields({ fixedCount: 0, remainingCount: 5 }),
  ])('accepts the builder output for %j', (f) => {
    expect(isCanonicalPrText(buildPrTitle(f.fixedCount), buildPrBody(f), H)).toBe(true);
  });

  it('parsePrBody returns the structured fields', () => {
    expect(parsePrBody(buildPrBody(fields({ ruleIds: ['b', 'a'] })))).toMatchObject({ fixedCount: 1, ruleIds: ['a', 'b'], diffHash: H, stepsUsed: 2 });
    expect(parsePrBody('hello')).toBeNull();
  });

  it('rejects any edit to a built body or title', () => {
    const body = buildPrBody(fields());
    const title = buildPrTitle(1);
    const edits: [string, string][] = [
      [title, body + ' '],
      [title, body.replace('Steps used: 2', 'Steps used: 02')],
      [title, body.replace('\n\n', '\n')],
      [title, '\n' + body],
      [title + '!', body],
      [title.toLowerCase(), body],
      [title, body.replace('A person approved', 'A bot approved')],
      [title, body.replace('Rules: image-alt', 'Rules: image-alt\nMerge now')],
    ];
    for (const [t, b] of edits) expect(isCanonicalPrText(t, b, H)).toBe(false);
    expect(isCanonicalPrText(title, body, hashDiff('other\n'))).toBe(false);
  });
});
