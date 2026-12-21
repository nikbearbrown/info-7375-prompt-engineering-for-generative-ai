// Extension checks that run in Node: background.js is loaded against a stub chrome object that accepts any call.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const stub = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : stub), apply: () => stub });
globalThis.chrome = stub;
const { fromApp, allowed, PAGE_OPS, ATS, handoffError, pdfIntact, MAX_PDF, cleanProfile, cleanFacts, cleanSync, cleanInbox, INBOX_MS } = await import('../proxa-extension/background.js');
const { MASTER, JOB } = await import('./fixtures.js');
const { profileFields } = await import('../proxa-web/js/core/profile.js');
const plain = x => JSON.parse(JSON.stringify(x));

// S12 (2026-12-20): the hosted github.io copy is never trusted. vrajesh-works.github.io is one origin shared by every
// Pages site of that account, so any of them could script a same-origin frame of the app and drive the extension.
test('S1 only the Proxa app origins may call page ops', () => {
  for (const url of ['http://localhost:8080/app/', 'https://proxafor.me/app/#/home']) assert.ok(fromApp({ url }), url);
  // C18i: the landing and privacy pages are not the app.
  for (const url of ['https://proxafor.me/', 'https://proxafor.me/privacy.html', 'http://localhost:8080/', 'https://proxafor.me/apps/', 'http://localhost:3000/', 'http://127.0.0.1:8080/', 'https://proxafor.me.evil.com/', 'http://proxafor.me/', 'https://www.evil.com/proxafor.me/', 'https://vrajesh-works.github.io/proxa/', 'https://vrajesh-works.github.io/', 'https://vrajesh-works.github.io/agent-proxa/app/',
    'https://evil.com/?x=http://localhost:8080/', 'not a url', undefined]) assert.ok(!fromApp({ url }), String(url));
});
// C8e: the extension's own pages may use every op (the side panel's stageJob, status, setKey...), also when opened as a
// tab; Chrome sets sender.url. A tab that is not the extension may use only page ops, and only from the app.
test('C8e every op from the extension\'s own pages; page ops only from the app; nothing else', () => {
  const self = { id: 'ext', base: 'chrome-extension://ext/' };
  assert.ok(allowed({ id: 'ext', url: 'chrome-extension://ext/sidepanel.html' }, 'stageJob', self), 'side panel');
  assert.ok(allowed({ id: 'ext', url: 'chrome-extension://ext/sidepanel.html', tab: { id: 3 } }, 'status', self), 'side panel opened as a tab');
  assert.ok(allowed({ id: 'ext', url: 'https://proxafor.me/app/', tab: { id: 1 } }, 'sync', self), 'the app, a page op');
  assert.ok(!allowed({ id: 'ext', url: 'https://proxafor.me/app/', tab: { id: 1 } }, 'stageJob', self), 'the app, a panel op');
  assert.ok(!allowed({ id: 'ext', url: 'https://evil.example/', tab: { id: 2 } }, 'ping', self), 'any other site');
  assert.ok(!allowed({ id: 'other', url: 'chrome-extension://other/x.html' }, 'stageJob', self), 'another extension');
  assert.ok(!allowed({ id: 'ext', url: 'https://evil.example/?chrome-extension://ext/', tab: { id: 2 } }, 'stageJob', self), 'an address that only mentions the extension');
  assert.ok(!allowed({ id: 'ext' }, 'stageJob', self), 'no address');
});

