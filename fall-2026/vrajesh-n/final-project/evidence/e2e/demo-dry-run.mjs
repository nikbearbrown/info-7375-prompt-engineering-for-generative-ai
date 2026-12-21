// Run: PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/demo-dry-run.mjs <screenshot folder> <repo folder>  (npm run serve on 8080)
// Demo dry run: the recording's clicks on the real app, real extension, real job boards (no mocks), test mode.
import { cpSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
const { chromium } = await import(pathToFileURL(process.env.PLAYWRIGHT_CORE).href);
const OUT = process.argv[2], REPO = process.argv[3];
const APP = 'http://localhost:8080/app/';
const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-')); cpSync(join(REPO, 'proxa-extension'), EXT, { recursive: true });
const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-dry-')), {
  executablePath: `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`, headless: false,
  viewport: { width: 1360, height: 860 }, args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`] });
ctx.setDefaultTimeout(60000);
const errors = [], t0 = Date.now(); let last = t0, n = 0;
const step = async (page, name) => { const now = Date.now(); console.log(`${String(++n).padStart(2)} ${name}  (+${((now - last) / 1000).toFixed(1)} s)`); last = now; await page.waitForTimeout(400); await page.screenshot({ path: join(OUT, `${String(n).padStart(2, '0')}.png`) }); };
const flat = s => s.replace(/\s+/g, ' ').trim();
try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
  app.on('console', m => m.type() === 'error' && !/GSI_LOGGER|Failed to load resource/.test(m.text()) && errors.push(`console: ${m.text()}`));
  await app.goto(`${APP}#/home?e2e=1`); await app.reload(); await app.waitForSelector('.nav[data-n="agent"]');
  await step(app, `Home, test mode banner: "${flat(await app.locator('#demobar').innerText())}"`);
  await app.evaluate(() => { location.hash = '#/profile/master'; }); await app.waitForSelector('#m-sample');
  await app.click('#m-sample'); await step(app, 'Profile, sample resume pasted');
  await app.click('#m-read'); await app.waitForSelector('#e-ok'); await step(app, 'Master review screen');
  await app.click('#e-ok'); await app.waitForSelector('#m-edit'); await step(app, 'Master confirmed');
  await app.click('.nav[data-n="jobs"]'); await app.waitForSelector('#fd-go'); await step(app, 'Jobs page before search');
  await app.click('#fd-go');
  await app.waitForFunction(() => document.querySelectorAll('.fd-row').length || /No jobs|no match|0 jobs/i.test(document.querySelector('main')?.innerText || ''), null, { timeout: 120000 });
  const rows = await app.locator('.fd-row').count();
  await step(app, `Jobs searched on the real boards: ${rows} rows; top: ${rows ? flat(await app.locator('.fd-title').first().innerText()) : '-'}`);
  const filt = app.locator('.fd-filters select, .fd-filters input[type=checkbox], .chip, .pill').first();
  console.log(`   filter controls found: ${await app.locator('.fd-filters select, .fd-filters input, .chip, .pill').count()}`);
  if (!rows) throw new Error('no jobs to tailor');
  await app.waitForFunction(() => !/reading/i.test([...document.querySelectorAll('.fd-row')].map(r => r.innerText).join(' ')), null, { timeout: 90000 }).catch(() => console.log('   still reading after 90 s'));
  await step(app, `Jobs after reading: ${(await app.locator('.fd-row').allInnerTexts()).map(t => flat(t).slice(0, 90)).join(' | ')}`);
  const scored = await app.locator('.fd-row').evaluateAll(rs => rs.findIndex(r => /\d+%/.test(r.innerText)));
  console.log(`   first row with an overlap score: ${scored}`);
  await app.locator('.fd-row').nth(Math.max(scored, 0)).locator('[data-create]').click();
  await app.waitForURL(/#\/agent\//); await app.waitForSelector('#d-approve', { timeout: 60000 });
  await step(app, 'Agent session, resume ready');
  await app.click('.tabs [data-t="log"]');
  console.log(`   log: ${flat(await app.locator('.lg').first().innerText()).slice(0, 300)}`);
  await step(app, 'Agent Log tab');
  await app.locator('.lg-d summary').first().click(); await step(app, 'Exact prompt opened');
  await app.click('.tabs [data-t="resume"], .tabs [data-t]:first-child').catch(() => {});
  await app.click('#d-approve'); await app.waitForSelector('.banner.info'); await step(app, 'Approved');
  const fill = app.locator('#d-fill');
  console.log(`   Apply with autofill: ${await fill.count() ? (await fill.isDisabled() ? 'disabled' : 'enabled') : 'not found'}; text near it: ${flat(await app.locator('.detail').innerText()).slice(0, 200)}`);
  if (await fill.count() && !(await fill.isDisabled())) {
    const [form] = await Promise.all([ctx.waitForEvent('page', { timeout: 15000 }).catch(() => null), fill.click()]);
    await app.waitForTimeout(1500);
    console.log(`   Apply with autofill opened: ${form ? form.url() : 'no new tab'}`);
    await step(app, 'After Apply with autofill');
    if (form) { await form.waitForLoadState().catch(() => {}); await form.screenshot({ path: join(OUT, 'form.png') }); }
    const sp = await ctx.newPage(); await sp.goto(`chrome-extension://${extId}/sidepanel.html`); await sp.waitForTimeout(2500);
    console.log(`   side panel (as a page): ${flat(await sp.locator('body').innerText()).slice(0, 500)}`);
    await sp.screenshot({ path: join(OUT, 'sidepanel.png'), fullPage: true });
    await sp.close(); if (form) await form.close();
  }
  await app.bringToFront();
  await app.click('.nav[data-n="tracker"]'); await app.waitForSelector('.tk-card'); await step(app, 'Tracker');
  console.log(`total ${((Date.now() - t0) / 1000).toFixed(0)} s of clicking`);
} catch (e) { console.log('STOPPED:', e.message); }
console.log(errors.length ? `errors:\n${errors.join('\n')}` : 'no page errors');
await ctx.close();
