// C8 (docs/CONTRACT.md): the job page panel. Written before job.js, core/match.js, core/skills.js and tailorOne.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { MASTER, GOOD, clone } from './fixtures.js';
import { fit } from '../proxa-web/js/core/match.js';
import { SKILLS } from '../proxa-web/js/core/skills.js';
import { tailorOne, runLoop } from '../proxa-web/js/core/agent.js';

const plain = x => JSON.parse(JSON.stringify(x));
const ctx = vm.createContext({ URL });
vm.runInContext(readFileSync(new URL('../proxa-extension/job.js', import.meta.url), 'utf8'), ctx);
const readJob = ctx.proxaReadJob;

const DESC = '<p>Acme builds payment APIs. You will write Python and FastAPI services, a React front end on TypeScript, and run them on AWS with Kubernetes and Terraform.</p><ul><li>1+ years of experience</li><li>Go is a plus</li></ul><p>We value clear writing &amp; ownership.</p>';
const POSTING = { '@context': 'https://schema.org', '@type': 'JobPosting', title: 'Software Engineer, New Grad', datePosted: '2026-12-18',
  hiringOrganization: { '@type': 'Organization', name: 'Acme' }, jobLocation: { '@type': 'Place', address: { addressLocality: 'Boston', addressRegion: 'MA', addressCountry: 'US' } }, description: DESC };
const snap = (o = {}) => ({ url: 'https://careers.acme.example/jobs/42', title: 'Software Engineer, New Grad | Acme', h1: 'Software Engineer, New Grad', siteName: '', ogTitle: '', jsonld: [], text: '', ...o });

// ---- C8a readJob ----
test('C8a readJob prefers a schema.org JobPosting, with the HTML removed', () => {
  const j = plain(readJob(snap({ jsonld: [JSON.stringify(POSTING)] })));
  assert.equal(j.title, 'Software Engineer, New Grad');
  assert.equal(j.company, 'Acme');
  assert.equal(j.location, 'Boston, MA, US');
  assert.equal(j.url, 'https://careers.acme.example/jobs/42');
  assert.equal(j.from, 'jsonld');
  assert.equal(j.posted, Date.parse('2026-12-18'));
  assert.ok(j.description.startsWith('Acme builds payment APIs.'));
  assert.ok(j.description.includes('clear writing & ownership'));
  assert.ok(j.description.includes('\n- 1+ years of experience'), 'list items keep a bullet');
  assert.ok(!/[<>]/.test(j.description), 'no tags left');
});

test('C8a readJob finds a JobPosting inside @graph or a list, and skips other or broken JSON-LD', () => {
  const graph = JSON.stringify({ '@context': 'https://schema.org', '@graph': [{ '@type': 'WebPage', name: 'x' }, POSTING] });
  assert.equal(readJob(snap({ jsonld: ['{not json', JSON.stringify({ '@type': 'Organization', name: 'Acme' }), graph] })).company, 'Acme');
  assert.equal(readJob(snap({ jsonld: [JSON.stringify([{ '@type': 'BreadcrumbList' }, { ...POSTING, '@type': ['JobPosting'] }])] })).title, 'Software Engineer, New Grad');
  assert.equal(readJob(snap({ jsonld: [JSON.stringify({ ...POSTING, hiringOrganization: 'Acme Corp' })] })).company, 'Acme Corp', 'organization as plain text');
});

test('C8a readJob falls back to the page itself and says so', () => {
  const text = 'About the role. '.repeat(20) + 'You will build Python services.';
  const j = plain(readJob(snap({ siteName: 'Acme Careers', text })));
  assert.equal(j.from, 'page');
  assert.equal(j.title, 'Software Engineer, New Grad');
  assert.equal(j.company, 'Acme Careers');
  assert.equal(j.description, text);
  assert.equal(readJob(snap({ h1: '', ogTitle: 'Backend Engineer', text })).title, 'Backend Engineer');
  assert.equal(readJob(snap({ text })).company, 'careers.acme.example', 'no site name: the host');
});

test('C8a readJob: a short description, no title, or a non-https page is not a job', () => {
  assert.equal(readJob(snap({ text: 'Sign in to continue.' })), null);
  assert.equal(readJob(snap({ jsonld: [JSON.stringify({ ...POSTING, description: 'Short.' })], text: '' })), null);
  assert.equal(readJob(snap({ h1: '', ogTitle: '', title: '', text: 'x '.repeat(300) })), null);
  assert.equal(readJob(snap({ url: 'http://careers.acme.example/jobs/42', jsonld: [JSON.stringify(POSTING)] })), null);
});

test('C8a readJob caps what it keeps', () => {
  const long = 'Python '.repeat(10000);
  const j = readJob(snap({ jsonld: [JSON.stringify({ ...POSTING, title: 'T'.repeat(500), description: long })] }));
  assert.ok(j.title.length <= 200);
  assert.ok(j.description.length <= 30000);
});

// ---- C8b fit ----
const job = (o = {}) => ({ title: 'Software Engineer, New Grad', company: 'Acme', location: 'Boston, MA', description: DESC.replace(/<[^>]+>/g, ' '), ...o });

