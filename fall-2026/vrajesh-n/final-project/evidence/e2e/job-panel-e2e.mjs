// C8 E2E: the real Proxa app and the real unpacked extension in Chromium. The app syncs the master to the extension ->
// the side panel reads an invented job posting, scores it and lists the skills on each side -> Tailor in Proxa -> the
// app takes the job at #/inbox, tailors it (Replay model) and opens it for approval. Then: a page with no structured
// data, a posting the screens drop (saved as skipped, tailored only on request), a page that is not a job, and sign out.
//
// Two test shims, both outside the code under test (the same as autofill-everywhere-e2e.mjs):
// 1. The extension is copied to a temp folder with https://*/* also listed as a host permission. That stands in for the
//    user accepting Chrome's permission prompt, which automation cannot click.
// 2. The side panel page is opened as a tab (automation has no real side panel), so its "active tab" lookup is pointed
//    at the job tab.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/job-panel-e2e.mjs
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const SRC = fileURLToPath(new URL('../../proxa-extension/', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const JOB = readFileSync(join(HERE, 'c8-job.html'), 'utf8');
const PAGES = {
  '/jobs/42': JOB,
  // No structured data: Proxa falls back to the page text and says so.
  '/jobs/43': JOB.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/g, '').replaceAll('Software Engineer, New Grad', 'Backend Engineer'),
  // A posting the C5 screens drop.
  '/jobs/44': JOB.replaceAll('We are unable to sponsor visas for this role.', 'Active TS/SCI clearance required.').replaceAll('Software Engineer, New Grad', 'Software Engineer, Platform'),
  '/about': '<!doctype html><html lang="en"><head><title>About Acme</title></head><body><h1>About Acme</h1><p>We build software for clinics.</p></body></html>',
};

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
await ctx.route('https://careers.acme-fixture.test/**', r => r.fulfill({ contentType: 'text/html', body: PAGES[new URL(r.request().url()).pathname] || PAGES['/about'] }));
const log = (...a) => console.log(...a);
const shot = (p, name, opts = {}) => p.screenshot({ path: join(HERE, name), ...opts });
// Side panel shots show the This job section only: the Connection card below it names the Claude account of whoever runs this.
const panelShot = (p, name) => p.locator('#job').screenshot({ path: join(HERE, name) });
const flat = s => s.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];