// C6c changed this test (2026-12-20): it used to forbid running scripts in pages. Autofill needs `scripting`, but
// job sites stay optional permissions the user grants in Chrome's own prompt; the only standing host is the Claude API.
// C7b changed it again (2026-12-20): the optional permission covers any https site, requested at the user's first click
// on Fill or Draft answers. Standing access is still the Claude API only, and there is still no content script on job sites.
// C13b changed it (2026-12-20): the API key path is gone, so the Claude API host permission is gone too.
test('C7b the extension has no standing host access; job sites only through optional permissions', () => {
  const m = JSON.parse(readFileSync(new URL('../proxa-extension/manifest.json', import.meta.url)));
  assert.deepEqual(m.permissions.sort(), ['nativeMessaging', 'scripting', 'sidePanel', 'storage']);
  assert.ok(!m.host_permissions?.length, 'C13b: no API key path, so no standing host at all');
  assert.deepEqual(m.optional_host_permissions, ['https://*/*']);
  assert.deepEqual(ATS, ['https://boards.greenhouse.io/*', 'https://job-boards.greenhouse.io/*', 'https://jobs.lever.co/*', 'https://jobs.ashbyhq.com/*'], 'the hosts whose formUrl the extension trusts (C6b)');
  assert.deepEqual(m.content_scripts.flatMap(c => c.matches), ['http://localhost:8080/app/*', 'https://proxafor.me/app/*'], 'C18i: the app pages only');
  assert.deepEqual([...PAGE_OPS].sort(), ['ask', 'events', 'forget', 'handoff', 'inbox', 'ping', 'signinPage', 'sync', 'unstage'], 'C8e, C13c, C13d');
  const bridgeOps = readFileSync(new URL('../proxa-extension/bridge.js', import.meta.url), 'utf8').match(/OPS = new Set\(\[([^\]]*)\]/)[1];
  assert.deepEqual(bridgeOps.match(/'(\w+)'/g).map(s => s.slice(1, -1)).sort(), [...PAGE_OPS].sort());
});

test('C6c the extension accepts only a fresh, bounded PDF handoff', () => {
  const now = Date.now();
  const ok = { jobId: 'gh:acme:1', validUntil: now + 3600e3, pdf: { base64: 'JVBERi0xLjQK', name: 'r.pdf' }, fields: {} };
  assert.equal(handoffError(ok, now), '');
  assert.equal(handoffError({ ...ok, jobId: '' }, now), 'no job');
  assert.equal(handoffError({ ...ok, validUntil: now - 1 }, now), 'expired');
  assert.equal(handoffError({ ...ok, validUntil: now + 25 * 3600e3 }, now), 'too long');
  assert.equal(handoffError({ ...ok, pdf: { base64: btoa('<html>') } }, now), 'not a PDF');
  assert.equal(handoffError({ ...ok, pdf: { base64: 'JVBERi0x' + 'A'.repeat(Math.ceil(MAX_PDF * 4 / 3)) } }, now), 'too large');
  assert.equal(handoffError(null, now), 'no job');
});

// Security review of de0df06 (2026-12-20): the extension recomputes the PDF's SHA-256 instead of trusting the page's.
test('C6c the extension refuses a handoff whose PDF does not match its SHA-256', async () => {
  const b64 = btoa('%PDF-1.4 fixture');
  const sha = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('%PDF-1.4 fixture')))].map(x => x.toString(16).padStart(2, '0')).join('');
  assert.equal(await pdfIntact({ base64: b64, sha256: sha }), true);
  assert.equal(await pdfIntact({ base64: b64, sha256: sha.replace(/^./, c => (c === '0' ? '1' : '0')) }), false);
  assert.equal(await pdfIntact({ base64: btoa('%PDF-1.4 swapped'), sha256: sha }), false);
  assert.equal(await pdfIntact({ base64: b64 }), false);
});

