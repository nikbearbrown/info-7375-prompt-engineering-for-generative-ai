// E2E: the real unpacked Proxa extension in Chromium. App (demo) -> approve -> Autofill -> extension storage -> side panel
// lists it -> Refuse removes it. The fill itself needs Chrome's permission prompt, so it is checked on the fixture form.
import { pathToFileURL as toUrl } from 'node:url';
const { chromium } = await import(process.env.PLAYWRIGHT_CORE ? toUrl(process.env.PLAYWRIGHT_CORE).href : 'playwright-core');
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const EXT = 'C:/NEU course/PEAI/proxa/proxa-extension';
const OUT = 'C:/NEU course/PEAI/assignment details/.playwright-mcp/';
const exe = process.env.LOCALAPPDATA + '/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const ctx = await chromium.launchPersistentContext(mkdtempSync(join(tmpdir(), 'pxe-')), {
  executablePath: exe, headless: false, viewport: { width: 1280, height: 900 },
  args: ['--headless=new', `--disable-extensions-except=${EXT}`, `--load-extension=${EXT}`],
});
const log = (...a) => console.log(...a);
try {
  let [sw] = ctx.serviceWorkers(); if (!sw) sw = await ctx.waitForEvent('serviceworker');
  const extId = new URL(sw.url()).host;
  log('extension', extId, await sw.evaluate(() => chrome.runtime.getManifest().version));
  const page = await ctx.newPage();
  page.on('console', m => m.type() === 'error' && log('console error:', m.text()));
  await page.goto('http://localhost:8080/app/#/home?demo=1');
  await page.waitForTimeout(3000);
  await page.evaluate(async () => {
    const db = await import('/js/db.js');
    const m = (await db.kvGet('master')).master;
    const t = { summary: m.summary, experience: m.experience.map(e => ({ id: e.id, bullets: e.bullets.slice(0, 2).map(b => ({ src: b.id, text: b.text })) })), projects: [], skills: m.skills.slice(0, 5) };
    await db.jobPut({ id: 'lv:acme:abc-123', company: 'Acme', title: 'Software Engineer, New Grad', location: 'Boston, MA', url: 'https://jobs.lever.co/acme/abc-123',
      description: 'We build with Python and React.', status: 'ready', tailored: t, problems: [], matched: ['Python', 'React'], provider: 'replay', added: Date.now() });
  });
  await page.goto('http://localhost:8080/app/#/job/lv%3Aacme%3Aabc-123');
  await page.waitForSelector('#d-approve');
  await page.waitForTimeout(800);
  log('before approve: autofill disabled =', await page.isDisabled('#d-fill'));
  await page.click('#d-approve');
  await page.waitForTimeout(800);
  log('after approve: autofill disabled =', await page.isDisabled('#d-fill'), '| title:', await page.getAttribute('#d-fill', 'title'));
  const [popup] = await Promise.all([ctx.waitForEvent('page', { timeout: 10000 }).catch(() => null), page.click('#d-fill')]);
  await page.waitForTimeout(800);
  log('opened form tab:', popup ? popup.url() : 'none');
  log('toast:', await page.locator('.toast').last().innerText().catch(() => ''));
  const fills = (await sw.evaluate(() => chrome.storage.local.get('fills'))).fills || {};
  const r = fills['lv:acme:abc-123'];
  log('staged in extension:', Object.keys(fills), r && { formUrl: r.formUrl, pdf: r.pdf.name, pdfBytes: Math.round(r.pdf.base64.length * 3 / 4), sha256: r.pdf.sha256.slice(0, 12), fields: r.fields, hoursValid: ((r.validUntil - Date.now()) / 3600e3).toFixed(2) });
  await page.screenshot({ path: OUT + 'e2e-26-autofill-sent.png' });
  if (popup) await popup.close();

  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 380, height: 760 });
  await panel.goto(`chrome-extension://${extId}/sidepanel.html`);
  await panel.waitForTimeout(1500);
  log('side panel autofill card:', (await panel.locator('#fill').innerText()).replace(/\s+/g, ' ').slice(0, 300));
  await panel.screenshot({ path: OUT + 'e2e-27-sidepanel-autofill.png', fullPage: true });
  // Fill on a tab that is not the job's form: refused before any script runs.
  await panel.click('[data-fill="0"]').catch(e => log('click failed', e.message));
  await panel.waitForTimeout(1500);
  log('fill on a non-form tab:', (await panel.locator('#fill-st').innerText().catch(() => '')).replace(/\s+/g, ' '));

  await page.bringToFront();
  await page.click('#d-refuse');
  await page.waitForTimeout(1000);
  const after = (await sw.evaluate(() => chrome.storage.local.get('fills'))).fills || {};
  log('after Refuse, staged:', Object.keys(after));
  await panel.waitForTimeout(500);
  log('side panel after refuse:', (await panel.locator('#fl').innerText()).replace(/\s+/g, ' '));
} finally {
  await ctx.close();
}