try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  log('extension', await sw.evaluate(() => chrome.runtime.getManifest().version));
  const stored = k => sw.evaluate(key => chrome.storage.local.get(key).then(r => r[key]), k);

  // ---- The side panel before the app has synced anything ----
  const jobTab = await ctx.newPage();
  await jobTab.goto('https://careers.acme-fixture.test/jobs/42');
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 860 });
  panel.on('console', m => m.type() === 'error' && errors.push(`panel: ${m.text()}`));
  panel.on('pageerror', e => errors.push(`panel: ${e.message}`));
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.evaluate(() => {   // shim 2
    const query = chrome.tabs.query.bind(chrome.tabs);
    chrome.tabs.query = () => query({ url: 'https://careers.acme-fixture.test/*' });
  });
  await panel.waitForFunction(() => !/Loading/.test(document.getElementById('jb').innerText));
  expect('no master synced: the panel says to confirm one in Proxa', /confirm your master resume/i.test(await panel.locator('#jb').innerText()), await panel.locator('#jb').innerText());

  // ---- App: the demo account signs in, and the master reaches the extension (C8c) ----
  const app = await ctx.newPage();
  app.on('console', m => m.type() === 'error' && errors.push(`app: ${m.text()}`));
  app.on('pageerror', e => errors.push(`app: ${e.message}`));
  await app.goto('http://localhost:8080/app/#/home?demo=1');
  await app.waitForSelector('.nav[data-n="jobs"]');
  await sw.evaluate(() => new Promise(res => { const t = setInterval(async () => { if ((await chrome.storage.local.get('synced')).synced) { clearInterval(t); res(); } }, 100); }));
  const synced = await stored('synced');
  expect('the app synced the master, criteria and banned words', synced?.master?.name === 'Alex Rivera' && synced.master.skills.includes('FastAPI') && typeof synced.criteria?.roles === 'string' && synced.bannedWords.includes('leveraged') && synced.app === 'http://localhost:8080', { app: synced?.app, keys: Object.keys(synced || {}) });
  expect('the synced criteria keep known fields only', !('boards' in (synced?.criteria || {})), Object.keys(synced?.criteria || {}));

  // ---- Read this job ----
  await panel.bringToFront();
  await panel.waitForSelector('#job-read');
  await panelShot(panel, 'e2e-34-sidepanel-job-empty.png');
  await panel.click('#job-read');
  await panel.waitForSelector('#job-tailor');
  const card = flat(await panel.locator('#jb').innerText());
  log('panel job card:', card);
  const have = await panel.locator('.chips li.have').allInnerTexts(), gaps = await panel.locator('.chips li.gap').allInnerTexts(), notes = await panel.locator('.chips li.flag').allInnerTexts();
  expect('title, company, location and host from the JobPosting', /Software Engineer, New Grad/.test(card) && /Acme · Boston, MA, US · careers\.acme-fixture\.test/.test(card), card);
  expect('matched skills are the master\'s', JSON.stringify(have) === JSON.stringify(['Python', 'FastAPI', 'React', 'TypeScript', 'PostgreSQL', 'Redis', 'Docker', 'AWS']), have);
  expect('missing skills are the listed ones the master lacks', JSON.stringify(gaps) === JSON.stringify(['Kafka', 'Kubernetes', 'Terraform']), gaps);
  expect('overlap score 8 of 11 = 73%', /73%/.test(card) && /8 of the 11 skills/.test(card), card);
  expect('screen flags shown', notes.includes('1+ yrs') && notes.includes('No sponsorship'), notes);
  expect('no guess note for a JobPosting', !/read the page text/.test(card), card);
  expect('nothing stored by reading', !(await stored('inbox')), await stored('inbox'));
  await panelShot(panel, 'e2e-35-sidepanel-job.png');
  await panel.emulateMedia({ colorScheme: 'dark' });
  await panel.mouse.move(0, 0); await panel.waitForTimeout(400);
  await panelShot(panel, 'e2e-36-sidepanel-job-dark.png');
  await panel.emulateMedia({ colorScheme: 'light' });

  // ---- Tailor in Proxa: the app takes the job, tailors it and opens it for the gate (C8d) ----
  const opened = ctx.waitForEvent('page');
  await panel.click('#job-tailor');
  const appJob = await opened;
  appJob.on('pageerror', e => errors.push(`app tab: ${e.message}`));
  await appJob.waitForURL(/#\/job\/pg%3A/, { timeout: 30000 });
  await appJob.waitForSelector('#d-approve');
  const jobId = decodeURIComponent(appJob.url().split('#/job/')[1]);
  const saved = await appJob.evaluate(async id => { const j = await (await import('/js/db.js')).jobGet(id); return { ...j, tailored: !!j.tailored }; }, jobId);
  log('saved job:', JSON.stringify({ id: saved.id, status: saved.status, source: saved.source, from: saved.from, matched: saved.matched, provider: saved.provider }));
  expect('the job opened at #/inbox and was saved as pg: plus a hash of its address', /^pg:[0-9a-f]{24}$/.test(jobId) && saved.url === 'https://careers.acme-fixture.test/jobs/42', jobId);
  expect('tailored through the loop\'s path and ready for review', saved.status === 'ready' && saved.tailored && saved.problems.length === 0 && saved.provider === 'replay', saved.status);
  expect('the description came without markup', saved.description.startsWith('Acme builds scheduling') && !/[<>]/.test(saved.description) && saved.description.includes('Clear writing & ownership'), saved.description.slice(0, 80));
  expect('the pending job was taken and cleared', !(await stored('inbox')), await stored('inbox'));
  expect('the panel says it was sent', /Sent to Proxa/.test(await panel.locator('#job-st').innerText()), await panel.locator('#job-st').innerText());
  expect('Approve is enabled: the C2 gate decides', await appJob.locator('#d-approve').isEnabled(), 'disabled');
  await appJob.waitForTimeout(300);
  await shot(appJob, 'e2e-37-app-job-from-page.png');

  // The same address again is the same job, not a second one.
  const opened2 = ctx.waitForEvent('page');
  await panel.click('#job-tailor');
  const again = await opened2;
  await again.waitForURL(/#\/job\/pg%3A/, { timeout: 30000 });
  const count = await again.evaluate(async () => (await (await import('/js/db.js')).jobsAll()).filter(j => j.source === 'page').length);
  expect('sending the same posting again opens the same job', decodeURIComponent(again.url().split('#/job/')[1]) === jobId && count === 1, count);
  await again.close(); await appJob.close();

  // ---- A page with no structured data ----
  await jobTab.goto('https://careers.acme-fixture.test/jobs/43');
  await panel.bringToFront();
  await panel.click('#job-read');
  await panel.waitForFunction(() => /Backend Engineer/.test(document.getElementById('jb').innerText));
  const guess = flat(await panel.locator('#jb').innerText());
  expect('no JSON-LD: read from the page text, and the panel says so', /read the page text/.test(guess) && /Acme Careers/.test(guess), guess);

  // ---- A posting the screens drop: skipped, tailored only when the user asks ----
  await jobTab.goto('https://careers.acme-fixture.test/jobs/44');
  await panel.click('#job-read');
  await panel.waitForFunction(() => /Platform/.test(document.getElementById('jb').innerText));
  const dropped = flat(await panel.locator('#jb').innerText());
  expect('the screen reason is shown', /Your criteria would skip it: needs security clearance/.test(dropped), dropped);
  await panelShot(panel, 'e2e-38-sidepanel-job-screened.png');
  const opened3 = ctx.waitForEvent('page');
  await panel.click('#job-tailor');
  const skipped = await opened3;
  await skipped.waitForURL(/#\/job\/pg%3A/, { timeout: 30000 });
  await skipped.waitForSelector('#d-tailor');
  const sk = flat(await skipped.locator('.detail').innerText());
  expect('saved as skipped with its reason, no resume written', /Not tailored yet/.test(sk) && /needs security clearance/.test(sk) && !(await skipped.locator('#d-approve').count()), sk.slice(0, 200));
  await skipped.waitForTimeout(400);   // let the page's fade-in finish
  await shot(skipped, 'e2e-39-app-job-skipped.png');
  await skipped.click('#d-tailor');
  await skipped.waitForSelector('#d-approve', { timeout: 30000 });
  const st = await skipped.evaluate(async id => (await (await import('/js/db.js')).jobGet(id)).status, decodeURIComponent(skipped.url().split('#/job/')[1]));
  expect('Tailor this job writes the resume on request', st === 'ready', st);
  await skipped.close();

  // ---- A page that is not a job ----
  await jobTab.goto('https://careers.acme-fixture.test/about');
  await panel.bringToFront();
  await panel.click('#job-read');
  await panel.waitForFunction(() => /does not look like a job posting/.test(document.getElementById('jb').innerText));
  expect('a page that is not a job is refused with a reason', true);

  // ---- Sign out drops the copy in the extension (C8c) ----
  await app.bringToFront();
  await app.goto('http://localhost:8080/app/#/settings');
  await app.waitForSelector('#s-out');
  await app.click('#s-out');
  await app.waitForSelector('#a-demo');
  await app.waitForTimeout(500);
  expect('sign out forgets the synced master', !(await stored('synced')) && !(await stored('inbox')), await stored('synced'));
  await panel.waitForFunction(() => /confirm your master resume/i.test(document.getElementById('jb').innerText));
  expect('the panel goes back to asking for a master', true);

  expect('no console errors', errors.length === 0, errors);
} finally {
  await ctx.close();
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
