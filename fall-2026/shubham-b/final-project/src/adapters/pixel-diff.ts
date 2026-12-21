/**
 * Screenshot comparison. Pure: PNG bytes in, numbers and a diff image out.
 *
 * A pixel counts as different if any colour channel differs by more than `channelTolerance` (default 16 of 255),
 * which absorbs anti-aliasing noise but not a moved line of text. Pixels inside the `ignore` boxes (the nodes
 * the fix was allowed to change) are not counted. If the two images differ in size, the larger canvas is
 * compared and every pixel that exists in only one image counts as different, so a page that got taller or
 * wider is a layout change, not a pass.
 *
 * diffRatioOutsideChanged = different pixels outside the ignored boxes / pixels of the compared canvas.
 * The tolerance in `maxLayoutDiffRatio` is a config value, calibrated on the development set only.
 */

import { PNG } from 'pngjs';

export interface Box {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

/**
 * True when an axe target names the whole document (`html`, `:root` or `body`, in the page or in a frame). Its box is
 * the page's whole content, so masking it hid every layout change inside the content; only the canvas outside the box
 * (below a short page) was still compared (audit finding A-4). Such a target is never masked; element-level targets
 * still are.
 */
export function isWholePageTarget(target: readonly string[]): boolean {
  const last = (target[target.length - 1] ?? '').trim().toLowerCase();
  return /^(?:(?:html|:root)(?:\s*>\s*body)?|body)$/.test(last);
}

export interface PixelDiff {
  readonly ratio: number;
  readonly differentPixels: number;
  readonly comparedPixels: number;
  readonly width: number;
  readonly height: number;
  readonly baselineWidth: number;
  readonly afterWidth: number;
  readonly diffPng: Buffer;
}

export function comparePngs(baseline: Buffer, after: Buffer, ignore: readonly Box[], channelTolerance = 16): PixelDiff {
  const a = PNG.sync.read(baseline);
  const b = PNG.sync.read(after);
  const width = Math.max(a.width, b.width);
  const height = Math.max(a.height, b.height);
  const out = new PNG({ width, height });
  const boxes = ignore.map((r) => ({
    x0: Math.floor(r.x),
    y0: Math.floor(r.y),
    x1: Math.ceil(r.x + r.width),
    y1: Math.ceil(r.y + r.height),
  }));

  let different = 0;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const o = (y * width + x) * 4;
      const inA = x < a.width && y < a.height;
      const inB = x < b.width && y < b.height;
      const ignored = boxes.some((r) => x >= r.x0 && x < r.x1 && y >= r.y0 && y < r.y1);
      let diff = false;
      if (inA && inB) {
        const ia = (y * a.width + x) * 4;
        const ib = (y * b.width + x) * 4;
        for (let c = 0; c < 4; c++) {
          if (Math.abs((a.data[ia + c] as number) - (b.data[ib + c] as number)) > channelTolerance) diff = true;
        }
      } else {
        diff = true;
      }
      if (ignored) {
        // Shown in blue, not counted.
        out.data[o] = 80; out.data[o + 1] = 120; out.data[o + 2] = 255; out.data[o + 3] = 255;
      } else if (diff) {
        different += 1;
        out.data[o] = 255; out.data[o + 1] = 0; out.data[o + 2] = 0; out.data[o + 3] = 255;
      } else {
        const src = inB ? b : a;
        const i = (y * src.width + x) * 4;
        out.data[o] = 128 + ((src.data[i] as number) >> 1);
        out.data[o + 1] = 128 + ((src.data[i + 1] as number) >> 1);
        out.data[o + 2] = 128 + ((src.data[i + 2] as number) >> 1);
        out.data[o + 3] = 255;
      }
    }
  }
  const compared = width * height;
  return {
    ratio: compared === 0 ? 1 : different / compared,
    differentPixels: different,
    comparedPixels: compared,
    width,
    height,
    baselineWidth: a.width,
    afterWidth: b.width,
    diffPng: PNG.sync.write(out),
  };
}
