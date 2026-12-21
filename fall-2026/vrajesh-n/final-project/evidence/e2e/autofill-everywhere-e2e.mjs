// C7 E2E: the real Proxa app and the real unpacked extension in Chromium. Profile answers -> approve a non-ATS job ->
// Autofill -> the side panel drafts answers (one flagged, one kept, one rewritten) -> Fill on an invented careers form ->
// report. Then the same form under another company's name is refused.
//
// Two test shims, both outside the code under test:
// 1. The extension is copied to a temp folder with https://*/* also listed as a host permission. That stands in for the
//    user accepting Chrome's permission prompt, which automation cannot click.
// 2. The side panel page is opened as a tab (automation has no real side panel), so its "active tab" lookup is pointed
//    at the form tab, and its one Claude call returns a fixed reply (one passing draft, one with an invented number and tool).
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/autofill-everywhere-e2e.mjs
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const FORM = readFileSync(join(HERE, 'c7-form.html'), 'utf8');
const REPLY = JSON.stringify({ answers: [
  'At Northwind Labs I built backend services in Python and FastAPI, and the Software Engineer, New Grad role at Acme is the same kind of work.',
  'I led a team of 12 engineers to move our platform to Kubernetes.',
] });

const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-'));
cpSync(SRC, EXT, { recursive: true });
const manifest = JSON.parse(readFileSync(join(EXT, 'manifest.json'), 'utf8'));
(manifest.host_permissions ||= []).push('https://*/*');   // shim 1
writeFileSync(join(EXT, 'manifest.json'), JSON.stringify(manifest, null, 2));

