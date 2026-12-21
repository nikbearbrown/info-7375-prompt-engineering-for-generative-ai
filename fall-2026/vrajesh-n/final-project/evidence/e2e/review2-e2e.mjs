// C18 (review 2 fixes) end to end: the real app in local test mode and the real extension in Chromium.
//   V2 and V4: Fill on an invented form leaves a question that asks about authorization and sponsorship together, and
//   never touches hidden or off-page fields; the side panel shows every Profile answer Fill may pick.
//   V1: removing a role from the master turns an approved resume back to check-failed, and Approve stays off.
//   V9: the landing page cannot reach the extension; the app page can.
// Run with the local server on :8080:
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/review2-e2e.mjs
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const FORM = `<!DOCTYPE html><html><head><title>Apply to Acme</title></head><body><h1>Acme - Software Engineer</h1>
<form id="f" onsubmit="window.__submitted=true;return false">
<label for="fn">First name</label><input id="fn">
<label for="em">Email</label><input id="em" type="email">
<label for="auth">Are you legally authorized to work in the US without visa sponsorship?</label>
<select id="auth"><option>Select...</option><option>Yes</option><option>No</option></select>
<label for="sp">Will you now or in the future require visa sponsorship?</label>
<select id="sp"><option>Select...</option><option>Yes</option><option>No</option></select>
<div style="display:none"><label for="sal">Desired salary</label><input id="sal"></div>
<div style="position:absolute;left:-9999px"><label for="ln">Last name</label><input id="ln"></div>
<div aria-hidden="true"><label for="vt">Are you a protected veteran?</label><select id="vt"><option>Select...</option><option>Yes</option><option>No</option></select></div>
<div style="opacity:0"><label for="ph">Phone</label><input id="ph"></div>
<div style="width:0;height:0;overflow:hidden"><label for="li">LinkedIn</label><input id="li"></div>
<label for="gh">GitHub</label><input id="gh" style="width:1px;height:1px;padding:0;border:0">
<button type="submit">Submit application</button></form></body></html>`;