// C7c: what the extension stores for drafting and filling is rebuilt from known fields with caps, never kept as sent.
test('C7c the stored profile and facts keep known fields only, capped', () => {
  const p = profileFields(MASTER, { authorized: 'yes', salary: '$120,000' });
  assert.deepEqual(plain(cleanProfile(p)), plain(p), 'a real profile passes through unchanged');
  const bad = cleanProfile({ ...p, evil: '<script>', salary: 'x'.repeat(999), experience: [{ company: 'A', start: { month: 13, year: 2026 }, end: { month: 2, year: '2027' }, current: 'yes', extra: 1 }], skills: 'Python' });
  assert.ok(!('evil' in bad));
  assert.equal(bad.salary.length, 200);
  assert.deepEqual(plain(bad.experience), [{ company: 'A', title: '', location: '', dates: '', start: { year: 2026 }, end: { month: 2 }, current: false }]);
  assert.deepEqual(bad.skills, []);
  assert.equal(cleanProfile(null).experience.length, 0);

  const f = cleanFacts({ master: MASTER, job: { title: JOB.title, company: JOB.company, description: JOB.description } });
  assert.deepEqual(plain(f.master), plain(MASTER), 'a real master passes through unchanged');
  assert.deepEqual(plain(f.job), { title: JOB.title, company: JOB.company, description: JOB.description });
  const g = cleanFacts({ master: { ...MASTER, extra: 1, experience: [{ id: 'e1', company: 'A', bullets: [{ id: 'b', text: 'y'.repeat(5000), more: 1 }] }] }, job: { description: 'd'.repeat(50000) } });
  assert.ok(!('extra' in g.master));
  assert.equal(g.master.experience[0].bullets[0].text.length, 1000);
  assert.ok(!('more' in g.master.experience[0].bullets[0]));
  assert.equal(g.job.description.length, 20000);
  assert.deepEqual(plain(cleanFacts(undefined).master.experience), []);
});

// C8c, C8d: the synced master and criteria, and the one pending job, are rebuilt from known fields with caps.
test('C8c the synced master, criteria and banned words keep known fields only', () => {
  const s1 = cleanSync({ master: MASTER, criteria: { roles: 'software engineer', exclude: 'senior', skipCompanies: 'Epic', hours: 72, maxYears: 3, usOnly: true, skipDefense: false, minSkills: 2, boards: 'x', evil: 1 }, bannedWords: 'leveraged', extra: 1 }, 'https://proxafor.me');
  assert.deepEqual(plain(s1.master), plain(MASTER));
  assert.deepEqual(plain(s1.criteria), { roles: 'software engineer', exclude: 'senior', skipCompanies: 'Epic', hours: 72, maxYears: 3, usOnly: true, skipDefense: false, minSkills: 2 });
  assert.equal(s1.bannedWords, 'leveraged');
  assert.equal(s1.app, 'https://proxafor.me');
  assert.ok(!('extra' in s1));
  const s2 = cleanSync({ master: MASTER, criteria: { roles: 'r'.repeat(5000), hours: 'lots', usOnly: 'yes' } }, 'https://proxafor.me');
  assert.equal(s2.criteria.roles.length, 2000);
  assert.ok(!('hours' in s2.criteria) && !('usOnly' in s2.criteria));
  assert.equal(cleanSync({}, 'https://proxafor.me'), null, 'no master, nothing to keep');
});

test('C8d the pending job keeps known fields, an https address and a real description only', () => {
  const now = Date.now();
  const j = { title: 'Software Engineer', company: 'Acme', location: 'Boston', description: 'd'.repeat(400), url: 'https://careers.acme.example/jobs/42', posted: now - 1000, from: 'jsonld', evil: 1 };
  const c = cleanInbox(j, now);
  assert.deepEqual(plain(c), { title: 'Software Engineer', company: 'Acme', location: 'Boston', description: 'd'.repeat(400), url: 'https://careers.acme.example/jobs/42', posted: now - 1000, from: 'jsonld', until: now + INBOX_MS });
  assert.equal(INBOX_MS, 3600e3);
  assert.equal(cleanInbox({ ...j, url: 'http://x.example/' }, now), null);
  assert.equal(cleanInbox({ ...j, url: 'javascript:alert(1)' }, now), null);
  assert.equal(cleanInbox({ ...j, description: 'short' }, now), null);
  assert.equal(cleanInbox({ ...j, title: '' }, now), null);
  assert.equal(cleanInbox({ ...j, description: 'd'.repeat(50000) }, now).description.length, 30000);
  assert.equal(cleanInbox({ ...j, from: 'other', posted: 'soon' }, now).from, 'page');
  assert.ok(!('posted' in cleanInbox({ ...j, posted: 'soon' }, now)));
});