test('C8b fit: matched master skills, missing listed skills, and the overlap score', () => {
  const f = plain(fit(job(), MASTER));
  assert.deepEqual(f.matched, ['Python', 'FastAPI', 'React', 'TypeScript', 'AWS']);
  assert.deepEqual(f.missing.sort(), ['Go', 'Kubernetes', 'Terraform']);
  assert.equal(f.score, Math.round(100 * 5 / 8));
  assert.equal(f.reason, '');
  assert.ok(f.flags.includes('1+ yrs'));
});

test('C8b fit: a skill anywhere in the master text is not missing, and aliases count', () => {
  const m = clone(MASTER);
  m.experience[1].bullets.push({ id: 'e2b3', text: 'Ran services on Kubernetes' });
  m.skills = m.skills.map(s => (s === 'PostgreSQL' ? 'Postgres' : s));
  const f = fit(job({ description: 'We use Kubernetes, PostgreSQL and Terraform with Python.' }), m);
  assert.deepEqual([...f.missing], ['Terraform']);
  assert.ok(![...f.missing].includes('PostgreSQL'), 'Postgres in the master covers PostgreSQL');
});

test('C8b fit: short skills match only in their exact case; no listed skill means no score', () => {
  assert.ok(![...fit(job({ description: 'Ready to go fast with Python and a long description.' }), MASTER).missing].includes('Go'));
  const none = fit(job({ description: 'We are a friendly team that values kindness.' }), MASTER);
  assert.equal(none.score, null);
  assert.deepEqual([...none.matched], []);
});

test('C8b fit: the C5 screens explain a drop; age is not a reason on a page the user opened', () => {
  assert.equal(fit(job({ description: 'Active TS/SCI clearance required. Python.' }), MASTER).reason, 'needs security clearance');
  assert.equal(fit(job({ title: 'Senior Software Engineer' }), MASTER).reason, 'excluded word');
  assert.equal(fit(job({ posted: Date.now() - 30 * 24 * 3600e3 }), MASTER, { hours: 72 }).reason, '');
  assert.equal(fit(job({ posted: undefined }), MASTER, { hours: 72 }).reason, '');
  assert.ok(fit(job({ description: DESC + ' We are unable to sponsor visas.' }), MASTER).flags.includes('No sponsorship'));
});

test('C8b the skills list has no duplicate names or aliases', () => {
  const all = SKILLS.flat().map(s => s.toLowerCase());
  assert.equal(new Set(all).size, all.length);
  assert.ok(SKILLS.length >= 100);
});

test('C8b the extension\'s copies of the matching code are byte for byte the app\'s', () => {
  for (const f of ['finder.js', 'core/criteria.js', 'core/match.js', 'core/skills.js', 'core/trace.js']) {
    const a = readFileSync(new URL(`../proxa-web/js/${f}`, import.meta.url)), e = readFileSync(new URL(`../proxa-extension/${f}`, import.meta.url));
    assert.ok(a.equals(e), `copy proxa-web/js/${f} to proxa-extension/${f}`);
  }
});

// ---- C8d tailorOne, shared with the loop ----
const JOB1 = { id: 'pg:1', title: 'Software Engineer', company: 'Acme', description: 'Python FastAPI React AWS PostgreSQL. '.repeat(10) };
test('C8d tailorOne: one call, the C1 check, and one repair when the first draft fails', async () => {
  const bad = clone(GOOD); bad.summary = 'Engineer who ran Kubernetes for 12 teams.';
  const replies = [JSON.stringify(bad), JSON.stringify(GOOD)], asked = [];
  const r = await tailorOne({ job: JOB1, master: MASTER, ask: async req => { asked.push(req); return replies.shift(); } });
  assert.equal(asked.length, 2);
  assert.equal(r.status, 'ready');
  assert.ok(r.firstProblems.some(p => p.rule === 'new-term'));
  assert.deepEqual(plain(r.problems), []);

  const once = await tailorOne({ job: JOB1, master: MASTER, ask: async () => JSON.stringify(GOOD) });
  assert.equal(once.status, 'ready');
  assert.equal(once.firstProblems, null);

  const still = await tailorOne({ job: JOB1, master: MASTER, ask: async () => JSON.stringify(bad) });
  assert.equal(still.status, 'check-failed');

  let calls = 0;
  const noRepair = await tailorOne({ job: JOB1, master: MASTER, ask: async () => { calls++; return JSON.stringify(bad); }, canRepair: () => false });
  assert.equal(noRepair.status, 'check-failed');
  assert.equal(calls, 1, 'no repair call when the budget has none left');
});

test('C8d tailorOne keeps the first draft when the repair call fails, and reports the error', async () => {
  const bad = clone(GOOD); bad.summary = 'Engineer who ran Kubernetes.';
  let n = 0;
  const r = await tailorOne({ job: JOB1, master: MASTER, ask: async () => { if (n++) throw new Error('network'); return JSON.stringify(bad); } });
  assert.equal(r.status, 'check-failed');
  assert.equal(r.repairError?.message, 'network');
});

test('C8d the loop still tailors through the same path', async () => {
  const saved = [];
  const invoke = async (tool, arg) => ({ search_jobs: () => [JOB1], save_local: rec => { saved.push(rec); }, ask_claude: () => JSON.stringify(GOOD), read_job: () => '' })[tool](arg);
  const r = await runLoop({ criteria: { roles: '', exclude: '', hours: 0, minSkills: 1 }, master: MASTER, invoke });
  assert.equal(saved[0].status, 'ready');
  assert.equal(r.calls, 1);
});
