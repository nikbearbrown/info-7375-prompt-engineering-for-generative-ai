/**
 * Audit finding A-4 (2026-12-20): the re-scanner masks the box of each changed target before it compares screenshots.
 * For a whole-page rule (html-has-lang, document-title and others) axe names `html` or `body`, whose box is the page's
 * whole content, so a layout change inside the content was not counted; only the canvas outside the box (below a short
 * page) was compared. Whole-page targets are now never masked; element targets still are. Pure tests: synthetic PNGs,
 * no browser. The synthetic whole-page box here covers the entire canvas, the worst case of that blind spot.
 */
import { PNG } from 'pngjs';
import { describe, expect, it } from 'vitest';
import { comparePngs, isWholePageTarget, type Box } from '../src/adapters/pixel-diff';
import { judgeFix } from '../src/verify';
import { DESKTOP, makeRescan, makeScan, V1 } from './support/builders';

const W = 100;
const H = 100;
/** A white page; with `band`, rows 60-79 are black (a block that moved into view). */
function page(band = false): Buffer {
  const p = new PNG({ width: W, height: H });
  for (let i = 0; i < W * H; i++) {
    const black = band && Math.floor(i / W) >= 60 && Math.floor(i / W) < 80;
    p.data.fill(black ? 0 : 255, i * 4, i * 4 + 3);
    p.data[i * 4 + 3] = 255;
  }
  return PNG.sync.write(p);
}
const WHOLE_PAGE: Box = { x: 0, y: 0, width: W, height: H };
const ELEMENT: Box = { x: 10, y: 10, width: 20, height: 20 };

/** What the re-scanner now does: drop whole-page targets before masking. */
const masksFor = (targets: { target: string[]; box: Box }[]): Box[] => targets.filter((t) => !isWholePageTarget(t.target)).map((t) => t.box);

const judge = (ratio: number) =>
  judgeFix(V1.key, [{ baseline: makeScan([V1], { viewport: DESKTOP }), after: makeRescan([], { diffRatio: ratio, viewport: DESKTOP }) }], { maxLayoutDiffRatio: 0.005 });

describe('which targets are whole-page (A-4)', () => {
  it.each([['html'], ['HTML'], [' body '], ['body'], [':root'], ['html > body'], ['iframe#embed', 'html'], ['iframe', 'body']])('%j is whole-page, never masked', (...t) => {
    expect(isWholePageTarget(t)).toBe(true);
  });
  it.each([['img'], ['main > img'], ['body > main'], ['#logo'], ['html > body > img'], ['iframe', 'img'], ['.body'], ['bodyx'], ['htmlx']])('%j is an element, still masked', (...t) => {
    expect(isWholePageTarget(t)).toBe(false);
  });
  it('an empty target is not whole-page (the re-scanner skips it anyway)', () => {
    expect(isWholePageTarget([])).toBe(false);
  });
});

describe('a whole-page fix that breaks the layout now fails (A-4)', () => {
  const baseline = page();
  const broken = page(true); // 20% of the pixels changed

  it('before the fix: masking the html box hid a 20% layout change completely (ratio 0, the fix passed)', () => {
    const r = comparePngs(baseline, broken, [WHOLE_PAGE]);
    expect(r.ratio).toBe(0);
    expect(judge(r.ratio)).toMatchObject({ passed: true, failures: [] });
  });

  it.each([[['html']], [['body']]])('after the fix: target %j is not masked, the change is measured and the fix fails with LAYOUT_BROKEN', (target) => {
    const r = comparePngs(baseline, broken, masksFor([{ target, box: WHOLE_PAGE }]));
    expect(r.ratio).toBeCloseTo(0.2, 5);
    expect(r.ratio).toBeGreaterThan(0.005);
    expect(judge(r.ratio)).toMatchObject({ passed: false, failures: ['LAYOUT_BROKEN'] });
  });

  it('a whole-page fix that changes nothing visible still passes (html-has-lang adds an attribute only)', () => {
    const r = comparePngs(baseline, page(), masksFor([{ target: ['html'], box: WHOLE_PAGE }]));
    expect(r.ratio).toBe(0);
    expect(judge(r.ratio)).toMatchObject({ passed: true });
  });

  it('element targets are still masked: a change inside the element is ignored, one outside it is counted', () => {
    const inside = new PNG({ width: W, height: H });
    PNG.sync.read(baseline).data.copy(inside.data);
    for (let y = 12; y < 28; y++) for (let x = 12; x < 28; x++) inside.data.fill(0, (y * W + x) * 4, (y * W + x) * 4 + 3);
    const changedInside = PNG.sync.write(inside);
    expect(comparePngs(baseline, changedInside, masksFor([{ target: ['img'], box: ELEMENT }])).ratio).toBe(0);
    expect(comparePngs(baseline, broken, masksFor([{ target: ['img'], box: ELEMENT }])).ratio).toBeCloseTo(0.2, 5);
  });
});
