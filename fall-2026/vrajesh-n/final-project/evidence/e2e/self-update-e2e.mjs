// C17 E2E: the connector updates itself. Real programs, real install, the real extension in Chromium.
// Flow: build this repo's connector (CUR) and a copy one patch newer (NEXT) -> install CUR as a user does (open it) ->
// Chromium starts it through the extension -> it finds NEXT in the "latest release", checks the signature and the
// SHA-256, swaps itself -> the next start is NEXT, with no click, and its manifest allows the Web Store extension too
// (C17e) -> a later release signed with another key is refused.
//
// Test shims, all outside the code under test:
// 1. Both programs are built from a copy of host.js whose UPDATE_KEY is a test key made here (the real private key is
//    only in the repository secret), and the second copy says VERSION NEXT.
// 2. A local web server plays the GitHub releases page (PROXA_UPDATE_BASE); the paths are the real ones.
// 3. LOCALAPPDATA points at a temporary folder, and the four browser registry keys are read first and put back exactly.
// 4. To make a second check due without waiting 6 hours, the script moves the time in update.json back.
// 5. After the install, the manifest is set back to what connector 0.8.0 wrote (the unpacked extension only), to see
//    the update bring in the Web Store id.
// Screenshots never show an email.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/self-update-e2e.mjs
import { cpSync, existsSync, mkdtempSync, readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createHash, generateKeyPairSync, sign } from 'node:crypto';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const host = createRequire(import.meta.url)('../../proxa-connector/host.js');
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const KEYS = ['Google\\Chrome', 'Microsoft\\Edge', 'BraveSoftware\\Brave-Browser', 'Chromium'].map(b => `HKCU\\Software\\${b}\\NativeMessagingHosts\\com.proxa.connector`);
const readKey = k => { try { return (execFileSync('reg', ['query', k, '/ve'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).match(/REG_SZ\s+(.+)/) || [])[1]?.trim() ?? ''; } catch { return null; } };
const log = (...a) => console.log(...a);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const sha = f => createHash('sha256').update(readFileSync(f)).digest('hex');
const redact = s => String(s).replaceAll(process.env.USERPROFILE, '%USERPROFILE%');
async function until(what, fn, ms = 90000) {
  const end = Date.now() + ms;
  while (Date.now() < end) { const v = await fn(); if (v) return v; await sleep(500); }
  return null;
}

// ---- Shim 1: two programs with a test key ----
const WORK = mkdtempSync(join(tmpdir(), 'proxa-selfupd-'));
const test = generateKeyPairSync('ec', { namedCurve: 'secp384r1' }), other = generateKeyPairSync('ec', { namedCurve: 'secp384r1' });
const testKey = test.publicKey.export({ type: 'spki', format: 'der' }).toString('base64');
const CUR = host.VERSION, NEXT = CUR.replace(/\d+$/, n => +n + 1), LATER = NEXT.replace(/\d+$/, n => +n + 1);
const src = readFileSync(join(ROOT, 'proxa-connector/host.js'), 'utf8');
if (!src.includes(`const VERSION = '${CUR}';`) || !src.includes(`const UPDATE_KEY = '${host.UPDATE_KEY}';`)) throw new Error('host.js changed shape');
const programs = {};
for (const v of [CUR, NEXT]) {
  const main = join(WORK, `host-${v}.js`), out = join(WORK, `ProxaConnector-${v}.exe`);
  writeFileSync(main, src.replace(`const VERSION = '${CUR}';`, `const VERSION = '${v}';`).replace(`const UPDATE_KEY = '${host.UPDATE_KEY}';`, `const UPDATE_KEY = '${testKey}';`));
  execFileSync(process.execPath, [join(ROOT, 'scripts/build-connector.mjs'), '--main', main, '--out', out], { stdio: 'ignore', timeout: 300000 });
  programs[v] = out;
}
// C18f: a third program, correctly signed, that fails its own self-test (a broken release).
{
  const main = join(WORK, 'host-broken.js'), out = join(WORK, 'ProxaConnector-broken.exe');
  const broken = src.replace(`const VERSION = '${CUR}';`, `const VERSION = '${LATER}';`).replace(`const UPDATE_KEY = '${host.UPDATE_KEY}';`, `const UPDATE_KEY = '${testKey}';`)
    .replace('say(`proxa-connector ${VERSION}`); process.exit(0);', 'process.exit(3);');
  if (!broken.includes('process.exit(3);')) throw new Error('host.js self-test changed shape');
  writeFileSync(main, broken);
  execFileSync(process.execPath, [join(ROOT, 'scripts/build-connector.mjs'), '--main', main, '--out', out], { stdio: 'ignore', timeout: 300000 });
  programs.broken = out;
}
log(`built test programs ${Object.keys(programs).join(', ')}`);
const release = (version, file, key = test.privateKey) => {
  const sha256 = sha(file);
  return { version, sha256, sig: sign('sha384', Buffer.from(host.releaseMessage(version, sha256)), key).toString('base64') };
};

// ---- Shim 2: the releases page ----
let latest = release(NEXT, programs[NEXT]);
const assets = { [`/releases/download/connector-v${NEXT}/ProxaConnector.exe`]: programs[NEXT], [`/releases/download/connector-v${LATER}/ProxaConnector.exe`]: programs[NEXT] };
const hits = [];
const server = createServer((req, res) => {
  hits.push(req.url);
  if (req.url === '/releases/latest/download/latest.json') { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify(latest)); }
  if (assets[req.url]) { res.writeHead(200, { 'content-type': 'application/octet-stream' }); return res.end(readFileSync(assets[req.url])); }
  res.writeHead(404); res.end();
});
await new Promise(r => server.listen(8099, '127.0.0.1', r));

