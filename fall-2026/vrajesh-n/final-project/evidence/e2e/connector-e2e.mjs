// C15 E2E: the one-click Proxa Connector, the real program (dist/ProxaConnector.exe from scripts/build-connector.mjs).
// Flow: open the program as a user would (install mode) -> it copies itself and registers for four browsers -> the
// real extension in Chromium reaches the installed program -> the app's Profile, Models shows the tools Ready, with no
// setup card -> "proxa-connector.exe --uninstall" removes the keys, the manifest and the folder.
//
// Test shims, all outside the code under test:
// 1. LOCALAPPDATA points at a temporary folder, so the program installs there and not into the real profile.
// 2. The four browser keys under HKCU\Software\...\NativeMessagingHosts\com.proxa.connector are read first and put
//    back exactly afterwards, so the browsers on this computer end as they began.
// 3. The program's window is not a terminal here, so it does not wait for Enter.
// Screenshots never show an email.
//
// Run: node scripts/build-connector.mjs, npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/connector-e2e.mjs
import { cpSync, existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const PROGRAM = fileURLToPath(new URL('../../dist/ProxaConnector.exe', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const KEYS = ['Google\\Chrome', 'Microsoft\\Edge', 'BraveSoftware\\Brave-Browser', 'Chromium'].map(b => `HKCU\\Software\\${b}\\NativeMessagingHosts\\com.proxa.connector`);
const readKey = k => { try { return (execFileSync('reg', ['query', k, '/ve'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).match(/REG_SZ\s+(.+)/) || [])[1]?.trim() ?? ''; } catch { return null; } };
const log = (...a) => console.log(...a);
const flat = s => s.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const noEmail = t => !/[\w.+-]+@[\w-]+\.[\w.]+/.test(t);
const redact = s => s.replaceAll(process.env.USERPROFILE, '%USERPROFILE%');

if (!existsSync(PROGRAM)) { console.error('Build it first: node scripts/build-connector.mjs'); process.exit(1); }
const saved = Object.fromEntries(KEYS.map(k => [k, readKey(k)]));   // shim 2
const LOCAL = mkdtempSync(join(tmpdir(), 'proxa-local-'));        // shim 1
const env = { ...process.env, LOCALAPPDATA: LOCAL };
const DIR = join(LOCAL, 'Proxa', 'Connector'), INSTALLED = join(DIR, 'proxa-connector.exe'), MANIFEST = join(DIR, 'com.proxa.connector.json');
let ctx;
try {
  // ---- Open the program: install mode ----
  const out = execFileSync(PROGRAM, [], { env, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 120000 });
  log('program said:\n' + redact(out).split('\n').map(l => `  | ${l}`).join('\n'));
  expect('it says it installed for this Windows user and registered four browsers', /Installed for this Windows user/.test(out) && /Registered with Chrome, Edge, Brave and Chromium/.test(out), out);
  expect('it reports each model tool', /Claude Code: /.test(out) && /Codex CLI: /.test(out), out);
  expect('it tells the user what to do next', /Close every Chrome window and open Chrome again/.test(out), out);
  expect('it copied itself into LocalAppData\\Proxa\\Connector', existsSync(INSTALLED), INSTALLED);
  const m = JSON.parse(readFileSync(MANIFEST, 'utf8'));
  const devId = JSON.parse(readFileSync(fileURLToPath(new URL('../../proxa-connector/extension-id.json', import.meta.url)), 'utf8')).id;
  expect('the manifest runs the installed copy and allows only the Proxa extension', m.path === INSTALLED && m.allowed_origins.includes(`chrome-extension://${devId}/`) && m.allowed_origins.every(o => /^chrome-extension:\/\/[a-p]{32}\/$/.test(o)), m);
  expect('all four browser keys point at that manifest', KEYS.every(k => readKey(k) === MANIFEST), KEYS.map(readKey));

  // ---- The real extension reaches the installed program ----
  const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-'));
  cpSync(SRC, EXT, { recursive: true });
  ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
    executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 },
    args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  ctx.setDefaultTimeout(30000);
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const st = await sw.evaluate(() => new Promise(res => chrome.runtime.sendNativeMessage('com.proxa.connector', { op: 'status', payload: {} }, r => res(r || { error: chrome.runtime.lastError?.message }))));
  expect('the extension talks to the installed program: version 0.8.1 with each tool\'s status', st?.ok && st.data.connector === '0.8.1' && 'claude' in st.data && 'codex' in st.data, { ok: st?.ok, connector: st?.data?.connector, error: st?.error });

  // ---- The app: Models shows the tools, no setup card ----
  const app = await ctx.newPage();
  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="agent"]');
  await app.evaluate(() => { location.hash = '#/profile/models'; });
  await app.waitForSelector('.md[data-p="claude"]');
  await app.waitForFunction(() => !/Waiting for the connector/.test(document.querySelector('.md[data-p="claude"]')?.innerText || ''));
  const card = flat(await app.locator('.md[data-p="claude"]').innerText());
  expect('Models has no "Set up once" card once the program is installed', !(await app.locator('.md-setup').count()), '');
  expect('and Claude shows its real status through it', /Ready|not signed in|not found/.test(card), card);
  expect('the Models page shows no email', noEmail(await app.locator('#pbody').innerText()), '');
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await app.waitForTimeout(400);
  await app.screenshot({ path: join(HERE, 'e2e-80-models-connector-installed.png') });
  await ctx.close(); ctx = null;

  // ---- Uninstall ----
  const bye = execFileSync(INSTALLED, ['--uninstall'], { env, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 60000 });
  log('uninstall said:\n' + bye.split('\n').map(l => `  | ${l}`).join('\n'));
  expect('--uninstall removes all four keys and the manifest', KEYS.every(k => readKey(k) === null) && !existsSync(MANIFEST), KEYS.map(readKey));
  await new Promise(r => setTimeout(r, 5000));
  expect('and the folder, once the program has closed', !existsSync(DIR), DIR);
} catch (e) {
  failures++; log(`FAIL ${e.message}`);
} finally {
  if (ctx) await ctx.close();
  for (const [k, v] of Object.entries(saved)) {
    if (v === null) { try { execFileSync('reg', ['delete', k, '/f'], { stdio: 'ignore' }); } catch { /* already gone */ } }
    else execFileSync('reg', ['add', k, '/ve', '/t', 'REG_SZ', '/d', v, '/f'], { stdio: 'ignore' });
  }
  const back = KEYS.every(k => readKey(k) === saved[k]);
  log(`browser keys restored to their old values: ${back ? 'yes' : 'NO'}`);
  if (!back) failures++;
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
