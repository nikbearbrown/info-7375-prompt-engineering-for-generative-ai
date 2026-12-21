// C12 E2E: the whole pipeline in the real app, in Chromium, on localhost. The local test sign-in (#/home?e2e=1, C12e)
// uses the labelled Replay model, so no Google account and no Claude are needed. The Lever and Ashby answers for two
// fictional companies (Acme Labs, Globex) are invented here and served by Chromium's request routing.
// Flow: Home -> Profile, master resume -> Jobs, Find jobs -> Create resume -> Agent session log -> Approve -> Chat ->
// Tracker, Applied -> Home's queue. Plus the old addresses, the sign-in page and phone and dark screenshots.
//
// Run: npm run serve (port 8080), then
//   PLAYWRIGHT_CORE=<path to playwright-core/index.mjs> node evidence/e2e/pipeline-e2e.mjs
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? pathToFileURL(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
const HERE = fileURLToPath(new URL('.', import.meta.url));
const EXE = process.env.CHROME || `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1255/chrome-win64/chrome.exe`;
const APP = 'http://localhost:8080/app/';
const now = Date.now(), H = 3600e3;
const lever = (id, text, desc, ago) => ({ id, text, categories: { location: 'Boston, MA' }, hostedUrl: `https://jobs.lever.co/acme-labs/${id}`, createdAt: now - ago * H, descriptionPlain: desc, lists: [] });
const LEVER = [
  lever('l1', 'Software Engineer, New Grad', 'You will build Python and FastAPI services with a React front end in TypeScript, on PostgreSQL and AWS.', 5),
  lever('l2', 'Backend Engineer', 'We write Python and Go services on Kubernetes, with Kafka and PostgreSQL.', 2),
];
const ASHBY = { jobs: [
  { id: 'a1', title: 'Full Stack Engineer', location: 'Boston, MA', jobUrl: 'https://jobs.ashbyhq.com/globex/a1', publishedAt: new Date(now - 8 * H).toISOString(), descriptionPlain: 'React and Node.js with TypeScript, a GraphQL API, shipped in Docker.' },
  { id: 'a2', title: 'Senior Software Engineer', location: 'Boston, MA', jobUrl: 'https://jobs.ashbyhq.com/globex/a2', publishedAt: new Date(now - 3 * H).toISOString(), descriptionPlain: 'Python and React.' },
] };

const browser = await chromium.launch({ executablePath: EXE, headless: true });
const ctx = await browser.newContext({ viewport: { width: 1360, height: 860 } });
ctx.setDefaultTimeout(20000);
const json = body => r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(body), headers: { 'access-control-allow-origin': '*' } });
await ctx.route('https://api.lever.co/**', json(LEVER));
await ctx.route('https://api.ashbyhq.com/**', json(ASHBY));
const log = (...a) => console.log(...a);
const flat = s => s.replace(/\s+/g, ' ').trim();
let failures = 0;
const expect = (what, ok, got) => { if (!ok) failures++; log(`${ok ? 'PASS' : 'FAIL'} ${what}${ok ? '' : ` (got ${JSON.stringify(got)})`}`); };
const errors = [];
const settle = async page => { await page.waitForTimeout(450); };
const shot = (page, name, o = {}) => page.screenshot({ path: join(HERE, name), ...o });