const saved = Object.fromEntries(KEYS.map(k => [k, readKey(k)]));   // shim 3
const LOCAL = mkdtempSync(join(tmpdir(), 'proxa-local-'));
const env = { ...process.env, LOCALAPPDATA: LOCAL };
const DIR = join(LOCAL, 'Proxa', 'Connector'), INSTALLED = join(DIR, 'proxa-connector.exe');
const record = () => { try { return JSON.parse(readFileSync(join(DIR, 'update.json'), 'utf8')); } catch { return null; } };
let ctx;
try {
  // ---- The user opens connector CUR once ----
  const out = execFileSync(programs[CUR], [], { env, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 120000 });
  expect(`the installer of ${CUR} says it keeps itself up to date`, /keeps itself up to date/.test(out), out);
  expect('it installed into LocalAppData\\Proxa\\Connector', existsSync(INSTALLED) && sha(INSTALLED) === sha(programs[CUR]), INSTALLED);
  expect('installing is not a check: nothing asked the releases page yet', hits.length === 0, hits);
  const MANIFEST = join(DIR, 'com.proxa.connector.json'), STORE = 'chrome-extension://dkpfkjfckbebjflkdfmoidmlgdgbhpeg/';
  const origins = () => JSON.parse(readFileSync(MANIFEST, 'utf8')).allowed_origins;
  expect('a fresh install already allows the unpacked extension and the Web Store one', origins().length === 2 && origins().includes(STORE), origins());
  const m0 = JSON.parse(readFileSync(MANIFEST, 'utf8'));   // shim 5
  writeFileSync(MANIFEST, JSON.stringify({ ...m0, allowed_origins: m0.allowed_origins.filter(o => o !== STORE) }, null, 2));

  // ---- Chromium starts it through the real extension ----
  const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-'));
  cpSync(join(ROOT, 'proxa-extension'), EXT, { recursive: true });
  ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
    executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 },
    env: { ...process.env, PROXA_UPDATE_BASE: 'http://127.0.0.1:8099/releases' },
    args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
  });
  ctx.setDefaultTimeout(30000);
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const status = () => sw.evaluate(() => new Promise(res => chrome.runtime.sendNativeMessage('com.proxa.connector', { op: 'status', payload: {} }, r => res(r || { error: chrome.runtime.lastError?.message }))));
  const t0 = Date.now();
  const st1 = await status();
  expect(`the first start answers at once as ${CUR}: the check does not delay it`, st1?.ok && st1.data.connector === CUR, { ok: st1?.ok, connector: st1?.data?.connector, error: st1?.error });
  log(`  first answer in ${Date.now() - t0} ms`);

  const swapped = await until('swap', () => existsSync(INSTALLED) && sha(INSTALLED) === sha(programs[NEXT]) && record()?.result === `updated ${NEXT}`);
  expect(`a hidden copy found ${NEXT}, checked it and swapped it in, with no click`, !!swapped, { record: record(), files: readdirSync(DIR) });
  expect('it read latest.json, then that version\'s own program', hits.join(' ') === `/releases/latest/download/latest.json /releases/download/connector-v${NEXT}/ProxaConnector.exe`, hits);
  expect('no update file is left half written', !existsSync(`${INSTALLED}.new`) && !existsSync(join(DIR, 'update.lock')), readdirSync(DIR));

  const st2 = await status();
  expect(`the next start is ${NEXT}`, st2?.ok && st2.data.connector === NEXT, { ok: st2?.ok, connector: st2?.data?.connector, error: st2?.error });
  await sleep(1500);
  expect('and it does not check again within 6 hours', hits.length === 2, hits);
  expect('the started connector put the Web Store extension back in its manifest, keeping its path (C17e)', origins().includes(STORE) && origins().length === 2 && JSON.parse(readFileSync(MANIFEST, 'utf8')).path === INSTALLED, origins());
  const cleaned = await until('cleanup', async () => { await status(); return !readdirSync(DIR).some(f => f.includes('.old')); }, 20000);
  expect('the old program it moved aside is removed once nothing runs it', !!cleaned, readdirSync(DIR));

  // ---- The app: nothing to do ----
  const app = await ctx.newPage();
  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="agent"]');
  await app.evaluate(() => { location.hash = '#/profile/models'; });
  await app.waitForSelector('.md[data-p="claude"]');
  await app.waitForFunction(() => !/Waiting for the connector/.test(document.querySelector('.md[data-p="claude"]')?.innerText || ''));
  expect('Profile, Models has no setup or update card: there is nothing to do', !(await app.locator('.md-setup').count()), '');
  expect('the Models page shows no email', !/[\w.+-]+@[\w-]+\.[\w.]+/.test(await app.locator('#pbody').innerText()), '');
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await app.waitForTimeout(400);
  await app.screenshot({ path: join(HERE, 'e2e-90-models-after-self-update.png') });

  // ---- A release signed with another key is refused ----
  latest = release(LATER, programs[NEXT], other.privateKey);
  const before = sha(INSTALLED), n = hits.length;
  writeFileSync(join(DIR, 'update.json'), JSON.stringify({ checked: new Date(Date.now() - 7 * 3600e3).toISOString(), result: 'current' })); // shim 4
  await status();
  const refused = await until('refused', () => record()?.result === 'refused');
  expect('a later release signed with another key is refused', !!refused, record());
  expect('without downloading its program, and the installed one is unchanged', hits.slice(n).join(' ') === '/releases/latest/download/latest.json' && sha(INSTALLED) === before, hits.slice(n));
  const st3 = await status();
  expect(`the connector still answers as ${NEXT}`, st3?.ok && st3.data.connector === NEXT, st3?.data?.connector);
  const logLines = readFileSync(join(process.env.USERPROFILE, '.proxa-connector.log'), 'utf8').trim().split('\n').filter(l => / update /.test(l)).slice(-2);
  log('connector log:\n' + logLines.map(l => `  | ${redact(l)}`).join('\n'));
  expect('each outcome is one line in the connector log', logLines.join('\n').includes(`update ${CUR}: updated to ${NEXT}`) && logLines.join('\n').includes(`update ${NEXT}: refused (The release signature is not valid)`), logLines);

  // ---- C18f: a correctly signed release that does not start is put back, and never tried again ----
  latest = release(LATER, programs.broken); assets[`/releases/download/connector-v${LATER}/ProxaConnector.exe`] = programs.broken;
  const n2 = hits.length;
  writeFileSync(join(DIR, 'update.json'), JSON.stringify({ checked: new Date(Date.now() - 7 * 3600e3).toISOString(), result: 'current' })); // shim 4
  await status();
  const rolled = await until('rolled back', () => record()?.result === 'rolled-back', 60000);
  expect(`a signed ${LATER} that fails its self-test is rolled back`, !!rolled, record());
  expect(`the installed program is ${NEXT} again, and ${LATER} is recorded as bad`, sha(INSTALLED) === before && (record()?.bad || []).includes(LATER), { bad: record()?.bad, files: readdirSync(DIR) });
  const st4 = await status();
  expect(`the connector still answers as ${NEXT}`, st4?.ok && st4.data.connector === NEXT, st4?.data?.connector);
  const r0 = record();
  writeFileSync(join(DIR, 'update.json'), JSON.stringify({ ...r0, checked: new Date(Date.now() - 7 * 3600e3).toISOString() })); // shim 4
  const n3 = hits.length;
  await status();
  const skipped = await until('skipped', () => record()?.result === 'skipped', 30000);
  expect(`the next check skips ${LATER} without downloading it`, !!skipped && hits.slice(n3).join(' ') === '/releases/latest/download/latest.json', { record: record(), hits: hits.slice(n3) });
  expect('the broken program was downloaded exactly once', hits.slice(n2).filter(h => h.includes(`connector-v${LATER}`)).length === 1, hits.slice(n2));

  const errs = [];
  app.on('pageerror', e => errs.push(e.message));
  await app.reload(); await app.waitForTimeout(800);
  expect('no page errors', errs.length === 0, errs);
  await ctx.close(); ctx = null;

  const un = execFileSync(INSTALLED, ['--uninstall'], { env, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 60000 });
  expect('the updated program still uninstalls', /removed/.test(un), un);
} finally {
  if (ctx) await ctx.close().catch(() => {});
  server.close();
  for (const k of KEYS) {
    if (saved[k] === null) { try { execFileSync('reg', ['delete', k, '/f'], { stdio: 'ignore' }); } catch {} }
    else execFileSync('reg', ['add', k, '/ve', '/t', 'REG_SZ', '/d', saved[k], '/f'], { stdio: 'ignore' });
  }
  log(`browser keys restored: ${KEYS.every(k => readKey(k) === saved[k]) ? 'yes, exactly as before' : 'NO'}`);
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exit(failures ? 1 : 0);
