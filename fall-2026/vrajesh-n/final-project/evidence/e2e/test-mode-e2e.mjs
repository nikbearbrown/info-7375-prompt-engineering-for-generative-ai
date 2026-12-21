// C13e E2E: local test mode reaches the extension. The real app and the real unpacked extension in Chromium.
// Flow: test mode (Replay model) with a confirmed master -> the side panel says test mode and lists no real model ->
// a model request from the side panel is refused before the connector -> Profile, Models, Use the real models -> the
// extension knows at once (the real models are listed, no test-mode refusal) -> Back to the Replay model -> on again.
// Screenshots never show an email. Run: npm run serve, then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/test-mode-e2e.mjs
import { cpSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const APP = 'http://localhost:8080/app/';
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; console.log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const flat = s => s.replace(/\s+/g, ' ').trim();
const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-')); cpSync(SRC, EXT, { recursive: true });
const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`, headless: false,
  viewport: { width: 1360, height: 860 }, args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`] });
ctx.setDefaultTimeout(30000);
const errors = [];
try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const id = new URL(sw.url()).host;
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(e.message));
  await app.goto(`${APP}#/home?e2e=1`); await app.reload(); await app.waitForSelector('.nav[data-n="agent"]');
  await app.evaluate(() => { location.hash = '#/profile/master'; }); await app.waitForSelector('#m-sample');
  await app.click('#m-sample'); await app.click('#m-read'); await app.waitForSelector('#e-ok'); await app.click('#e-ok'); await app.waitForSelector('#m-edit');
  const synced = () => sw.evaluate(async () => (await chrome.storage.local.get('synced')).synced);
  await app.waitForFunction(() => true); await new Promise(r => setTimeout(r, 800));
  expect('the app told the extension it is in test mode', (await synced())?.testMode === true, (await synced())?.testMode);

  const sp = await ctx.newPage(); sp.on('pageerror', e => errors.push(e.message));
  await sp.goto(`chrome-extension://${id}/sidepanel.html`); await sp.waitForFunction(() => !/Checking/.test(document.getElementById('ac')?.innerText || ''));
  const ac = flat(await sp.locator('#ac').innerText());
  expect('the side panel says test mode and the Replay model, and lists no real model', /Test mode/.test(ac) && /Replay model/.test(ac) && !/Claude Code|Codex CLI/.test(ac), ac);
  expect('the side panel shows no email', !/[\w.+-]+@[\w-]+\.[\w.]+/.test(ac), ac);
  await sp.locator('#ac').locator('xpath=..').screenshot({ path: join(HERE, 'e2e-91-sidepanel-test-mode.png') });
  const ask = () => sp.evaluate(() => new Promise(res => chrome.runtime.sendMessage({ op: 'ask', payload: { provider: 'claude', model: 'sonnet', system: 's', user: 'u' } }, r => res(r))));
  const r1 = await ask();
  expect('a model request from the side panel is refused, with the reason, before the connector', r1 && r1.ok === false && /test mode/i.test(r1.error) && /Replay model/.test(r1.error), r1);

  await app.evaluate(() => { location.hash = '#/profile/models'; }); await app.waitForSelector('#md-replay');
  await app.click('#md-replay'); await new Promise(r => setTimeout(r, 1000));
  expect('Use the real models: the extension knows at once', (await synced())?.testMode === false, (await synced())?.testMode);
  await sp.reload(); await sp.waitForFunction(() => !/Checking/.test(document.getElementById('ac')?.innerText || ''));
  const ac2 = flat(await sp.locator('#ac').innerText());
  expect('the side panel no longer says test mode', !/Test mode/.test(ac2), ac2.slice(0, 200));
  const r2 = await ask();
  expect('a request is no longer refused for test mode (it goes on to the connector)', !(r2?.error && /test mode/i.test(r2.error)), r2);

  await app.waitForSelector('#md-replay'); await app.click('#md-replay'); await new Promise(r => setTimeout(r, 1000));
  expect('Back to the Replay model: test mode is on again in the extension', (await synced())?.testMode === true, (await synced())?.testMode);
  expect('no page errors', errors.length === 0, errors);
} catch (e) { failures++; console.log('FAIL stopped:', e.message); }
await ctx.close();
console.log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exit(failures ? 1 : 0);