try {
  const app = await ctx.newPage();
  app.on('pageerror', e => errors.push(e.message));
  // Google's sign-in script logs this when http://localhost:8080 is not an authorized origin of the client ID:
  // Google Cloud setup, not the app. The test signs in with the local test account.
  app.on('console', m => m.type() === 'error' && !/Failed to load resource|GSI_LOGGER]: The given origin is not allowed/.test(m.text()) && errors.push(m.text()));

  // Sign-in page: Google only, no demo.
  await app.goto(APP);
  await app.waitForSelector('.auth-card');
  const authText = flat(await app.locator('.auth-card').innerText());
  expect('the sign-in page offers Google only, no demo account', !/demo/i.test(authText) && /Sign in to Proxa/.test(authText), authText);
  await settle(app); await shot(app, 'e2e-50-sign-in.png');

  // Local test sign-in, then Home.
  await app.goto(`${APP}#/home?e2e=1`); await app.reload();
  await app.waitForSelector('.nav[data-n="agent"]');
  const navs = await app.locator('.side .nav').allInnerTexts();
  expect('five tabs: Home, Jobs, Agent, Tracker, Profile', JSON.stringify(navs.map(flat)) === JSON.stringify(['Home', 'Jobs', 'Agent', 'Tracker', 'Profile']), navs);
  await app.waitForSelector('.setup');
  expect('Home asks to finish setting up, master first', /Add your master resume/.test(await app.locator('.setup').innerText()), await app.locator('.setup').innerText());
  expect('test mode is labelled', /Test mode/.test(await app.locator('#demobar').innerText()), await app.locator('#demobar').innerText());

  // Old addresses go to their new place.
  for (const [from, to] of [['#/feed', '#/jobs'], ['#/run', '#/jobs'], ['#/settings', '#/profile/settings'], ['#/master', '#/profile/master']]) {
    await app.evaluate(h => { location.hash = h; }, from);
    await app.waitForFunction(t => location.hash === t, to);
    expect(`${from} goes to ${to}`, true);
  }

  // Profile, master resume from the sample.
  await app.evaluate(() => { location.hash = '#/profile/master'; });
  await app.waitForSelector('#m-sample');
  await app.click('#m-sample'); await app.click('#m-read');
  await app.waitForSelector('#e-ok', { timeout: 30000 });
  await app.click('#e-ok');
  await app.waitForSelector('#m-edit');
  expect('the master resume is confirmed inside Profile', /Confirmed/.test(await app.locator('#pbody').innerText()), '');
  const ptabs = await app.locator('.ptabs a').allInnerTexts();
  expect('Profile holds Master resume, Application answers, Models, Settings', JSON.stringify(ptabs.map(flat)) === JSON.stringify(['Master resume', 'Application answers', 'Models', 'Settings']), ptabs);
  await settle(app); await shot(app, 'e2e-51-profile-master.png');

  // Jobs: search settings, Find jobs.
  // The company career pages searched are a background setting: Profile, Settings, Job search (C14c).
  await app.evaluate(() => { location.hash = '#/profile/settings'; });
  await app.click('.s-adv summary');
  await app.fill('#c-boards', 'lever:acme-labs, ashby:globex');
  await app.locator('#c-boards').dispatchEvent('change', { bubbles: true });
  await app.waitForTimeout(300);
  await app.click('.nav[data-n="jobs"]');
  await app.click('#fd-go');
  await app.waitForSelector('.fd-row', { timeout: 30000 });
  const titles = await app.locator('.fd-title').allInnerTexts();
  expect('Jobs ranks the matches, best first, without the senior title', titles[0] === 'Software Engineer, New Grad' && titles.length === 3 && !titles.some(t => /Senior/.test(t)), titles);
  expect('every match offers Create resume', (await app.locator('[data-create]').count()) === 3, await app.locator('[data-create]').count());
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await app.mouse.move(0, 0); await settle(app); await shot(app, 'e2e-52-jobs.png');

  // Create resume: the Agent session records each step.
  await app.locator('.fd-row').nth(0).locator('[data-create]').click();
  await app.waitForURL(/#\/agent\/lv%3A/);
  await app.waitForSelector('#d-approve', { timeout: 30000 });
  await app.click('.tabs [data-t="log"]');
  const steps = flat(await app.locator('.lg').first().innerText());
  log('log:', steps.slice(0, 400));
  expect('the log shows start, overlap, prompt, answer, check and result in order',
    ['Started for Software Engineer, New Grad', 'Skill overlap 100%', 'Asked the Replay model to write the resume', 'The Replay model answered', 'Truthfulness check passed', 'Resume ready for your review'].every((t, i, a) => steps.indexOf(t) >= 0 && (i === 0 || steps.indexOf(t) > steps.indexOf(a[i - 1]))), steps);
  await app.locator('.lg-d summary').first().click();
  expect('the exact prompt sent can be opened', /MASTER RESUME/.test(await app.locator('.lg-d').first().innerText()), '');
  await settle(app); await shot(app, 'e2e-53-agent-log.png');

  // Approve: recorded in the log; Apply with autofill needs the extension.
  await app.click('#d-approve');
  await app.waitForSelector('.banner.info');
  await app.click('.tabs [data-t="log"]');
  expect('approval is a step in the session', /You approved the resume/.test(await app.locator('.lg').first().innerText()), '');
  expect('Apply with autofill waits for the extension', await app.locator('#d-fill').isDisabled() && /Install the Proxa extension/.test(await app.locator('.detail').innerText()), '');

  // Chat inside the session.
  await app.click('.tabs [data-t="chat"]');
  await app.click('.ch-sugg [data-q="What should I highlight?"]');
  await app.waitForSelector('.ch-msg:not(.me):not(.wait)', { timeout: 30000 });
  const reply = flat(await app.locator('.ch-msg:not(.me):not(.wait)').first().innerText());
  expect('the chat answers from the master and labels the Replay model', /Built a FastAPI service/.test(reply) && /Replay model, a seeded stand-in/.test(reply), reply);
  await settle(app); await shot(app, 'e2e-54-agent-chat.png');

  // Agent list.
  await app.click('.nav[data-n="agent"]');
  await app.waitForSelector('.ag-row');
  expect('Agent lists the session with its last step', /Software Engineer, New Grad/.test(await app.locator('.ag-row').first().innerText()), '');

  // Tracker: which resume, then Applied, recorded in the session.
  await app.click('.nav[data-n="tracker"]');
  await app.waitForSelector('.tk-card');
  expect('the tracker card says which resume and links to its session', /View resume/.test(await app.locator('.tk-card').first().innerText()) && (await app.locator('.tk-res').first().getAttribute('href')).startsWith('#/agent/'), '');
  await app.locator('.tk-card .tk-move').first().selectOption('applied');
  await app.waitForTimeout(600);
  await settle(app); await shot(app, 'e2e-55-tracker.png');
  const job = await app.evaluate(async () => (await import('/js/db.js')).jobGet('lv:acme-labs:l1'));
  expect('the move to Applied is a step in the session', job.sessions.at(-1).steps.some(s => /moved it to Applied/.test(s.text)), job.sessions.at(-1).steps.map(s => s.text));

  // Home: the queue and the stage counts.
  await app.click('.nav[data-n="home"]');
  await app.waitForSelector('.pipe');
  const tiles = flat(await app.locator('.pipe').innerText());
  expect('Home counts matches and applied', /Matches 3/.test(tiles) && /Applied 1/.test(tiles), tiles);
  await settle(app); await shot(app, 'e2e-56-home.png');

  // Dark and phone.
  await app.evaluate(() => { document.documentElement.dataset.theme = 'dark'; location.hash = `#/agent/${encodeURIComponent('lv:acme-labs:l1')}`; });
  await app.waitForSelector('#d-approve');
  await app.click('.tabs [data-t="log"]');
  await settle(app); await shot(app, 'e2e-57-agent-dark.png');
  await app.evaluate(() => { document.documentElement.dataset.theme = 'light'; location.hash = '#/jobs'; });
  await app.setViewportSize({ width: 390, height: 844 });
  await app.waitForSelector('.fd-row');
  await app.evaluate(() => document.querySelector('.toasts')?.remove()); await settle(app); await shot(app, 'e2e-58-jobs-mobile.png');
  await app.evaluate(() => { location.hash = '#/home'; });
  await app.waitForSelector('.pipe');
  await settle(app); await shot(app, 'e2e-59-home-mobile.png');
  const overflow = await app.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect('no sideways scroll on a phone', overflow <= 0, overflow);
  expect('no console errors', errors.length === 0, errors);
} finally {
  await browser.close();
}
log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exitCode = failures ? 1 : 0;
