// C9 E2E: the real Proxa app and the real unpacked extension in Chromium. The Tracker board with seeded jobs (stats,
// columns, follow up), moving a job and writing notes, Download CSV, then a real approval -> Autofill -> Fill on the
// invented Acme form -> "I submitted it: mark as applied" in the side panel -> the app moves that job to Applied.
//
// Test shims, both outside the code under test (the same as autofill-everywhere-e2e.mjs):
// 1. The extension is copied to a temp folder with https://*/* also listed as a host permission (stands in for the user
//    accepting Chrome's permission prompt).
// 2. The side panel page is opened as a tab, so its "active tab" lookup is pointed at the form tab.
// Seeded jobs carry a minimal approve decision: the tracker reads only that a resume was approved.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/tracker-e2e.mjs
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const FORM = readFileSync(join(HERE, 'c7-form.html'), 'utf8');

const EXT = mkdtempSync(join(tmpdir(), 'proxa-ext-'));
cpSync(SRC, EXT, { recursive: true });
const manifest = JSON.parse(readFileSync(join(EXT, 'manifest.json'), 'utf8'));
(manifest.host_permissions ||= []).push('https://*/*');   // shim 1
writeFileSync(join(EXT, 'manifest.json'), JSON.stringify(manifest, null, 2));

const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'proxa-e2e-')), {
  executablePath: EXE, headless: false, viewport: { width: 1360, height: 860 }, acceptDownloads: true,
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
ctx.setDefaultTimeout(15000);
await ctx.route('https://careers.acme-fixture.test/**', r => r.fulfill({ contentType: 'text/html', body: FORM }));
const log = (...a) => console.log(...a);
const shot = (p, name, opts = {}) => p.screenshot({ path: join(HERE, name), ...opts });
const flat = s => s.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];
const DAY = 864e5;

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  log('extension', await sw.evaluate(() => chrome.runtime.getManifest().version));
  const stored = k => sw.evaluate(key => chrome.storage.local.get(key).then(r => r[key]), k);

  const app = await ctx.newPage();
  app.on('console', m => m.type() === 'error' && errors.push(`app: ${m.text()}`));
  app.on('pageerror', e => errors.push(`app: ${e.message}`));
  await app.goto('http://localhost:8080/app/#/home?demo=1');
  await app.waitForSelector('.nav[data-n="tracker"]');
  const jobOf = id => app.evaluate(async i => (await import('/js/db.js')).jobGet(i), id);

  // ---- Seeded jobs: fictional companies, a minimal approve decision each ----
  await app.evaluate(async DAY => {
    const db = await import('/js/db.js'), now = Date.now();
    const ok = at => ({ decision: 'approve', at, proposal: { createdAt: at } });
    const job = (id, company, title, o) => ({ id, company, title, location: 'Boston, MA', url: `https://careers.example.com/${id}`, description: 'Python and React.', status: 'ready', tailored: null, problems: [], matched: [], added: now - 40 * DAY, ...o });
    for (const j of [
      job('t:northwind', 'Northwind Labs', 'Backend Engineer', { decision: ok(now - 2 * DAY) }),
      job('t:contoso', 'Contoso Data', 'Software Engineer I', { decision: ok(now - 25 * DAY), track: { stage: 'applied', history: [{ stage: 'applied', at: now - 18 * DAY }], notes: '' } }),
      job('t:fabrikam', 'Fabrikam', 'Full Stack Engineer', { decision: ok(now - 10 * DAY), track: { stage: 'applied', history: [{ stage: 'applied', at: now - 4 * DAY }], notes: '' } }),
      job('t:litware', 'Litware', 'Platform Engineer', { decision: ok(now - 30 * DAY), track: { stage: 'interviewing', history: [{ stage: 'applied', at: now - 6 * DAY }, { stage: 'interviewing', at: now - DAY }], notes: 'Phone screen with Sam on Tuesday' } }),
      job('t:tailspin', 'Tailspin Toys', 'Web Developer', { decision: ok(now - 40 * DAY), track: { stage: 'rejected', history: [{ stage: 'applied', at: now - 35 * DAY }, { stage: 'rejected', at: now - 3 * DAY }], notes: '' } }),
      job('t:ready', 'Woodgrove', 'Software Engineer', {}),
    ]) await db.jobPut(j);
  }, DAY);

  // ---- The board ----
  await app.click('.nav[data-n="tracker"]');
  await app.waitForSelector('.tk-board');
  const col = k => app.locator(`#col-${k} ~ .tk-card .tk-title`).allInnerTexts();
  expect('Approved column: the approved job not yet applied', JSON.stringify(await col('approved')) === JSON.stringify(['Backend Engineer']), await col('approved'));
  expect('Applied column, newest move first', JSON.stringify(await col('applied')) === JSON.stringify(['Full Stack Engineer', 'Software Engineer I']), await col('applied'));
  expect('Closed column holds the rejected job', JSON.stringify(await col('closed')) === JSON.stringify(['Web Developer']), await col('closed'));
  expect('a job never approved is not on the board', !(await app.locator('.tk-board').innerText()).includes('Woodgrove'), 'Woodgrove shown');
  const stats = flat(await app.locator('.stats').innerText());
  expect('stats: 2 applied this week, 1 interviewing, 0 offers, 1 to follow up', /Applied this week 2/.test(stats) && /Interviewing 1/.test(stats) && /Offers 0/.test(stats) && /To follow up 1/.test(stats), stats);
  const due = flat(await app.locator('.tk-card.due').innerText());
  expect('the job applied 18 days ago is marked Follow up', /Software Engineer I/.test(due) && /Follow up/.test(due) && /18 days ago/.test(due), due);
  await app.waitForTimeout(700);   // let the page's fade-in finish
  await shot(app, 'e2e-40-tracker.png');

  // Move a job: Approved -> Applied.
  await app.selectOption('select[data-job="t:northwind"]', 'applied');
  await app.waitForFunction(() => [...document.querySelectorAll('#col-applied ~ .tk-card .tk-title')].some(a => a.textContent === 'Backend Engineer'));
  const nw = await jobOf('t:northwind');
  expect('moving a card records the stage and its time', nw.track?.stage === 'applied' && nw.track.history.length === 1 && Date.now() - nw.track.history[0].at < 60e3, nw.track);

  // Download CSV.
  const [download] = await Promise.all([app.waitForEvent('download'), app.click('#tk-csv')]);
  const csv = readFileSync(await download.path(), 'utf8').split('\r\n');
  log('csv:', csv.join(' | '));
  expect('CSV: a header and one row per tracked job', csv[0] === 'Company,Title,Location,Stage,Last move,Applied,Posting,Notes' && csv.length === 6, csv.length);
  expect('CSV keeps the notes', csv.some(l => l.includes('Phone screen with Sam on Tuesday')), 'no notes');
  expect('CSV file name', /^proxa-applications-\d{4}-\d{2}-\d{2}\.csv$/.test(download.suggestedFilename()), download.suggestedFilename());

  // Mobile and dark.
  await app.setViewportSize({ width: 390, height: 844 });
  await app.evaluate(() => document.querySelectorAll('.toast').forEach(t => t.remove()));
  await app.waitForTimeout(400);
  await shot(app, 'e2e-41-tracker-mobile.png');
  await app.setViewportSize({ width: 1360, height: 860 });
  await app.evaluate(() => { document.documentElement.dataset.theme = 'dark'; });
  await app.waitForTimeout(400);
  await shot(app, 'e2e-42-tracker-dark.png');
  await app.evaluate(() => { document.documentElement.dataset.theme = 'light'; });

  // ---- The job page's Tracker card: stage, history, notes ----
  await app.goto('http://localhost:8080/app/#/job/t%3Alitware');
  await app.waitForSelector('#tk-stage');
  const tc = flat(await app.locator('#tk-stage').locator('xpath=ancestor::div[contains(@class,"card")][1]').innerText());
  expect('job page shows the stage history, newest first', /Interviewing .* Applied/.test(tc), tc);
  await app.fill('#tk-notes', 'Phone screen with Sam on Tuesday. Onsite next week.');
  await app.press('#tk-notes', 'Tab');
  await app.waitForTimeout(300);
  expect('notes are saved on the job', (await jobOf('t:litware')).track.notes === 'Phone screen with Sam on Tuesday. Onsite next week.', (await jobOf('t:litware')).track.notes);
  await app.selectOption('#tk-stage', 'offer');
  await app.waitForFunction(() => document.querySelector('#tk-stage')?.closest('.card')?.querySelector('.chip')?.textContent === 'Offer');
  expect('moving from the job page', (await jobOf('t:litware')).track.stage === 'offer', (await jobOf('t:litware')).track.stage);
  // The Tracker card only: the seeded jobs' minimal approvals make the decision card above report a damaged record.
  await app.locator('#tk-stage').locator('xpath=ancestor::div[contains(concat(" ",@class," ")," card ")][1]').screenshot({ path: join(HERE, 'e2e-43-job-tracker-card.png') });

  // ---- A real approval, Autofill, Fill, then "I submitted it" in the side panel (C9c) ----
  await app.evaluate(async () => {
    const db = await import('/js/db.js');
    const m = (await db.kvGet('master')).master;
    const t = { summary: m.summary, experience: m.experience.map(e => ({ id: e.id, bullets: e.bullets.slice(0, 2).map(b => ({ src: b.id, text: b.text })) })), projects: [], skills: m.skills.slice(0, 5) };
    await db.jobPut({ id: 'wd:acme:42', company: 'Acme', title: 'Software Engineer, New Grad', location: 'Boston, MA', url: 'https://careers.acme-fixture.test/jobs/42',
      description: 'We build APIs in Python and FastAPI with a React front end.', status: 'ready', tailored: t, problems: [], matched: ['Python', 'React'], provider: 'replay', added: Date.now() });
  });
  await app.goto('http://localhost:8080/app/#/job/wd%3Aacme%3A42');
  await app.waitForSelector('#d-approve');
  expect('no Tracker card before approval', !(await app.locator('#tk-stage').count()), 'shown');
  await app.click('#d-approve');
  await app.waitForSelector('#tk-stage');
  expect('after approval the job is on the tracker at Approved', (await app.locator('#tk-stage').inputValue()) === 'approved', await app.locator('#tk-stage').inputValue());
  await app.waitForSelector('#d-fill:not([disabled])');
  await app.click('#d-fill');
  await app.waitForTimeout(1200);

  const form = await ctx.newPage();
  await form.goto('https://careers.acme-fixture.test/apply');
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  panel.on('console', m => m.type() === 'error' && errors.push(`panel: ${m.text()}`));
  panel.on('pageerror', e => errors.push(`panel: ${e.message}`));
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.evaluate(() => { const q = chrome.tabs.query.bind(chrome.tabs); chrome.tabs.query = () => q({ url: 'https://careers.acme-fixture.test/*' }); });   // shim 2
  await panel.waitForSelector('[data-fill="0"]');
  await panel.click('[data-fill="0"]');
  await panel.waitForSelector('#origin-ok');
  await panel.click('#origin-ok');
  await panel.waitForSelector('#mark-applied');
  expect('Fill submitted nothing', await form.evaluate(() => !window.__submitted && !window.__clicked), 'submitted');
  await panel.click('#mark-applied');
  await panel.waitForFunction(() => /Marked as applied/.test(document.getElementById('mark-row').innerText));
  // C13d: the mark is now an 'applied' event, kept with the fill event for the job's Agent session.
  const marks = (await stored('events'))?.filter(e => e.kind === 'applied');
  expect('the extension keeps the mark as an applied event: job, session, kind, text and time only', marks?.length === 1 && marks[0].jobId === 'wd:acme:42' && Object.keys(marks[0]).sort().join() === 'at,jobId,kind,sessionId,text', marks);
  await panel.locator('#fill-st').screenshot({ path: join(HERE, 'e2e-44-sidepanel-mark-applied.png') });

  // The app takes the mark when it next opens.
  await app.bringToFront();
  await app.goto('about:blank');
  await app.goto('http://localhost:8080/app/#/tracker');
  await app.waitForFunction(() => [...document.querySelectorAll('.toast')].some(t => /now Applied, from the extension/.test(t.textContent)), null, { timeout: 15000 });
  const acme = await jobOf('wd:acme:42');
  expect('the app moved the job to Applied at the mark\'s time', acme.track?.stage === 'applied' && acme.track.history[0].at === marks[0].at, acme.track);
  expect('the mark was taken and cleared', !(await stored('events')), await stored('events'));
  await app.waitForFunction(() => [...document.querySelectorAll('#col-applied ~ .tk-card .tk-title')].some(a => a.textContent === 'Software Engineer, New Grad'));
  expect('the board shows it under Applied', true);

  expect('no console errors', errors.length === 0, errors);
} finally {
  await ctx.close();
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