const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 },
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
ctx.setDefaultTimeout(15000);
await ctx.route('https://careers.acme-fixture.test/**', r => r.fulfill({ contentType: 'text/html', body: FORM }));
await ctx.route('https://acme.lookalike-fixture.test/**', r => r.fulfill({ contentType: 'text/html', body: FORM }));
await ctx.route('https://careers.initech-fixture.test/**', r => r.fulfill({ contentType: 'text/html', body: FORM.replaceAll('Acme', 'Initech') }));
const log = (...a) => console.log(...a);
const shot = (p, name, opts = {}) => p.screenshot({ path: join(HERE, name), ...opts });
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  log('extension', await sw.evaluate(() => chrome.runtime.getManifest().version));

  // ---- App: profile answers, then approve and send a job that has no known form address ----
  const app = await ctx.newPage();
  app.on('console', m => m.type() === 'error' && log('app console error:', m.text()));
  await app.goto('http://localhost:8080/app/#/home?e2e=1'); await app.reload();
  await app.waitForSelector('.nav[data-n="profile"]');
  await app.click('.nav[data-n="profile"]');
  await app.waitForSelector('#p-authorized');
  await app.selectOption('#p-authorized', 'yes');
  await app.selectOption('#p-sponsorship', 'no');
  await app.selectOption('#p-veteran', 'no');
  for (const [id, v] of [['#p-salary', '$120,000'], ['#p-availableDate', 'January 2027']]) { await app.fill(id, v); await app.press(id, 'Tab'); }
  await app.waitForTimeout(400);
  const answers = await app.evaluate(async () => (await import('/js/db.js')).kvGet('answers'));
  expect('profile answers saved in the browser', answers?.authorized === 'yes' && answers?.sponsorship === 'no' && answers?.salary === '$120,000' && answers?.availableDate === 'January 2027' && answers?.veteran === 'no', answers);
  await shot(app, 'e2e-28-profile.png', { fullPage: true });

  await app.evaluate(async () => {
    const db = await import('/js/db.js');
    const m = (await db.kvGet('master')).master;
    const t = { summary: m.summary, experience: m.experience.map(e => ({ id: e.id, bullets: e.bullets.slice(0, 2).map(b => ({ src: b.id, text: b.text })) })), projects: [], skills: m.skills.slice(0, 5) };
    await db.jobPut({ id: 'wd:acme:42', company: 'Acme', title: 'Software Engineer, New Grad', location: 'Boston, MA', url: 'https://careers.acme-fixture.test/jobs/42',
      description: 'We build APIs in Python and FastAPI with a React front end.', status: 'ready', tailored: t, problems: [], matched: ['Python', 'React'], provider: 'replay', added: Date.now() });
  });
  await app.goto('http://localhost:8080/app/#/job/wd%3Aacme%3A42');
  await app.waitForSelector('#d-approve');
  await app.click('#d-approve');
  await app.waitForSelector('#d-fill:not([disabled])');
  await app.click('#d-fill');
  await app.waitForTimeout(1200);
  const rec = (await sw.evaluate(() => chrome.storage.local.get('fills'))).fills?.['wd:acme:42'];
  expect('handoff staged without a form address', rec && rec.formUrl === '', rec?.formUrl);
  expect('handoff carries the profile answers', rec?.profile?.authorized === 'yes' && rec?.profile?.salary === '$120,000' && rec?.profile?.gender === 'decline', rec?.profile);
  expect('handoff carries the master and the job for drafting', rec?.facts?.master?.name === 'Alex Rivera' && rec?.facts?.job?.company === 'Acme', rec?.facts?.job);
  expect('handoff carries the banned words', typeof rec?.bannedWords === 'string' && rec.bannedWords.includes('leveraged'), rec?.bannedWords);

  // ---- The form tab, and the side panel ----
  const form = await ctx.newPage();
  await form.goto('https://careers.acme-fixture.test/apply');
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  panel.on('console', m => m.type() === 'error' && log('panel console error:', m.text()));
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.evaluate(reply => {   // shim 2
    const query = chrome.tabs.query.bind(chrome.tabs);
    chrome.tabs.query = () => query({ url: ['https://*.acme-fixture.test/*', 'https://*.initech-fixture.test/*', 'https://*.lookalike-fixture.test/*'] });
    const sendMessage = chrome.runtime.sendMessage.bind(chrome.runtime);
    chrome.runtime.sendMessage = m => (m?.op === 'ask' ? Promise.resolve({ ok: true, data: { text: reply } }) : sendMessage(m));
  }, REPLY);
  await panel.waitForSelector('[data-draft="0"]');
  log('panel card:', (await panel.locator('.job').first().innerText()).replace(/\s+/g, ' '));

  // Draft answers: the passing draft can be kept; the flagged one cannot until it is rewritten.
  await panel.click('[data-draft="0"]');
  // The site is not a known form address: the user confirms it first, seeing its host name (security review of 2742b7f).
  await panel.waitForSelector('#origin-ok');
  const ask = (await panel.locator('#fill-st').innerText()).replace(/\s+/g, ' ');
  expect('an unknown site is shown by host and must be confirmed', /careers\.acme-fixture\.test/.test(ask) && await panel.locator('.draft').count() === 0, ask);
  await shot(panel, 'e2e-33-sidepanel-confirm-site.png');
  await panel.click('#origin-ok');
  await panel.waitForSelector('.draft:nth-child(2) textarea');
  const drafts = panel.locator('.draft');
  expect('two open questions found on the page', await drafts.count() === 2, await drafts.count());
  const status = i => drafts.nth(i).locator('.chk').innerText();
  const keep = i => drafts.nth(i).locator('input[type=checkbox]');
  expect('the passing draft passes the check', /Passes the truthfulness check/.test(await status(0)), await status(0));
  expect('the flagged draft names the invented number and tool', /12/.test(await status(1)) && /Kubernetes/.test(await status(1)), await status(1));
  expect('the flagged draft cannot be kept as written', await keep(1).isDisabled(), 'enabled');
  await keep(0).check();
  await shot(panel, 'e2e-29-sidepanel-drafts.png', { fullPage: true });
  await drafts.nth(1).locator('textarea').fill('I am proud of the FastAPI service I built at Northwind Labs.');
  expect('a rewritten answer can be kept', !(await keep(1).isDisabled()), 'disabled');
  await keep(1).check();
  await panel.waitForTimeout(300);
  const kept = (await sw.evaluate(() => chrome.storage.local.get('fills'))).fills['wd:acme:42'].answers;
  expect('both kept answers stored with the approval', Object.keys(kept).length === 2, kept);
  expect('drafts stay open after keeping (no re-render)', await drafts.count() === 2, await drafts.count());

  // Fill.
  await panel.click('[data-fill="0"]');
  await panel.waitForFunction(() => /Filled/.test(document.getElementById('fill-st').innerText));
  const report = (await panel.locator('#fill-st').innerText()).replace(/\s+/g, ' ');
  log('report:', report);
  const v = await form.evaluate(() => {
    const val = id => document.getElementById(id).value, sel = id => { const s = document.getElementById(id); return s.options[s.selectedIndex].text; };
    const radio = n => document.querySelector(`input[name="${n}"]:checked`)?.parentElement.innerText.trim() || '';
    return { fn: val('fn'), ln: val('ln'), em: val('em'), ph: val('ph'), gh: val('gh'), cv: document.getElementById('cv').files[0]?.name || '',
      t0: val('t0'), c0: val('c0'), l0: val('l0'), f0: val('f0'), u0: val('u0'), t1: val('t1'), c1: val('c1'), f1: val('f1'), u1: val('u1'),
      s0: val('s0'), d0: sel('d0'), sm0: sel('sm0'), sy0: sel('sy0'), em0: sel('em0'), ey0: sel('ey0'),
      auth: radio('auth'), sp: sel('sp'), rl: sel('rl'), sal: val('sal'), av: val('av'), hear: val('hear'), ref: val('ref'), q1: val('q1'), q2: val('q2'),
      gd: sel('gd'), hs: sel('hs'), vt: sel('vt'), dis: radio('dis'), agree: document.getElementById('agree').checked, cur0: document.getElementById('cur0').checked,
      submitted: !!window.__submitted, clicked: !!window.__clicked };
  });
  log('form values:', JSON.stringify(v));
  expect('contact fields filled; a typed phone kept', v.fn === 'Alex' && v.ln === 'Rivera' && v.em === 'alex.rivera@example.com' && v.ph === '617 555 0000' && v.gh === 'https://github.com/alexrivera-demo', v);
  expect('the approved resume attached', /\.pdf$/.test(v.cv), v.cv);
  expect('both experience blocks filled in master order', v.t0 === 'Software Engineer' && v.c0 === 'Northwind Labs' && v.l0 === 'Boston, MA' && v.f0 === '01/2026' && v.u0 === '09/2026' && v.c1 === 'Contoso Data' && v.f1 === '05/2025' && v.u1 === '08/2025', v);
  expect('education with degree and month/year selects', v.s0 === 'Example University' && v.d0 === 'Master\'s Degree' && v.sm0 === 'September' && v.sy0 === '2024' && v.em0 === 'May' && v.ey0 === '2026', v);
  expect('profile questions answered', v.auth === 'Yes' && v.sp === 'No' && v.sal === '$120,000' && v.av === 'January 2027', v);
  expect('relocate left (no answer in the profile)', v.rl === 'Select...', v.rl);
  expect('self-identification declined, veteran from the profile', v.gd === 'Decline To Self Identify' && v.hs === 'Decline To Self Identify' && v.vt === 'I am not a protected veteran' && v.dis === 'I do not want to answer', v);
  expect('kept answers filled', v.q1.startsWith('At Northwind Labs') && v.q2 === 'I am proud of the FastAPI service I built at Northwind Labs.', [v.q1, v.q2]);
  expect('other people\'s fields and how-did-you-hear left empty', v.hear === '' && v.ref === '', [v.hear, v.ref]);
  expect('no checkbox ticked', !v.agree && !v.cur0, [v.agree, v.cur0]);
  expect('nothing submitted or clicked', !v.submitted && !v.clicked, [v.submitted, v.clicked]);
  expect('report lists the fields left and the picker', /Left for you/.test(report) && /How did you hear about us\?/.test(report) && /Office location/.test(report), report);
  expect('report counts the one required field left (the consent box)', /1 required field still empty/.test(report), report);
  await shot(form, 'e2e-30-form-filled.png', { fullPage: true });
  await shot(panel, 'e2e-31-sidepanel-report.png', { fullPage: true });
  await panel.emulateMedia({ colorScheme: 'dark' });
  await panel.mouse.move(0, 0); await panel.waitForTimeout(400);   // let the theme's color transitions finish
  await shot(panel, 'e2e-32-sidepanel-report-dark.png', { fullPage: true });
  await panel.emulateMedia({ colorScheme: 'light' });

  // The same form on another site that also names Acme: asks again instead of filling.
  await form.goto('https://acme.lookalike-fixture.test/apply');
  await panel.click('[data-fill="0"]');
  await panel.waitForSelector('#origin-ok');
  const again = (await panel.locator('#fill-st').innerText()).replace(/\s+/g, ' ');
  const notFilled = await form.evaluate(() => document.getElementById('fn').value === '');
  expect('another site naming the company asks again and fills nothing', /acme\.lookalike-fixture\.test/.test(again) && notFilled, again);
  await panel.click('#origin-no');

  // The same form under another company's name: refused before anything is filled.
  await form.goto('https://careers.initech-fixture.test/apply');
  await panel.click('[data-fill="0"]');
  await panel.waitForFunction(() => /does not name/.test(document.getElementById('fill-st').innerText));
  const refused = (await panel.locator('#fill-st').innerText()).replace(/\s+/g, ' ');
  const untouched = await form.evaluate(() => document.getElementById('fn').value === '' && !document.getElementById('cv').files.length);
  expect('another company\'s form is refused and left untouched', /does not name Acme/.test(refused) && untouched, refused);
} finally {
  await ctx.close();
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
