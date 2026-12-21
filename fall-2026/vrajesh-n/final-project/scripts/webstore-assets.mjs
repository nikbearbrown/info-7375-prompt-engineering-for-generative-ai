// C15d: the Chrome Web Store images, composed from real E2E screenshots (evidence/e2e) with a short caption in the
// Proxa brand. Writes docs/webstore/screenshot-1..3.png (1280x800) and promo-small.png (440x280).
// Run after the E2E runs: PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node scripts/webstore-assets.mjs
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { lockup, symbol } from '../proxa-web/js/brand.js';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const url = p => new URL(`../${p}`, import.meta.url).href;
const OUT = fileURLToPath(new URL('../docs/webstore/', import.meta.url));
mkdirSync(OUT, { recursive: true });

const base = `
@font-face{font-family:"Inter";src:url("${url('proxa-web/fonts/InterVariable.woff2')}") format("woff2");font-weight:100 900}
@font-face{font-family:"Inter Display";src:url("${url('proxa-web/fonts/InterDisplay-SemiBold.woff2')}") format("woff2");font-weight:600}
*{box-sizing:border-box;margin:0}
body{font-family:"Inter",sans-serif;background:#f7f6f3;color:#1d1d1b;overflow:hidden}
.mk{display:block;flex:none}.mk .ring,.mk .wm{fill:currentColor}.mk .disc{fill:#e8492a}
h1{font-family:"Inter Display","Inter",sans-serif;font-weight:600;letter-spacing:-.04em;line-height:1.02}
.nw{white-space:nowrap}.stop{display:inline-block;width:.16em;height:.16em;border-radius:50%;background:#e8492a;margin-left:.05em}`;

// [file, headline, line, how the shot is framed, window height]. Only shots that crop clean of test-account wording
// are used: the Agent and Models pages always name the Replay model or the test plan, so they are left out.
const SLIDES = [
  ['e2e-64-sidepanel-filled.png', 'Fills the form with the resume you approved', 'Proxa fills an application from your approved resume and your saved answers. You read it, then you press Submit.', 'panel'],
  ['e2e-71-jobs.png', 'Jobs ranked against your own resume', 'Search company career pages once, then filter by date, place, experience and sponsorship as fast as you click.', 'wide'],
  ['e2e-55-tracker.png', 'Every application in one place', 'Each job whose resume you approved, where it stands, and the exact resume you sent. Proxa never applies for you.', 'wide', 640],
];
// The app screenshots are cropped to the main column: no sidebar and no test-mode bar, which real users never see.
const CROP = { x: 264, y: 76 };
const slide = ([file, h, p, frame, height = 800]) => `<!doctype html><html><head><style>${base}
body{width:1280px;height:800px;display:grid;grid-template-columns:${frame === 'panel' ? '560px 1fr' : '420px 1fr'};gap:0}
.copy{padding:72px 0 64px 72px;display:flex;flex-direction:column}
.copy .lockup{height:30px;width:auto;color:#1d1d1b;align-self:flex-start}
h1{font-size:${frame === 'panel' ? 48 : 46}px;margin-top:auto;max-width:${frame === 'panel' ? 430 : 330}px}
p{font-size:19px;line-height:1.5;color:#55534e;margin-top:22px;max-width:400px}
.shot{position:relative;overflow:hidden}
.wide .win{position:absolute;left:40px;top:72px;width:1100px;height:${height}px;overflow:hidden;border-radius:16px;background:#f7f6f3;box-shadow:0 30px 80px rgba(29,29,27,.18),0 0 0 1px rgba(29,29,27,.08)}
.wide .win img{position:absolute;left:-${CROP.x}px;top:-${CROP.y}px;width:1360px}
.panel{display:grid;place-items:start center;padding-top:56px;background:#1d1d1b}
.panel .frame{width:400px;height:760px;overflow:hidden;border-radius:18px;background:#fff;box-shadow:0 30px 80px rgba(0,0,0,.4)}
.panel img{width:400px;display:block}
</style></head><body><div class="copy">${lockup()}<h1>${h.replace(/(\S+)$/, '<span class="nw">$1<span class="stop"></span></span>')}</h1><p>${p}</p></div>
<div class="shot ${frame}">${frame === 'panel' ? `<div class="frame"><img src="${url(`evidence/e2e/${file}`)}"></div>` : `<div class="win"><img src="${url(`evidence/e2e/${file}`)}"></div>`}</div></body></html>`;

const promo = `<!doctype html><html><head><style>${base}
body{width:440px;height:280px;background:#1d1d1b;color:#f7f6f3;padding:34px 36px;display:flex;flex-direction:column}
.lockup{height:26px;width:auto;color:#f7f6f3;align-self:flex-start}
h1{font-size:30px;margin-top:auto;max-width:330px}
p{font-size:14px;color:#bdbab2;margin-top:10px}
.big{position:absolute;right:-56px;top:-64px;width:210px;height:auto;color:#33322e}
body>*:not(.big){position:relative}
</style></head><body>${symbol('big')}${lockup()}<h1>A resume for every <span class="nw">job<span class="stop"></span></span></h1><p>Built only from yours. You always press Submit.</p></body></html>`;

// A page opened from a file may load the screenshots and fonts beside it; one set from a string may not.
const TMP = mkdtempSync(join(tmpdir(), 'proxa-store-'));
const show = async (page, html, name) => { const f = join(TMP, `${name}.html`); writeFileSync(f, html); await page.goto(pathToFileURL(f).href, { waitUntil: 'load' }); await page.evaluate(() => document.fonts.ready); };
const browser = await chromium.launch({ executablePath: EXE });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
for (const [i, s] of SLIDES.entries()) {
  await show(page, slide(s), `s${i}`);
  await page.screenshot({ path: `${OUT}screenshot-${i + 1}.png` });
}
await page.setViewportSize({ width: 440, height: 280 });
await show(page, promo, 'promo');
await page.screenshot({ path: `${OUT}promo-small.png` });
await browser.close();
console.log(`Wrote ${SLIDES.length} screenshots and the small promo tile to ${OUT}`);
