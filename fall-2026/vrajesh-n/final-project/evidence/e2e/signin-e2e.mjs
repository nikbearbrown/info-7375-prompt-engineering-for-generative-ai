// C16 E2E: sign in to a model from Proxa. The real app, the real unpacked extension and the real Proxa Connector
// (this repo's host.js) in Chromium. Flow: local test sign-in -> Profile, Models: Claude installed, not signed in ->
// the side panel's Sign in opens Profile, Models -> Connect a model adds ChatGPT and opens the Proxa sign-in tab
// (an extension page): OpenAI's link and the one-time code, Copy, Open sign-in page; the app page holds neither and
// cannot ask for them -> the tool finishes -> the tab closes, ChatGPT Ready -> a signed-in tool cannot be signed in
// again -> Sign in with Claude: Anthropic's full link and a paste field -> leave the app page and come back ->
// a wrong code fails with the tool's words -> closing the tab, and Cancel, stop the tool -> a good code -> Ready.
//
// Test shims, all outside the code under test:
// 1. Chromium finds native hosts under HKCU\Software\Chromium. For this run that key points at this repo's connector;
//    its old value is put back at the end. Google Chrome's own key is not touched.
// 2. Stand-ins for Claude Code and Codex CLI (PROXA_CLAUDE_PATH, PROXA_CODEX_PATH) print what the real tools printed
//    on 2026-12-20 (with a made-up code), hand their browser link to BROWSER as Claude Code does, and finish when the
//    script "approves" them: the step a person takes on OpenAI's or Anthropic's own page, which this test cannot take
//    with a real account. The real tools were checked through the connector separately (log: 47-signin-real-tools.txt).
// 3. OpenAI's and Anthropic's sign-in pages are answered by a stub page, so Open sign-in page is checked without
//    leaving this computer.
// 4. The side panel page is opened as a tab (automation has no real side panel).
// Screenshots never show an email: the test account has none, and the stand-ins report none.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/signin-e2e.mjs
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const EXT = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const HOST_JS = fileURLToPath(new URL('../../proxa-connector/host.js', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const CODE = 'QX7P-4KD2M';
const FULL = 'https://claude.com/cai/oauth/authorize?code=true&client_id=e2e&response_type=code&redirect_uri=http%3A%2F%2Flocalhost%3A51234%2Fcallback&state=e2e';

// Shim 1.
const KEY = 'HKCU\\Software\\Chromium\\NativeMessagingHosts\\com.proxa.connector';
let oldHost = null;
try { oldHost = (execFileSync('reg', ['query', KEY, '/ve'], { encoding: 'utf8' }).match(/REG_SZ\s+(.+)/) || [])[1]?.trim() || null; } catch { /* none */ }
const DIR = mkdtempSync(join(tmpdir(), 'proxa-signin-e2e-'));
writeFileSync(join(DIR, 'host.bat'), `@echo off\r\n"${process.execPath}" "${HOST_JS}" %*\r\n`);
writeFileSync(join(DIR, 'com.proxa.connector.json'), JSON.stringify({ name: 'com.proxa.connector', description: 'Proxa Connector (E2E)', path: join(DIR, 'host.bat'), type: 'stdio',
  allowed_origins: [`chrome-extension://${JSON.parse(readFileSync(fileURLToPath(new URL('../../proxa-connector/extension-id.json', import.meta.url)), 'utf8')).id}/`] }));
execFileSync('reg', ['add', KEY, '/ve', '/t', 'REG_SZ', '/d', join(DIR, 'com.proxa.connector.json'), '/f']);

// Shim 2: one script plays both tools; a file per tool says it is signed in.
const flag = n => join(DIR, n);
writeFileSync(join(DIR, 'tool.js'), `const fs = require('fs'), path = require('path'), { spawnSync } = require('child_process');
const dir = ${JSON.stringify(DIR)}, [tool, ...args] = process.argv.slice(2), a = args.join(' ');
const has = n => fs.existsSync(path.join(dir, n));
const until = (n, then) => { const t = setInterval(() => { if (has(n)) { clearInterval(t); then(); } }, 100); };
if (tool === 'codex' && a === 'login status') { if (has('codex-in')) { console.log('Logged in using ChatGPT'); process.exit(0); } console.log('Not logged in'); process.exit(1); }
if (tool === 'codex' && a === 'login --device-auth') {
  fs.writeFileSync(path.join(dir, 'codex.pid'), String(process.pid));
  process.stdout.write('\\nWelcome to Codex [v\\x1b[90m0.167.0\\x1b[0m]\\n\\nFollow these steps to sign in with ChatGPT using device code authorization:\\n\\n1. Open this link in your browser and sign in to your account\\n   \\x1b[94mhttps://auth.openai.com/codex/device\\x1b[0m\\n\\n2. Enter this one-time code \\x1b[90m(expires in 15 minutes)\\x1b[0m\\n   \\x1b[94m${CODE}\\x1b[0m\\n\\n');
  until('codex-approve', () => { fs.writeFileSync(path.join(dir, 'codex-in'), ''); console.log('Successfully logged in'); process.exit(0); });
} else if (tool === 'claude' && a === 'auth status') { console.log(JSON.stringify({ loggedIn: has('claude-in'), subscriptionType: has('claude-in') ? 'pro' : '' })); process.exit(0); }
else if (tool === 'claude' && a === 'auth login') {
  fs.writeFileSync(path.join(dir, 'claude.pid'), String(process.pid));
  spawnSync('"' + process.env.BROWSER + '" "${FULL}"', { shell: true, stdio: 'ignore' });
  process.stdout.write("Opening browser to sign in\\u2026\\nIf the browser didn't open, visit:\\nhttps://claude.ai/oauth/authorize?z-e2e\\nPaste code here if prompted > ");
  const done = () => { fs.writeFileSync(path.join(dir, 'claude-in'), ''); console.log('Login successful.'); process.exit(0); };
  process.stdin.once('data', d => { if (String(d).trim() === 'GOOD#state') return done(); console.log("Couldn't log in: That code wasn't accepted. It may be incomplete, expired, already used, or from an earlier sign-in attempt."); process.exit(1); });
} else { console.error('stand-in: not used in this test: ' + a); process.exit(1); }
`);
for (const t of ['codex', 'claude']) writeFileSync(join(DIR, `${t}.cmd`), `@echo off\r\n"${process.execPath}" "%~dp0tool.js" ${t} %*\r\n`);
const alive = pid => { try { process.kill(pid, 0); return true; } catch { return false; } };

const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 },
  env: { ...process.env, PROXA_CLAUDE_PATH: join(DIR, 'claude.cmd'), PROXA_CODEX_PATH: join(DIR, 'codex.cmd') },
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
ctx.setDefaultTimeout(20000);
await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: 'http://localhost:8080' });
const stub = name => r => r.fulfill({ contentType: 'text/html', body: `<!doctype html><title>${name} sign-in (stub)</title><p>${name} sign-in page, answered by the test.` });
await ctx.route('https://auth.openai.com/**', stub('OpenAI'));   // shim 3
await ctx.route('https://claude.com/**', stub('Anthropic'));
const log = (...x) => console.log(...x);
const flat = t => t.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];
const shot = (p, name, o = {}) => p.screenshot({ path: join(HERE, name), ...o });
const noToasts = p => p.evaluate(() => document.querySelector('.toasts')?.remove());
const card = (p, m) => p.locator(`.md[data-p="${m}"]`);
const cardText = async (p, m) => flat(await card(p, m).innerText());
const waitCard = (p, m, re, timeout = 15000) => p.waitForFunction(([m, src]) => new RegExp(src).test(document.querySelector(`.md[data-p="${m}"]`)?.innerText || ''), [m, re.source], { timeout });

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  log('extension', await sw.evaluate(() => chrome.runtime.getManifest().version));
  const isSignTab = pg => pg.url().startsWith(`chrome-extension://${extId}/signin.html`);
  const nextTab = () => ctx.waitForEvent('page', { predicate: isSignTab });

  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(`app: ${e.message}`));
  app.on('console', m => m.type() === 'error' && !/Failed to load resource|GSI_LOGGER]: The given origin is not allowed/.test(m.text()) && errors.push(`app: ${m.text()}`));
  const watchTab = pg => { pg.on('pageerror', e => errors.push(`sign-in tab: ${e.message}`)); pg.on('console', m => m.type() === 'error' && errors.push(`sign-in tab: ${m.text()}`)); return pg; };
  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="agent"]');
  // A master from the sample (Replay model), so the app syncs and the side panel knows where the app is.
  await app.evaluate(() => { location.hash = '#/profile/master'; });
  await app.waitForSelector('#m-sample');
  await app.click('#m-sample'); await app.click('#m-read');
  await app.waitForSelector('#e-ok', { timeout: 30000 });
  await app.click('#e-ok');
  await app.waitForSelector('#m-edit');
  await app.evaluate(() => { location.hash = '#/profile/models'; });
  await app.waitForSelector('.md[data-p="claude"] [data-signin="claude"]', { timeout: 30000 });
  const c0 = await cardText(app, 'claude');
  expect('Claude: installed, not signed in, with Sign in with Claude', /Installed, not signed in/.test(c0) && /Sign in with Claude/.test(c0), c0);
  expect('the card says the sign-in is Anthropic\'s own page and keeps the terminal line as a fallback', /Opens Anthropic's own sign-in page\. Proxa never sees your password\. Or run claude auth login in a terminal\./.test(c0), c0);

  // ---- The side panel's Sign in opens Profile, Models (C16c) ----
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);   // shim 4
  await panel.waitForSelector('[data-login="claude"]');
  expect('the side panel offers Sign in with Claude', /Sign in with Claude/.test(await panel.locator('[data-login="claude"]').innerText()), '');
  const [opened] = await Promise.all([ctx.waitForEvent('page'), panel.click('[data-login="claude"]')]);
  await opened.waitForLoadState();
  expect('and it opens Profile, Models in the app', opened.url() === `${APP}#/profile/models`, opened.url());
  await opened.close(); await panel.close();

  // ---- ChatGPT: Connect a model opens the Proxa sign-in tab with the link and the code (C16b, C16c) ----
  await app.bringToFront();
  await app.click('#md-add');
  const [tab1] = await Promise.all([nextTab(), app.click('[data-add="codex"]')]);
  watchTab(tab1);
  await tab1.waitForSelector('#si-code');
  const t1 = flat(await tab1.locator('main').innerText());
  expect('connecting ChatGPT opens the Proxa sign-in tab: OpenAI\'s page and the code', /Sign in with ChatGPT/.test(t1) && /1 Open OpenAI's sign-in page/.test(t1) && /2 Enter this code there/.test(t1) && t1.includes(CODE), t1);
  expect('the tab says the web page never sees the link or the code', /the Proxa web page never sees them/.test(t1), t1);
  expect('Open sign-in page is OpenAI\'s own device page', (await tab1.locator('#si-open').getAttribute('href')) === 'https://auth.openai.com/codex/device', '');
  await tab1.click('#si-copy');
  await tab1.waitForSelector('#si-copy:text("Copied")');
  await app.bringToFront();   // read back from the app page, which may read the clipboard in this test
  expect('Copy puts the code on the clipboard', (await app.evaluate(() => navigator.clipboard.readText())) === CODE, '');
  await tab1.bringToFront();
  const [auth] = await Promise.all([ctx.waitForEvent('page'), tab1.click('#si-open')]);
  await auth.waitForLoadState();
  expect('it opens OpenAI\'s page in a new tab', auth.url() === 'https://auth.openai.com/codex/device', auth.url());
  await auth.close();
  // The security property itself: the app page has neither the code nor the link, and cannot ask for them.
  await app.waitForSelector('.md[data-p="codex"] .md-sign');
  const appHtml = await app.content();
  expect('the app card waits for the Proxa tab', /Finish signing in in the Proxa tab that opened/.test(await cardText(app, 'codex')), await cardText(app, 'codex'));
  expect('the app page holds neither the code nor the sign-in link', !appHtml.includes(CODE) && !appHtml.includes('auth.openai.com'), '');
  const asPage = (op, payload) => app.evaluate(([op, payload]) => new Promise(res => {
    const id = `t${Math.random()}`;
    addEventListener('message', function on(e) { if (e.data?.proxa === 'ext-res' && e.data.id === id) { removeEventListener('message', on); res(e.data); } });
    postMessage({ proxa: 'ext-req', id, op, payload }, location.origin);
  }), [op, payload]);
  const full = await asPage('signin', { action: 'state' });
  expect('a page asking for the full sign-in (link and code) is refused', full.ok === false, full);
  const seen = await asPage('signinPage', { action: 'state' });
  expect('what a page may read: only the tool and how far it got', seen.ok && JSON.stringify(Object.keys(seen.data).sort()) === '["error","provider","state"]' && !JSON.stringify(seen.data).includes(CODE), seen);
  const codeTry = await asPage('signinPage', { action: 'code', provider: 'claude', code: 'GOOD#state' });
  expect('and a page cannot pass a code to the tool', codeTry.ok === false && /Unknown action/.test(codeTry.error), codeTry);
  await tab1.bringToFront(); await tab1.waitForTimeout(300);
  await shot(tab1, 'e2e-82-signin-chatgpt.png');
  await tab1.setViewportSize({ width: 390, height: 760 }); await tab1.waitForTimeout(300);
  await shot(tab1, 'e2e-83-signin-chatgpt-mobile.png');
  await tab1.setViewportSize({ width: 1360, height: 860 });
  await app.bringToFront(); await noToasts(app); await app.waitForTimeout(300);
  await card(app, 'codex').scrollIntoViewIfNeeded();
  await shot(app, 'e2e-87-signin-app-waiting.png');
  writeFileSync(flag('codex-approve'), '');   // shim 2: the person finished on OpenAI's page
  await tab1.waitForSelector('text=Signed in to Codex CLI');
  expect('the tab says it is signed in', true, '');
  await tab1.waitForEvent('close', { timeout: 8000 });
  expect('then closes by itself', tab1.isClosed(), '');
  await waitCard(app, 'codex', /Ready, ChatGPT plan/);
  expect('ChatGPT is Ready in the app without a reload', /Ready, ChatGPT plan/.test(await cardText(app, 'codex')), await cardText(app, 'codex'));

  // ---- A tool that is already signed in cannot be signed in again (no page can swap the account) ----
  const [tab2] = await Promise.all([nextTab(), asPage('signinPage', { action: 'open', provider: 'codex' })]);
  watchTab(tab2);
  await tab2.waitForSelector('text=The sign-in did not finish');
  expect('opening a sign-in for signed-in ChatGPT is refused: sign out in a terminal first', /Codex CLI is already signed in/.test(await tab2.locator('main').innerText()), await tab2.locator('main').innerText());
  await tab2.close();

  // ---- Claude: the full link; leave the app page and come back ----
  await app.bringToFront();
  const [tab3] = await Promise.all([nextTab(), app.click('[data-signin="claude"]')]);
  watchTab(tab3);
  await tab3.waitForSelector('#si-paste');
  const t3 = flat(await tab3.locator('main').innerText());
  expect('Claude: sign in on Anthropic\'s page, and a field for a code if the page shows one', /1 Sign in on Anthropic's page/.test(t3) && /This tab notices when you are done/.test(t3) && /2 The page shows a code instead\?/.test(t3), t3);
  expect('the link is the full one Claude handed its browser (it finishes on this computer)', (await tab3.locator('#si-open').getAttribute('href')) === FULL, '');
  await tab3.waitForTimeout(300); await shot(tab3, 'e2e-84-signin-claude.png');
  await app.bringToFront();
  await app.evaluate(() => { location.hash = '#/home'; });
  await app.waitForTimeout(1200);
  await app.evaluate(() => { location.hash = '#/profile/models'; });
  await app.waitForSelector('.md[data-p="claude"] .md-sign');
  expect('leaving Profile, Models and coming back shows the same sign-in, still waiting', /Finish signing in in the Proxa tab/.test(await cardText(app, 'claude')), await cardText(app, 'claude'));

  // ---- A wrong code fails with the tool's words, in the tab and on the card ----
  await tab3.bringToFront();
  await tab3.fill('#si-paste input', 'WRONG');
  await tab3.click('#si-paste button');
  await tab3.waitForSelector('text=The sign-in did not finish');
  const t4 = flat(await tab3.locator('main').innerText());
  expect('a wrong code: the tab says why, in Claude\'s own words, and offers Try again', /That code wasn't accepted/.test(t4) && !/Paste code|https/.test(t4) && /Try again/.test(t4), t4);
  await tab3.waitForTimeout(300); await shot(tab3, 'e2e-85-signin-failed.png');
  await waitCard(app, 'claude', /Try again/);
  expect('and the app card says the same', /That code wasn't accepted/.test(await cardText(app, 'claude')), await cardText(app, 'claude'));

  // ---- Closing the tab, or Cancel, stops the tool ----
  await tab3.click('#si-again');
  await tab3.waitForSelector('#si-paste');
  let pid = Number(readFileSync(flag('claude.pid'), 'utf8'));
  await tab3.close();
  await waitCard(app, 'claude', /Sign in with Claude/);
  await app.waitForTimeout(600);
  expect('closing the sign-in tab cancels it, and the tool is stopped', !alive(pid), { alive: alive(pid) });
  const [tab4] = await Promise.all([nextTab(), app.click('[data-signin="claude"]')]);
  watchTab(tab4);
  await tab4.waitForSelector('#si-x');
  pid = Number(readFileSync(flag('claude.pid'), 'utf8'));
  await Promise.all([tab4.waitForEvent('close', { timeout: 8000 }), tab4.click('#si-x', { noWaitAfter: true })]);
  await waitCard(app, 'claude', /Sign in with Claude/);
  await app.waitForTimeout(600);
  expect('Cancel closes the tab, stops the tool, and the card offers Sign in again', !alive(pid), { alive: alive(pid) });

  // ---- A good code: Ready ----
  const [tab5] = await Promise.all([nextTab(), app.click('[data-signin="claude"]')]);
  watchTab(tab5);
  await tab5.waitForSelector('#si-paste');
  await tab5.fill('#si-paste input', '  GOOD#state ');
  await tab5.click('#si-paste button');
  await tab5.waitForEvent('close', { timeout: 10000 });
  await waitCard(app, 'claude', /Ready, pro plan/);
  expect('a good code: the tab closes and Claude is Ready without a reload', /Ready, pro plan/.test(await cardText(app, 'claude')), await cardText(app, 'claude'));
  expect('the app tab is in front again', await app.evaluate(() => document.visibilityState === 'visible'), '');
  expect('nothing to sign in to is left on either card', !(await app.locator('[data-signin], .md-sign').count()), '');
  expect('the Models page shows no email', !/[\w.+-]+@[\w-]+\.[\w.]+/.test(await app.locator('#pbody').innerText()), '');
  await noToasts(app); await app.waitForTimeout(300);
  await shot(app, 'e2e-86-signin-both-ready.png');

  expect('no sign-in process is left running', !alive(Number(readFileSync(flag('codex.pid'), 'utf8'))) && !alive(Number(readFileSync(flag('claude.pid'), 'utf8'))), '');
  expect('no console or page errors', errors.length === 0, errors);
} catch (e) {
  failures++; log('FAIL', e.message);
} finally {
  await ctx.close();
  if (oldHost) execFileSync('reg', ['add', KEY, '/ve', '/t', 'REG_SZ', '/d', oldHost, '/f']);
  else execFileSync('reg', ['delete', KEY, '/f']);
  log(`Chromium connector key restored: ${oldHost ? 'old value' : 'removed, as before'}`);
  log(existsSync(flag('codex-in')) && existsSync(flag('claude-in')) ? 'both stand-ins signed in' : 'a stand-in did not sign in');
  log(failures ? `${failures} FAILED` : 'ALL PASSED');
  process.exit(failures ? 1 : 0);
}
