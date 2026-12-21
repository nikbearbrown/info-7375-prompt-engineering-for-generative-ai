// C13 E2E: any local model, one account, one session. The real app, the real unpacked extension and the real Proxa
// Connector in Chromium, calling the model tools installed on this computer: Codex CLI signed in for real, and a
// stand-in for Claude Code that fails every call (shim 5), which is what makes the backup answer.
// Flow: local test sign-in -> Profile, Models: Claude found and default, + Connect a model adds ChatGPT (backup) and
// shows Gemini as Coming soon -> the side panel shows the same account and models -> real models on -> Create resume:
// Claude fails, ChatGPT answers, the session says so -> approve -> Apply with autofill opens the form -> side panel
// Fill, Draft answers (real models again), "I submitted it" -> the app appends those to the same session and moves it
// to Applied -> sign out clears the side panel.
//
// Test shims, all outside the code under test:
// 1. The extension is copied to a temp folder with https://*/* as a host permission: it stands in for the user
//    accepting Chrome's permission prompt, which automation cannot click.
// 2. The side panel page is opened as a tab (automation has no real side panel); its "active tab" is the form tab.
// 3. Chromium (not Chrome) finds native hosts under HKCU\Software\Chromium. For this run that key points at this repo's
//    connector; its old value is put back at the end. Google Chrome's own key is not touched.
// 4. Headless Chromium counts every page as visible and focused, so coming back to the app tab is the event Chrome
//    fires then (visibilitychange), dispatched on the app page.
// 5. Controlled failure: PROXA_CLAUDE_PATH points the connector at a stand-in that says it is signed in (so Models
//    shows Claude Ready) but fails every call, as an outage would. The real Claude Code is not run.
// Screenshots never show an email: the Models page and the side panel show plans only, and the test account has none.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/models-e2e.mjs
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const HOST_JS = fileURLToPath(new URL('../../proxa-connector/host.js', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const FORM = readFileSync(join(HERE, 'c7-form.html'), 'utf8').replaceAll('Acme', 'Acme Labs');
const now = Date.now(), H = 3600e3;
const LEVER = [{ id: 'l1', text: 'Software Engineer, New Grad', categories: { location: 'Boston, MA' }, hostedUrl: 'https://jobs.lever.co/acme-labs/l1', createdAt: now - 5 * H,
  descriptionPlain: 'You will build Python and FastAPI services with a React front end in TypeScript, on PostgreSQL and AWS. You write tests and review code with the team.', lists: [] }];

// Shim 3: the connector for Chromium only, restored afterwards.
const KEY = 'HKCU\\Software\\Chromium\\NativeMessagingHosts\\com.proxa.connector';
let oldHost = null;
try { oldHost = (execFileSync('reg', ['query', KEY, '/ve'], { encoding: 'utf8' }).match(/REG_SZ\s+(.+)/) || [])[1]?.trim() || null; } catch { /* none */ }
const HOSTDIR = mkdtempSync(join(tmpdir(), 'proxa-host-'));
writeFileSync(join(HOSTDIR, 'host.bat'), `@echo off\r\n"${process.execPath}" "${HOST_JS}" %*\r\n`);
writeFileSync(join(HOSTDIR, 'com.proxa.connector.json'), JSON.stringify({ name: 'com.proxa.connector', description: 'Proxa Connector (E2E)', path: join(HOSTDIR, 'host.bat'), type: 'stdio',
  allowed_origins: [`chrome-extension://${JSON.parse(readFileSync(fileURLToPath(new URL('../../proxa-connector/extension-id.json', import.meta.url)), 'utf8')).id}/`] }));
execFileSync('reg', ['add', KEY, '/ve', '/t', 'REG_SZ', '/d', join(HOSTDIR, 'com.proxa.connector.json'), '/f']);
// Shim 5.
const FAKE_CLAUDE = join(HOSTDIR, 'claude.cmd');
writeFileSync(FAKE_CLAUDE, ['@echo off', 'if "%~1"=="auth" goto status', 'echo Simulated outage for this test 1>&2', 'exit /b 1', ':status',
  'echo {"loggedIn":true,"subscriptionType":"test"}', 'exit /b 0', ''].join('\r\n'));

const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-'));
cpSync(SRC, EXT, { recursive: true });
const manifest = JSON.parse(readFileSync(join(EXT, 'manifest.json'), 'utf8'));
manifest.host_permissions = ['https://*/*'];   // shim 1
writeFileSync(join(EXT, 'manifest.json'), JSON.stringify(manifest, null, 2));

const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 }, env: { ...process.env, PROXA_CLAUDE_PATH: FAKE_CLAUDE },
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
ctx.setDefaultTimeout(20000);
const json = body => r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(body), headers: { 'access-control-allow-origin': '*' } });
await ctx.route('https://api.lever.co/**', json(LEVER));
await ctx.route('https://api.ashbyhq.com/**', json({ jobs: [] }));
await ctx.route('https://jobs.lever.co/**', r => r.fulfill({ contentType: 'text/html', body: FORM }));
const log = (...a) => console.log(...a);
const flat = s => s.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];
const settle = p => p.waitForTimeout(450);
const shot = (p, name, o = {}) => p.screenshot({ path: join(HERE, name), ...o });
const noEmail = t => !/[\w.+-]+@[\w-]+\.[\w.]+/.test(t);

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  log('extension', await sw.evaluate(() => chrome.runtime.getManifest().version));

  // ---- App: test sign-in, master from the sample (Replay model) ----
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(`app: ${e.message}`));
  // Google's sign-in script logs this when http://localhost:8080 is not an authorized origin of the client ID:
  // Google Cloud setup, not the app. The test signs in with the local test account.
  app.on('console', m => m.type() === 'error' && !/Failed to load resource|GSI_LOGGER]: The given origin is not allowed/.test(m.text()) && errors.push(`app: ${m.text()}`));
  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="agent"]');
  await app.evaluate(() => { location.hash = '#/profile/master'; });
  await app.waitForSelector('#m-sample');
  await app.click('#m-sample'); await app.click('#m-read');
  await app.waitForSelector('#e-ok', { timeout: 30000 });
  await app.click('#e-ok');
  await app.waitForSelector('#m-edit');

  // ---- Profile, Models: real status from the connector ----
  await app.evaluate(() => { location.hash = '#/profile/models'; });
  await app.waitForSelector('.md[data-p="claude"]', { timeout: 30000 });
  const claudeCard = flat(await app.locator('.md[data-p="claude"]').innerText());
  expect('Claude is the default and Ready through Claude Code on this computer', /Default/.test(claudeCard) && /Ready/.test(claudeCard) && /Claude Code/.test(claudeCard), claudeCard);
  expect('the Claude card states its lock: every tool off', /every tool turned off/.test(claudeCard), claudeCard);
  await app.click('#md-add');
  await app.waitForSelector('.md-pick');
  const pick = flat(await app.locator('.md-pick').innerText());
  expect('Connect a model offers ChatGPT (found here) and lists Gemini as Coming soon', /ChatGPT Codex CLI · OpenAI Found on this computer/.test(pick) && /Gemini Gemini CLI · Google Coming soon/.test(pick), pick);
  expect('Gemini cannot be picked', await app.locator('[data-soon="gemini"]').isDisabled() && !(await app.locator('[data-add="gemini"]').count()), '');
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await settle(app); await shot(app, 'e2e-60-models-connect.png');
  await app.click('[data-add="codex"]');
  await app.waitForSelector('.md[data-p="codex"]');
  const codexCard = flat(await app.locator('.md[data-p="codex"]').innerText());
  expect('ChatGPT becomes the backup, Ready on the ChatGPT plan', /Backup/.test(codexCard) && /Ready, ChatGPT plan/.test(codexCard), codexCard);
  expect('the Codex card states its lock and its limit honestly', /turns off each one that acts/.test(codexCard) && /later Codex version/.test(codexCard), codexCard);
  const order = await app.locator('.md-grid .md').evaluateAll(els => els.map(e => e.dataset.p));
  expect('Claude default, ChatGPT backup, in that order', JSON.stringify(order) === '["claude","codex"]', order);
  expect('with every tool connected, Connect a model is gone', !(await app.locator('#md-add').count()), '');
  await app.click('#md-replay');
  await app.waitForFunction(() => /uses the real models below/.test(document.querySelector('.md-test')?.innerText || ''));
  const conn = flat(await app.locator('#conn').innerText());
  expect('the sidebar names the default and the backup', /Claude/.test(conn) && /Default, backup ChatGPT/.test(conn), conn);
  expect('no test mode bar once real models are on', !(await app.locator('#demobar').innerText()).trim(), await app.locator('#demobar').innerText());
  const modelsText = await app.locator('#pbody').innerText();
  expect('the Models page shows no email', noEmail(modelsText), '');
  await settle(app); await app.evaluate(() => document.querySelector('.toasts')?.remove()); await shot(app, 'e2e-61-models.png');

  // ---- The side panel: the same account and models (C13c) ----
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  panel.on('pageerror', e => errors.push(`panel: ${e.message}`));
  panel.on('console', m => m.type() === 'error' && errors.push(`panel: ${m.text()}`));
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.evaluate(() => {   // shim 2
    const query = chrome.tabs.query.bind(chrome.tabs);
    chrome.tabs.query = () => query({ url: 'https://jobs.lever.co/*' });
  });
  await panel.waitForFunction(() => /Default/.test(document.getElementById('ac').innerText), null, { timeout: 30000 });
  const acct = flat(await panel.locator('#acct').innerText());
  expect('the side panel shows the app\'s account', /Test User/.test(acct) && /Local test account/.test(acct), acct);
  expect('and the app\'s models with their status', /Claude Claude Code Default Ready, test plan/.test(acct) && /ChatGPT Codex CLI Backup Ready, ChatGPT plan/.test(acct) && !/Gemini/.test(acct), acct);
  expect('the side panel has no API key and no model picker', !(await panel.locator('#k, #ccm, #c-key').count()), '');
  expect('the side panel shows no email', noEmail(acct), acct);
  await settle(panel); await panel.locator('#acct').screenshot({ path: join(HERE, 'e2e-62-sidepanel-account.png') });

  // ---- Create resume with the real models: Claude fails, ChatGPT answers (C13b) ----
  // The company career pages searched are a background setting: Profile, Settings, Job search (C14c).
  await app.evaluate(() => { location.hash = '#/profile/settings'; });
  await app.click('.s-adv summary');
  await app.fill('#c-boards', 'lever:acme-labs');
  await app.locator('#c-boards').dispatchEvent('change', { bubbles: true });
  await app.waitForTimeout(300);
  await app.click('.nav[data-n="jobs"]');
  await app.click('#fd-go');
  await app.waitForSelector('.fd-row', { timeout: 30000 });
  const t0 = Date.now();
  await app.locator('.fd-row').nth(0).locator('[data-create]').click();
  await app.waitForURL(/#\/agent\/lv%3A/);
  await app.waitForFunction(() => /Resume ready for your review|still fails the check|Stopped:/.test(document.querySelector('.lg')?.innerText || ''), null, { timeout: 600000 });
  log(`model run took ${Math.round((Date.now() - t0) / 1000)} s`);
  await app.click('.tabs [data-t="log"]');
  const steps = flat(await app.locator('.lg').first().innerText());
  log('log:', steps.slice(0, 700));
  expect('the session asks the default model by name', /Asked your default model \(Claude\) to write the resume/.test(steps), steps);
  expect('the default\'s failure is recorded with its reason', /Claude failed \(Simulated outage for this test\), so the same request went to your backup/.test(steps), steps);
  expect('the backup\'s answer is recorded as ChatGPT\'s', /ChatGPT answered \([\d,]+ characters\)/.test(steps), steps);
  const ready = /Resume ready for your review/.test(steps);
  expect('the real resume passes the truthfulness check (or the session says why not)', ready || /still fails the check/.test(steps), steps);
  await app.locator('.lg').first().getByText(/so the same request went to your backup/).scrollIntoViewIfNeeded();
  await settle(app); await shot(app, 'e2e-63-agent-fallback.png');

  // If the real resume failed the check, the autofill part uses a Replay resume for a second try.
  if (!ready) {
    log('the real resume failed the check; trying again with the Replay model for the autofill part');
    await app.evaluate(async () => { const db = await import('/js/db.js'); await db.kvSet('settings', { ...(await db.getSettings()), provider: 'replay' }); });
    await app.reload(); await app.waitForSelector('#d-create');
    await app.click('#d-create');
    await app.waitForSelector('#d-approve:not([disabled])', { timeout: 60000 });
  }
  const resumeBy = flat(await app.locator('.detail').innerText());
  expect('the resume says which model wrote it', ready ? /Written by ChatGPT \(Codex CLI\)/.test(resumeBy) : /Replay model/.test(resumeBy), resumeBy.slice(0, 300));

  // ---- Approve, Apply with autofill: the handoff carries this session (C13d) ----
  await app.click('#d-approve');
  await app.waitForSelector('#d-fill:not([disabled])');
  const sessionId = await app.evaluate(async () => (await (await import('/js/db.js')).jobGet('lv:acme-labs:l1')).sessions.at(-1).id);
  const [form] = await Promise.all([ctx.waitForEvent('page'), app.click('#d-fill')]);
  await form.waitForLoadState();
  expect('Apply with autofill opens the application form', form.url() === 'https://jobs.lever.co/acme-labs/l1/apply', form.url());
  const staged = await sw.evaluate(() => chrome.storage.local.get('fills').then(r => r.fills));
  expect('the extension holds the approval with the same session id', staged['lv:acme-labs:l1']?.sessionId === sessionId, staged['lv:acme-labs:l1']?.sessionId);

  // ---- Side panel: Fill, Draft answers, I submitted it ----
  await panel.reload();
  await panel.evaluate(() => { const query = chrome.tabs.query.bind(chrome.tabs); chrome.tabs.query = () => query({ url: 'https://jobs.lever.co/*' }); });
  await panel.waitForSelector('[data-fill="0"]');
  await panel.click('[data-fill="0"]');
  await panel.waitForFunction(() => /Filled/.test(document.getElementById('fill-st').innerText));
  const report = flat(await panel.locator('#fill-st').innerText());
  expect('Fill fills the form and attaches the resume', /Filled \d+ fields and attached/.test(report), report);
  await panel.click('[data-draft="0"]');
  await panel.waitForSelector('.draft:nth-child(2) textarea', { timeout: 300000 });
  expect('Draft answers found the two open questions', await panel.locator('.draft').count() === 2, await panel.locator('.draft').count());
  await panel.click('#mark-applied');
  await panel.waitForFunction(() => /Marked as applied/.test(document.getElementById('mark-row')?.innerText || ''));
  const events = await sw.evaluate(() => chrome.storage.local.get('events').then(r => r.events));
  expect('three events wait for the app: fill, draft, applied, all in this session', JSON.stringify(events.map(e => e.kind)) === '["fill","draft","applied"]' && events.every(e => e.sessionId === sessionId), events);
  expect('the draft event says which model drafted (the backup, after Claude failed)', /^ChatGPT drafted \d answers? for 2 open questions \(backup: Claude failed\)/.test(events[1]?.text || ''), events[1]?.text);
  await panel.setViewportSize({ width: 380, height: 2200 }); await settle(panel); await panel.locator('#fill').screenshot({ path: join(HERE, 'e2e-64-sidepanel-filled.png') }); await panel.setViewportSize({ width: 380, height: 860 });

  // ---- The app takes the events into the same session and moves the job to Applied ----
  // No reload: coming back to the app tab is enough (shim 4).
  await app.bringToFront();
  await app.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await app.waitForFunction(() => /marked it as submitted/.test(document.querySelector('.lg')?.innerText || ''), null, { timeout: 15000 }).catch(() => {});
  const after = flat(await app.locator('.lg').first().innerText());
  expect('the session continues with the fill, the drafts and the submission, in order',
    ['You approved the resume', 'Sent this resume to the extension', 'Autofill on jobs.lever.co: filled', 'drafted', 'You marked it as submitted in the extension: Applied'].every((t, i, a) => after.indexOf(t) >= 0 && (i === 0 || after.indexOf(t) > after.indexOf(a[i - 1]))), after.slice(-600));
  const job = await app.evaluate(async () => (await import('/js/db.js')).jobGet('lv:acme-labs:l1'));
  expect('the events went into the same session, not a new one', job.sessions.at(-1).id === sessionId, job.sessions.map(s => s.id));
  expect('the tracker has it as Applied', job.track?.stage === 'applied', job.track);
  expect('the extension gave the events up', !(await sw.evaluate(() => chrome.storage.local.get('events').then(r => r.events))), '');
  await app.locator('.lg').first().evaluate(el => el.lastElementChild.scrollIntoView({ block: 'end' })); await app.evaluate(() => document.querySelector('.toasts')?.remove()); await settle(app); await shot(app, 'e2e-65-agent-same-session.png');

  // ---- Dark and phone, Models ----
  await app.evaluate(() => { document.documentElement.dataset.theme = 'dark'; location.hash = '#/profile/models'; });
  await app.waitForSelector('.md[data-p="claude"]', { timeout: 30000 });
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await settle(app); await shot(app, 'e2e-66-models-dark.png');
  await app.evaluate(() => { document.documentElement.dataset.theme = 'light'; });
  await app.setViewportSize({ width: 390, height: 844 });
  await app.evaluate(() => { location.hash = '#/profile/settings'; }); await app.waitForSelector('#s-out');
  await app.evaluate(() => { location.hash = '#/profile/models'; }); await app.waitForSelector('.md[data-p="claude"]', { timeout: 30000 });
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await settle(app); await shot(app, 'e2e-67-models-mobile.png');
  const overflow = await app.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect('no sideways scroll on a phone', overflow <= 0, overflow);
  await app.setViewportSize({ width: 1360, height: 860 });

  // ---- Sign out: the side panel forgets the account ----
  await app.evaluate(() => { location.hash = '#/profile/settings'; });
  await app.waitForSelector('#s-out');
  await app.click('#s-out');
  await app.waitForSelector('.auth-card');
  await panel.reload();
  await panel.waitForFunction(() => !/Checking/.test(document.getElementById('ac').innerText), null, { timeout: 30000 });
  expect('after sign out the side panel asks to sign in to Proxa', /Open the Proxa app and sign in/.test(await panel.locator('#acct').innerText()), await panel.locator('#acct').innerText());
  expect('no console errors', errors.length === 0, errors);
} finally {
  await ctx.close();
  if (oldHost) execFileSync('reg', ['add', KEY, '/ve', '/t', 'REG_SZ', '/d', oldHost, '/f']);
  else execFileSync('reg', ['delete', KEY, '/f']);
  log(`connector key restored to ${oldHost ? 'its old value' : 'nothing'}`);
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
