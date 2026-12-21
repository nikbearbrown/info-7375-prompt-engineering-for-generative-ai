// C14 E2E: Jobs that filter like filters, in the real app in Chromium on localhost. The local test sign-in uses the
// labelled Replay model. The Greenhouse, Lever and Ashby answers for three fictional companies (Initech, Acme Labs,
// Globex) are invented here and served by Chromium's request routing; Greenhouse descriptions come back slowly so the
// "reading" state is visible.
// Flow: master from the sample -> Jobs: no board list on the page -> Find jobs -> unread Greenhouse rows, then scored
// -> each filter changes the list at once with no new board request -> Reset filters -> a new job title searches again
// -> Create resume from a row -> Settings, Job search holds the background rules.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/jobs-e2e.mjs
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const now = Date.now(), H = 3600e3, iso = h => new Date(now - h * H).toISOString();
const GH_LIST = { jobs: [
  { id: 1, title: 'Software Engineer', location: { name: 'Boston, MA' }, absolute_url: 'https://boards.greenhouse.io/initech/jobs/1', first_published: iso(3) },
  { id: 2, title: 'Software Engineer II', location: { name: 'London, UK' }, absolute_url: 'https://boards.greenhouse.io/initech/jobs/2', first_published: iso(10) },
  { id: 3, title: 'Backend Engineer', location: { name: 'Remote - US' }, absolute_url: 'https://boards.greenhouse.io/initech/jobs/3', first_published: iso(30) }] };
const GH_DETAIL = {
  1: 'You will ship Python services and a React front end in TypeScript on AWS. 1+ years of experience.',
  2: 'Python services for our London team. 2+ years of experience.',
  3: 'Python and Go services on Kubernetes. 5+ years of experience.' };
const lever = (id, text, location, ago, desc) => ({ id, text, categories: { location }, hostedUrl: `https://jobs.lever.co/acme-labs/${id}`, createdAt: now - ago * H, descriptionPlain: desc, lists: [] });
const LEVER = [
  lever('l1', 'Software Engineer, New Grad', 'Boston, MA', 5, 'You will build Python and FastAPI services with a React front end in TypeScript, on PostgreSQL and AWS.'),
  lever('l2', 'Frontend Engineer', 'New York, NY', 120, 'React and TypeScript. We are unable to sponsor visas for this role.')];
const ASHBY = { jobs: [
  { id: 'a1', title: 'Full Stack Engineer', location: 'Remote (US)', jobUrl: 'https://jobs.ashbyhq.com/globex/a1', publishedAt: iso(50), descriptionPlain: 'React and Node.js with TypeScript, shipped in Docker. We hire on behalf of our client, a retailer.' },
  { id: 'a2', title: 'Senior Software Engineer', location: 'Boston, MA', jobUrl: 'https://jobs.ashbyhq.com/globex/a2', publishedAt: iso(3), descriptionPlain: 'Python and React.' }] };

const browser = await chromium.launch({ executablePath: EXE, headless: true });
const ctx = await browser.newContext({ viewport: { width: 1360, height: 900 } });
ctx.setDefaultTimeout(20000);
const hits = { lever: 0, ghList: 0, ghDetail: [] };
const json = body => r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(body), headers: { 'access-control-allow-origin': '*' } });
await ctx.route('https://api.lever.co/**', r => { hits.lever++; return json(LEVER)(r); });
await ctx.route('https://api.ashbyhq.com/**', json(ASHBY));
await ctx.route('https://boards-api.greenhouse.io/**', async r => {
  const m = r.request().url().match(/\/jobs\/(\d+)$/);
  if (!m) { hits.ghList++; return json(GH_LIST)(r); }
  hits.ghDetail.push(Number(m[1]));
  await new Promise(res => setTimeout(res, 1500));
  return json({ content: `&lt;p&gt;${GH_DETAIL[m[1]]}&lt;/p&gt;` })(r);
});
const log = (...a) => console.log(...a);
const flat = s => s.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];
const settle = page => page.waitForTimeout(450);
const shot = (page, name, o = {}) => page.screenshot({ path: join(HERE, name), ...o });

