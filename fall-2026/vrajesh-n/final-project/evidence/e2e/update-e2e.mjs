// C15c E2E: an old connector gets the Download button. The real app and the real unpacked extension in Chromium,
// talking to a stand-in connector that answers like connector 0.7.0 (signed in, both tools found): older than
// CONNECTOR_MIN, so Profile, Models and the side panel must say it is out of date and offer the download, instead of
// letting a newer feature (the C16 sign-in) fail later.
//
// Test shims, all outside the code under test:
// 1. Chromium finds native hosts under HKCU\Software\Chromium. For this run that key points at the stand-in; its old
//    value is put back at the end. Google Chrome's own key is not touched.
// 2. The stand-in is a few lines of Node that answer the status op as connector 0.7.0 did.
// 3. The side panel page is opened as a tab (automation has no real side panel).
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/update-e2e.mjs
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const EXT = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const DOWNLOAD = 'https://github.com/Vrajesh-works/agent-proxa/releases/latest/download/ProxaConnector.exe';

const KEY = 'HKCU\\Software\\Chromium\\NativeMessagingHosts\\com.proxa.connector';
let oldHost = null;
try { oldHost = (execFileSync('reg', ['query', KEY, '/ve'], { encoding: 'utf8' }).match(/REG_SZ\s+(.+)/) || [])[1]?.trim() || null; } catch { /* none */ }
const DIR = mkdtempSync(join(tmpdir(), 'proxa-old-host-'));
writeFileSync(join(DIR, 'old.js'), `let buf = Buffer.alloc(0);
process.stdin.on('data', c => { buf = Buffer.concat([buf, c]); while (buf.length >= 4) { const n = buf.readUInt32LE(0); if (buf.length < 4 + n) break;
  const m = JSON.parse(buf.subarray(4, 4 + n)); buf = buf.subarray(4 + n);
  const data = m.op === 'status' ? { connector: '0.7.0', claude: { installed: true, loggedIn: true, plan: 'pro' }, codex: { installed: true, loggedIn: true, plan: 'ChatGPT' }, gemini: { installed: false } } : null;
  const b = Buffer.from(JSON.stringify(data ? { id: m.id, ok: true, data } : { id: m.id, ok: false, error: 'Unknown op' })); const h = Buffer.alloc(4); h.writeUInt32LE(b.length); process.stdout.write(Buffer.concat([h, b])); } });
process.stdin.on('end', () => process.exit(0));`);
writeFileSync(join(DIR, 'host.bat'), `@echo off\r\n"${process.execPath}" "%~dp0old.js" %*\r\n`);
writeFileSync(join(DIR, 'com.proxa.connector.json'), JSON.stringify({ name: 'com.proxa.connector', description: 'Old Proxa Connector (E2E stand-in)', path: join(DIR, 'host.bat'), type: 'stdio',
  allowed_origins: [`chrome-extension://${JSON.parse(readFileSync(fileURLToPath(new URL('../../proxa-connector/extension-id.json', import.meta.url)), 'utf8')).id}/`] }));
execFileSync('reg', ['add', KEY, '/ve', '/t', 'REG_SZ', '/d', join(DIR, 'com.proxa.connector.json'), '/f']);

const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 },
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
ctx.setDefaultTimeout(20000);
const log = (...x) => console.log(...x);
const flat = t => t.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(`app: ${e.message}`));
  app.on('console', m => m.type() === 'error' && !/Failed to load resource|GSI_LOGGER]: The given origin is not allowed/.test(m.text()) && errors.push(`app: ${m.text()}`));
  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="agent"]');
  await app.evaluate(() => { location.hash = '#/profile/models'; });
  await app.waitForSelector('.md-setup', { timeout: 30000 });
  const setup = flat(await app.locator('.md-setup').innerText());
  expect('Models says the connector is out of date', /Connector out of date/.test(setup), setup);
  const dl = app.locator('.md-setup a[href$="ProxaConnector.exe"]');
  expect('with the Download button for the latest connector', (await dl.count()) === 1 && (await dl.getAttribute('href')) === DOWNLOAD, setup);
  expect('the Claude card waits for the connector instead of offering a sign-in that would fail', /Waiting for the connector/.test(flat(await app.locator('.md[data-p="claude"]').innerText())) && !(await app.locator('[data-signin]').count()), '');
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await app.waitForTimeout(300);
  await app.screenshot({ path: join(HERE, 'e2e-88-models-update-connector.png') });

  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);   // shim 3
  await panel.waitForSelector('#ac .bad');
  const ac = flat(await panel.locator('#ac').innerText());
  expect('the side panel says the same, with the download link', /Proxa Connector out of date/.test(ac) && (await panel.locator(`#ac a[href="${DOWNLOAD}"]`).count()) === 1, ac);
  await panel.screenshot({ path: join(HERE, 'e2e-89-sidepanel-update-connector.png') });
  expect('no console or page errors', errors.length === 0, errors);
} catch (e) {
  failures++; log('FAIL', e.message);
} finally {
  await ctx.close();
  if (oldHost) execFileSync('reg', ['add', KEY, '/ve', '/t', 'REG_SZ', '/d', oldHost, '/f']);
  else execFileSync('reg', ['delete', KEY, '/f']);
  log(`Chromium connector key restored: ${oldHost ? 'old value' : 'removed, as before'}`);
  log(failures ? `${failures} FAILED` : 'ALL PASSED');
  process.exit(failures ? 1 : 0);
}