const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-'));
cpSync(SRC, EXT, { recursive: true });
const manifest = JSON.parse(readFileSync(join(EXT, 'manifest.json'), 'utf8'));
(manifest.host_permissions ||= []).push('https://*/*');   // shim 1: Chrome's permission prompt cannot be clicked here
writeFileSync(join(EXT, 'manifest.json'), JSON.stringify(manifest, null, 2));
const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 },
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
ctx.setDefaultTimeout(15000);
await ctx.route('https://careers.acme-fixture.test/**', r => r.fulfill({ contentType: 'text/html', body: FORM }));
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; console.log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const flat = s => s.replace(/\s+/g, ' ').trim();
const errors = [];

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  console.log('extension', await sw.evaluate(() => chrome.runtime.getManifest().version));

  // V9: the bridge answers on the app page and not on the landing page.
  const landing = await ctx.newPage();
  await landing.goto('http://localhost:8080/');
  await landing.waitForTimeout(800);
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(String(e)));
  await app.goto(`${APP}#/home?e2e=1`); await app.reload(); await app.waitForSelector('.nav[data-n="agent"]');
  const detect = p => p.evaluate(async () => !!(await (await import('/js/bridge.js')).detect()));
  const appSeesExt = await detect(app), landingSeesExt = await detect(landing);
  expect('the app page reaches the extension (V9)', appSeesExt, appSeesExt);
  expect('the landing page does not (V9)', !landingSeesExt, landingSeesExt);

  // The fictional sample resume as the master, through the app's own Read my resume (Replay model).
  await app.evaluate(() => { location.hash = '#/profile/master'; });
  await app.waitForSelector('#m-sample'); await app.click('#m-sample'); await app.click('#m-read');
  await app.waitForSelector('#e-ok', { timeout: 30000 }); await app.click('#e-ok'); await app.waitForSelector('#m-edit');

  // Seed: Profile answers, and an approved-ready job with no known form address.
  await app.evaluate(async () => {
    const db = await import('/js/db.js');
    await db.kvSet('answers', { authorized: 'yes', sponsorship: 'no', salary: '$120,000', veteran: 'no' });
    const m = (await db.kvGet('master')).master;
    const t = { summary: m.summary, experience: m.experience.map(e => ({ id: e.id, bullets: e.bullets.slice(0, 2).map(b => ({ src: b.id, text: b.text })) })), projects: [], skills: m.skills.slice(0, 4) };
    await db.jobPut({ id: 'wd:acme:42', company: 'Acme', title: 'Software Engineer', location: 'Boston, MA', url: 'https://careers.acme-fixture.test/jobs/42',
      description: 'We build APIs in Python.', status: 'ready', tailored: t, problems: [], matched: ['Python'], provider: 'replay', added: Date.now() });
  });
  await app.goto(`${APP}#/agent/wd%3Aacme%3A42`);
  await app.waitForSelector('#d-approve:not([disabled])');
  await app.click('#d-approve');
  await app.waitForSelector('#d-fill:not([disabled])');
  await app.click('#d-fill');
  await app.waitForTimeout(1200);
  const rec = (await sw.evaluate(() => chrome.storage.local.get('fills'))).fills?.['wd:acme:42'];
  expect('handoff staged with the Profile answers', rec?.profile?.authorized === 'yes' && rec?.profile?.salary === '$120,000', rec?.profile);

  // The form and the side panel.
  // Apply with autofill opened the job's page in a tab of its own: that is the form Fill works on.
  const form = ctx.pages().find(p => p.url().startsWith('https://careers.acme-fixture.test/'));
  expect('Apply with autofill opened the job page', !!form, ctx.pages().map(p => p.url()));
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  panel.on('pageerror', e => errors.push(String(e)));
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.evaluate(() => { const q = chrome.tabs.query.bind(chrome.tabs); chrome.tabs.query = () => q({ url: ['https://*.acme-fixture.test/*'] }); });   // shim 2: the panel is a tab here
  await panel.waitForSelector('[data-fill="0"]');
  const card = flat(await panel.locator('#fl').innerText());
  expect('the panel lists the Profile answers Fill may pick (V4)', /Work authorization: Yes/.test(card) && /Sponsorship: No/.test(card) && /Salary: \$120,000/.test(card) && /Veteran: No/.test(card) && /Race: Prefer not to say/.test(card), card);
  expect('the panel says the site can see a filled field before Submit (V4)', /site can see a field as soon as it is filled/i.test(card), card);
  await panel.locator('.job').first().screenshot({ path: join(HERE, 'e2e-92-sidepanel-will-fill.png') });
  await panel.click('[data-fill="0"]');
  await panel.waitForSelector('#origin-ok');
  await panel.click('#origin-ok');
  await panel.waitForFunction(() => /Filled/.test(document.getElementById('fill-st').innerText));
  const report = flat(await panel.locator('#fill-st').innerText());
  console.log('report:', report);
  console.log('filled items:', flat(await panel.locator('#fill-st details').evaluate(d => d.textContent)).slice(0, 300));
  const v = await form.evaluate(() => {
    const sel = id => { const s = document.getElementById(id); return s.options[s.selectedIndex].text; };
    return { fn: document.getElementById('fn').value, em: document.getElementById('em').value, auth: sel('auth'), sp: sel('sp'),
      sal: document.getElementById('sal').value, ln: document.getElementById('ln').value, vt: sel('vt'), ph: document.getElementById('ph').value, li: document.getElementById('li').value, gh: document.getElementById('gh').value, submitted: !!window.__submitted };
  });
  console.log('form values:', JSON.stringify(v));
  expect('visible contact fields filled', v.fn && v.em.includes('@'), v);
  expect('authorization-without-sponsorship question left for the user (V2)', v.auth === 'Select...', v.auth);
  expect('the plain sponsorship question answered from the Profile', v.sp === 'No', v.sp);
  expect('hidden salary, off-page last name and aria-hidden veteran fields untouched (V4)', v.sal === '' && v.ln === '' && v.vt === 'Select...', v);
  expect('a transparent box, a zero-size clipped box and a 1-pixel field are untouched (V4)', v.ph === '' && v.li === '' && v.gh === '', v);
  expect('the left question is named in the report', /authorized to work in the US without visa sponsorship/.test(report), report);
  expect('the form was not submitted', !v.submitted, v.submitted);
  await form.screenshot({ path: join(HERE, 'e2e-93-form-after-fill.png') });

  // V1: remove the first role from the master and confirm; the resume goes back to check-failed.
  await app.goto(`${APP}#/profile/master`);
  await app.waitForSelector('#m-edit'); await app.click('#m-edit');
  await app.waitForSelector('[data-del="experience.0"]'); await app.click('[data-del="experience.0"]');
  await app.click('#e-ok');
  await app.waitForTimeout(1200);
  const job = await app.evaluate(async () => (await import('/js/db.js')).jobGet('wd:acme:42'));
  expect('after the master edit the resume is check-failed with its approval dropped (V1)', job.status === 'check-failed' && !job.decision && job.problems.length > 0, { status: job.status, decision: job.decision, n: job.problems?.length });
  await app.goto(`${APP}#/agent/wd%3Aacme%3A42`);
  await app.waitForSelector('#d-approve');
  expect('Approve is off for it', await app.locator('#d-approve').isDisabled(), 'enabled');
  const chip = flat(await app.locator('.card-h:has-text("Truthfulness check")').innerText());
  expect('the check card shows problems, not Passed', !/Passed/.test(chip), chip);
  expect('no page errors', errors.length === 0, errors);
} catch (e) { failures++; console.log('FAIL', e.message); }
await ctx.close();
console.log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exit(failures ? 1 : 0);