try {
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(e.message));
  // Google's sign-in script logs this when http://localhost:8080 is not an authorized origin of the client ID:
  // Google Cloud setup, not the app. The test signs in with the local test account.
  app.on('console', m => m.type() === 'error' && !/Failed to load resource|GSI_LOGGER]: The given origin is not allowed/.test(m.text()) && errors.push(m.text()));
  const titles = () => app.locator('.fd-title').allInnerTexts();
  const count = async () => Number(await app.locator('#n-found').innerText());
  const after = async fn => { await fn(); await app.waitForTimeout(350); };

  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="jobs"]');
  await app.evaluate(async () => { const db = await import('/js/db.js'); await db.kvSet('criteria', { ...(await db.kvGet('criteria')), boards: 'greenhouse:initech, lever:acme-labs, ashby:globex' }); });
  await app.evaluate(() => { location.hash = '#/profile/master'; });
  await app.click('#m-sample'); await app.click('#m-read');
  await app.waitForSelector('#e-ok', { timeout: 30000 }); await app.click('#e-ok'); await app.waitForSelector('#m-edit');

  // ---- The page: titles, Find jobs, filters; no board list ----
  await app.click('.nav[data-n="jobs"]');
  await app.waitForSelector('#fd-go');
  expect('the Jobs page has no board list, excluded words or skipped companies', !(await app.locator('#c-boards, #c-exclude, #c-skip').count()), '');
  const chips = await app.locator('.rchip').allInnerTexts();
  expect('the job titles are chips, four shown and the rest behind "+ more"', chips.length === 4 && /\+\d+ more/.test(await app.locator('#js-more').innerText()), chips);
  const pills = await app.locator('.fbar select, .fbar .fchip').evaluateAll(els => els.map(e => e.tagName === 'SELECT' ? e.selectedOptions[0].text : e.textContent.trim()));
  expect('the filter bar: date, experience, location, then on and off filters', JSON.stringify(pills) === JSON.stringify(['Past 3 days', 'Up to 3 years', 'United States', 'Remote only', 'Hide no sponsorship', 'Hide agencies', 'Hide defense']), pills);
  expect('before a search the page says what to do', /No search yet/.test(await app.locator('#fd-card').innerText()), '');

  // ---- Find jobs: Greenhouse rows are read after the list arrives (C14b) ----
  await app.click('#fd-go');
  await app.waitForSelector('.fd-row');
  await app.waitForSelector('.fd-row .fd-wait');
  const reading = flat(await app.locator('#fd-status').innerText());
  expect('the status line counts the search and says descriptions are being read', /of 6 jobs match your filters/.test(reading) && /Reading 2 job descriptions/.test(reading), reading);
  expect('an unread row has no score and cannot be used yet', await app.locator('.fd-row', { hasText: 'Initech' }).first().locator('[data-create]').isDisabled(), '');
  await settle(app); await shot(app, 'e2e-70-jobs-reading.png');
  await app.waitForFunction(() => !document.querySelector('.fd-wait'), null, { timeout: 15000 });
  await app.waitForTimeout(400);
  expect('only the shown Greenhouse jobs were read: not the London one', JSON.stringify([...hits.ghDetail].sort()) === '[1,3]', hits.ghDetail);
  let t = await titles();
  expect('defaults: new and US, at most 3 years; the 5+ years job drops once read; senior never', JSON.stringify(t) === JSON.stringify(['Software Engineer, New Grad', 'Software Engineer', 'Full Stack Engineer']), t);
  await settle(app); await shot(app, 'e2e-71-jobs.png');
  const boardCalls = hits.lever;

  // ---- Each filter acts at once ----
  await after(() => app.selectOption('#f-hours', '168'));
  expect('Past week adds the 5 day old job', (await titles()).includes('Frontend Engineer'), await titles());
  await after(() => app.selectOption('#f-years', '0'));
  expect('Any experience adds the 5+ years job', (await titles()).includes('Backend Engineer'), await titles());
  await after(() => app.selectOption('#f-place', 'any'));
  await app.waitForFunction(() => !document.querySelector('.fd-wait'), null, { timeout: 15000 }); await app.waitForTimeout(400);
  expect('Anywhere adds the London job, read only now', (await titles()).includes('Software Engineer II') && hits.ghDetail.includes(2), hits.ghDetail);
  await after(() => app.click('[data-tog="remote"]'));
  t = await titles();
  expect('Remote only keeps the two remote jobs', JSON.stringify([...t].sort()) === JSON.stringify(['Backend Engineer', 'Full Stack Engineer']), t);
  await after(() => app.click('[data-tog="remote"]'));
  await after(() => app.click('[data-tog="hideNoSponsor"]'));
  expect('Hide no sponsorship drops the job that will not sponsor', !(await titles()).includes('Frontend Engineer'), await titles());
  await after(() => app.click('[data-tog="hideAgency"]'));
  expect('Hide agencies drops the staffing agency job', !(await titles()).includes('Full Stack Engineer'), await titles());
  expect('Reset filters counts what changed', /Reset filters \(5\)/.test(await app.locator('#f-reset').innerText()), await app.locator('#f-reset').innerText());
  await app.click('#f-q'); await app.keyboard.type('fastapi'); await app.waitForTimeout(500);
  expect('Search in results narrows as you type and keeps the cursor', JSON.stringify(await titles()) === '["Software Engineer, New Grad"]' && await app.evaluate(() => document.activeElement?.id) === 'f-q', await titles());
  await settle(app); await shot(app, 'e2e-72-jobs-filtered.png');
  await app.fill('#f-q', ''); await app.waitForTimeout(500);
  await after(() => app.selectOption('#f-sort', 'newest'));
  t = await titles();
  expect('Newest orders by date', t[0] === 'Software Engineer' && t.at(-1) !== 'Software Engineer', t);
  expect('no filter change asked the boards again', hits.lever === boardCalls, { before: boardCalls, after: hits.lever });
  await app.click('#f-reset'); await app.waitForTimeout(500);
  expect('Reset filters brings back the defaults', await count() === 3 && await app.locator('#f-reset').isHidden(), await count());
  await after(() => app.selectOption('#f-sort', 'match'));

  // ---- A new job title searches again ----
  await app.click('#js-add'); await app.keyboard.type('founding engineer'); await app.keyboard.press('Enter');
  await app.waitForFunction(() => document.querySelector('#fd-go') && !document.querySelector('#fd-go .spin'), null, { timeout: 15000 });
  await app.waitForTimeout(600);
  expect('adding a job title runs Find jobs again', hits.lever === boardCalls + 1, hits.lever);
  await app.click('#js-more'); await app.waitForSelector('[data-rmrole="founding engineer"]');
  expect('and shows it as a chip', (await app.locator('.rchip').allInnerTexts()).map(flat).includes('founding engineer'), await app.locator('.rchip').allInnerTexts());
  await app.locator('[data-rmrole="founding engineer"]').click();
  await app.waitForTimeout(800);
  expect('removing it searches again', hits.lever === boardCalls + 2, hits.lever);

  // ---- Phone and dark ----
  await app.setViewportSize({ width: 390, height: 844 }); await settle(app);
  await shot(app, 'e2e-73-jobs-mobile.png');
  const overflow = await app.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect('no sideways scroll on a phone', overflow <= 0, overflow);
  await app.setViewportSize({ width: 1360, height: 900 });
  await app.evaluate(() => { document.documentElement.dataset.theme = 'dark'; }); await settle(app);
  await shot(app, 'e2e-74-jobs-dark.png');
  await app.evaluate(() => { document.documentElement.dataset.theme = 'light'; });

  // ---- Create resume from a row ----
  await app.locator('.fd-row', { hasText: 'Software Engineer, New Grad' }).locator('[data-create]').click();
  await app.waitForURL(/#\/agent\/lv%3A/);
  await app.waitForSelector('#d-approve', { timeout: 30000 });
  await app.click('.tabs [data-t="log"]');
  const steps = flat(await app.locator('.lg').first().innerText());
  expect('Create resume opens the Agent session with a resume to review', /Resume ready for your review/.test(steps), steps.slice(-300));

  // ---- Settings: the background rules ----
  await app.evaluate(() => { location.hash = '#/profile/settings'; });
  await app.waitForSelector('#s-search');
  const card = flat(await app.locator('#s-search').innerText());
  expect('Settings, Job search holds the excluded words and the companies to skip', /Words that rule a job title out/.test(card) && /Companies to skip/.test(card), card.slice(0, 200));
  expect('the career pages list is folded away, with its count', /Company career pages searched \(3\)/.test(card) && !(await app.locator('#c-boards').isVisible()), card);
  await settle(app); await app.locator('#s-search').evaluate(el => el.closest('.card').scrollIntoView({ block: 'center' }));
  await shot(app, 'e2e-75-settings-job-search.png');
  expect('no console errors', errors.length === 0, errors);
} finally {
  await browser.close();
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
