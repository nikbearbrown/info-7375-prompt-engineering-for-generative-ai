// C6 (docs/CONTRACT.md): the resume file, the handoff to the extension, and the fill script. Written before the code.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { MASTER, GOOD, JOB, clone } from './fixtures.js';
import { renderResume } from '../proxa-web/js/core/render.js';
import { makeProposal, decide, MAX_AGE_MS } from '../proxa-web/js/core/gate.js';
import { resumePdf } from '../proxa-web/js/core/pdf.js';
import { fillFields, handoff, formUrl } from '../proxa-web/js/core/handoff.js';

// pdf.js (vendored, Apache-2.0) reads the PDF back: an independent reader, not our writer.
const pdfjs = await import('../proxa-web/vendor/pdfjs-4.10.38/pdf.min.mjs');
pdfjs.GlobalWorkerOptions.workerSrc = new URL('../proxa-web/vendor/pdfjs-4.10.38/pdf.worker.min.mjs', import.meta.url).href;
async function readPdf(bytes) {
  const doc = await pdfjs.getDocument({ data: bytes.slice(), isEvalSupported: false }).promise;
  let s = '';
  for (let i = 1; i <= doc.numPages; i++) s += (await (await doc.getPage(i)).getTextContent()).items.map(x => x.str).join(' ') + ' ';
  return { pages: doc.numPages, text: s };
}
const ENT = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'" };
const htmlWords = h => h.replace(/<[^>]+>/g, ' ').replace(/&(amp|lt|gt|quot|#39);/g, m => ENT[m]).split(/\s+/).filter(Boolean).map(w => w.toLowerCase());
const pdfWords = t => t.split(/\s+/).filter(w => w && w !== '\u2022').map(w => w.toLowerCase());
const sameWords = async (master, t) => {
  const bytes = resumePdf(master, t);
  assert.ok(bytes instanceof Uint8Array);
  assert.equal(new TextDecoder().decode(bytes.slice(0, 5)), '%PDF-');
  const r = await readPdf(bytes);
  assert.deepEqual(pdfWords(r.text), htmlWords(renderResume(master, t)));
  return r;
};

test('C6a the PDF says exactly what the approved HTML says, in the same order', async () => {
  const r = await sameWords(MASTER, GOOD);
  assert.equal(r.pages, 1);
});

test('C6a a long resume flows onto a second page without losing a word', async () => {
  const m = clone(MASTER);
  const long = 'Reworked the nightly import so that partner files are validated, retried and reported to the owning team before the morning review';
  m.experience = Array.from({ length: 6 }, (_, i) => ({ id: `e${i + 1}`, company: `Company ${i + 1}`, title: 'Engineer', dates: '2020 - 2021', location: 'Boston, MA',
    bullets: Array.from({ length: 8 }, (_, j) => ({ id: `e${i + 1}b${j + 1}`, text: `${long} ${j + 1}` })) }));
  const t = { summary: 'Engineer.', experience: m.experience.map(e => ({ id: e.id, bullets: e.bullets.map(b => ({ src: b.id, text: b.text })) })), projects: [], skills: ['Python'] };
  const r = await sameWords(m, t);
  assert.ok(r.pages >= 2, `expected 2+ pages, got ${r.pages}`);
});

test('C6a PDF syntax characters and Latin accents survive; a character the fonts cannot show throws', async () => {
  const m = clone(MASTER);
  m.name = 'José (Al) Rivera';
  m.experience[0].bullets[0].text = 'Built a parser for C:\\data (and) [brackets] with 100% coverage';
  const t = clone(GOOD); t.experience[0].bullets[0].text = m.experience[0].bullets[0].text;
  await sameWords(m, t);
  m.name = 'Alex 李';
  assert.throws(() => resumePdf(m, GOOD), /cannot show/);
});

test('C6b fillFields takes contact details only from the master', () => {
  const m = { ...clone(MASTER), links: 'linkedin.com/in/alex-r | https://github.com/example-alex | alexrivera.dev | alex@example.com' };
  assert.deepEqual(fillFields(m), {
    firstName: 'Alex', lastName: 'Rivera', fullName: 'Alex Rivera', email: 'alex.rivera@example.com', phone: '555-0100', location: 'Boston, MA',
    linkedin: 'https://linkedin.com/in/alex-r', github: 'https://github.com/example-alex', website: 'https://alexrivera.dev',
  });
  assert.deepEqual(fillFields({ name: 'Mary Ann de la Cruz' }), { firstName: 'Mary', lastName: 'Ann de la Cruz', fullName: 'Mary Ann de la Cruz', email: '', phone: '', location: '', linkedin: '', github: '', website: '' });
});

test('C6b formUrl points at the hosted application form for Greenhouse, Lever and Ashby only', () => {
  assert.equal(formUrl({ id: 'gh:stripe:6176758', url: 'https://stripe.com/jobs/search?gh_jid=6176758' }), 'https://job-boards.greenhouse.io/stripe/jobs/6176758');
  assert.equal(formUrl({ id: 'lv:acme:abc-123', url: 'https://jobs.lever.co/acme/abc-123' }), 'https://jobs.lever.co/acme/abc-123/apply');
  assert.equal(formUrl({ id: 'lv:acme:abc-123', url: 'https://jobs.lever.co/acme/abc-123/apply' }), 'https://jobs.lever.co/acme/abc-123/apply');
  assert.equal(formUrl({ id: 'ab:acme:u-1', url: 'https://jobs.ashbyhq.com/acme/u-1' }), 'https://jobs.ashbyhq.com/acme/u-1/application');
  assert.equal(formUrl({ id: 'lv:acme:abc', url: 'https://evil.example/acme/abc' }), '');
  assert.equal(formUrl({ id: 'sj:9', url: 'https://example.com/job/9' }), '');
});

test('C6b handoff only for a valid approval, bound to the approved resume and its expiry', async () => {
  const html = renderResume(MASTER, GOOD), now = Date.now();
  const p = await makeProposal({ job: JOB, master: MASTER, html, now: now - 1000 });
  const d = decide(p, 'approve', now - 500);
  const pdf = resumePdf(MASTER, GOOD);
  const r = await handoff({ job: JOB, master: MASTER, html, decision: d, pdf, now });
  assert.equal(r.jobId, JOB.id);
  assert.equal(r.resumeHash, p.resumeHash);
  assert.equal(r.validUntil, now - 1000 + MAX_AGE_MS);
  assert.deepEqual(r.fields, fillFields(MASTER));
  assert.equal(Buffer.from(r.pdf.base64, 'base64').compare(Buffer.from(pdf)), 0);
  assert.match(r.pdf.sha256, /^[0-9a-f]{64}$/);
  assert.match(r.pdf.name, /\.pdf$/);
  const refuse = decide(p, 'refuse', now - 500);
  await assert.rejects(handoff({ job: JOB, master: MASTER, html, decision: refuse, pdf, now }), /not-approved/);
  await assert.rejects(handoff({ job: JOB, master: { ...MASTER, phone: '555-0199' }, html, decision: d, pdf, now }), /master-changed/);
  await assert.rejects(handoff({ job: JOB, master: MASTER, html: html + ' ', decision: d, pdf, now }), /resume-changed/);
  await assert.rejects(handoff({ job: JOB, master: MASTER, html, decision: d, pdf, now: now + MAX_AGE_MS }), /expired/);
});

// The fill script is a classic script injected into the form's tab; here it runs in a bare VM context.
const FILL_SRC = readFileSync(new URL('../proxa-extension/fill.js', import.meta.url), 'utf8');
const ctx = vm.createContext({ URL });   // the page and the side panel both have URL; nothing else is provided
vm.runInContext(FILL_SRC, ctx);
const { proxaClassify: classify, proxaPlan: plan } = ctx;

test('C6c classify reads Greenhouse, Lever and Ashby fields', () => {
  const cases = [
    [{ label: 'First Name', id: 'first_name', type: 'text' }, 'firstName'],
    [{ label: 'Last Name', id: 'last_name', type: 'text' }, 'lastName'],
    [{ label: 'Full name', name: 'name', type: 'text' }, 'fullName'],
    [{ label: 'Name', name: '_systemfield_name', type: 'text' }, 'fullName'],
    [{ label: 'Email', id: 'email', type: 'email' }, 'email'],
    [{ label: 'Phone', id: 'phone', type: 'tel' }, 'phone'],
    [{ label: 'Location (City)', id: 'candidate-location', type: 'text' }, 'location'],
    [{ label: 'LinkedIn URL', name: 'urls[LinkedIn]', type: 'text' }, 'linkedin'],
    [{ label: 'GitHub URL', name: 'urls[GitHub]', type: 'text' }, 'github'],
    [{ label: 'Portfolio URL', name: 'urls[Portfolio]', type: 'text' }, 'website'],
    [{ label: 'Website', type: 'url' }, 'website'],
    [{ autocomplete: 'given-name', type: 'text' }, 'firstName'],
    [{ autocomplete: 'family-name', type: 'text' }, 'lastName'],
    [{ label: 'Resume/CV', id: 'resume', type: 'file' }, 'resume'],
    [{ name: 'resume', id: 'resume-upload-input', type: 'file' }, 'resume'],
  ];
  for (const [d, want] of cases) assert.equal(classify(d), want, JSON.stringify(d));
});

// C7 changed this test (2026-12-20): the user's own company and school are now filled from the master, and free-text
// questions are classified as 'question' (filled only from a draft the user kept). See tests/autofill-everywhere.test.js.
test('C6c classify never fills referral, reference, manager, preferred-name or cover-letter fields, checkboxes or unknown selects', () => {
  const never = [
    { label: 'Referrer email', type: 'email' }, { label: 'How did you hear about us?', type: 'text' }, { label: 'Emergency contact phone', type: 'tel' },
    { label: 'Reference name', type: 'text' }, { label: 'Name of your current manager', type: 'text' }, { label: 'Preferred first name', type: 'text' },
    { label: 'Cover Letter', id: 'cover_letter', type: 'file' }, { label: 'I agree to the privacy notice', type: 'checkbox' },
    { label: 'Country', type: 'select-one', tag: 'select' }, { label: 'First time applying?', type: 'radio' },
  ];
  for (const d of never) assert.equal(classify(d), null, JSON.stringify(d));
});

test('C6c plan fills only empty fields, attaches one resume, and keeps what the user typed', () => {
  const rec = { fields: fillFields(MASTER), pdf: { name: 'r.pdf', base64: 'JVBERi0x' } };
  const steps = plan([
    { label: 'First Name', type: 'text', value: '' },
    { label: 'Email', type: 'email', value: 'typed@me.com' },
    { label: 'Why us?', tag: 'textarea', value: '' },
    { label: 'Resume', type: 'file', hasFile: false },
    { label: 'Resume (again)', type: 'file', hasFile: false },
    { label: 'Phone', type: 'tel', value: '   ' },
  ], rec);
  assert.deepEqual(JSON.parse(JSON.stringify(steps)), [{ i: 0, key: 'firstName', value: 'Alex' }, { i: 3, key: 'resume' }, { i: 5, key: 'phone', value: '555-0100' }]);
  assert.deepEqual(JSON.parse(JSON.stringify(plan([{ label: 'Resume', type: 'file', hasFile: true }, { label: 'CV', type: 'file', hasFile: false }], rec))), []);
});

test('C6c sameForm: a resume approved for one job is never filled into another job\'s form', () => {
  const { proxaSameForm: sameForm } = ctx;
  const gh = 'https://job-boards.greenhouse.io/stripe/jobs/6176758';
  assert.ok(sameForm(gh, gh));
  assert.ok(sameForm('https://job-boards.greenhouse.io/stripe/jobs/6176758?gh_src=abc#app', gh));
  assert.ok(sameForm('https://boards.greenhouse.io/stripe/jobs/6176758', gh));
  assert.ok(!sameForm('https://job-boards.greenhouse.io/stripe/jobs/6176759', gh));
  assert.ok(!sameForm('https://job-boards.greenhouse.io/acme/jobs/6176758', gh));
  const lv = 'https://jobs.lever.co/acme/abc-123/apply';
  assert.ok(sameForm('https://jobs.lever.co/acme/abc-123/apply', lv));
  assert.ok(sameForm('https://jobs.lever.co/acme/abc-123', lv));
  assert.ok(!sameForm('https://jobs.lever.co/acme/abc-1234/apply', lv));
  assert.ok(sameForm('https://jobs.ashbyhq.com/acme/u-1/application', 'https://jobs.ashbyhq.com/acme/u-1/application'));
  assert.ok(!sameForm('https://jobs.ashbyhq.com/acme/u-2/application', 'https://jobs.ashbyhq.com/acme/u-1/application'));
  assert.ok(!sameForm('https://evil.example/stripe/jobs/6176758', gh));
  assert.ok(!sameForm('not a url', gh));
  assert.ok(!sameForm(gh, ''));
});

test('C6c the fill script never submits, clicks or presses keys', () => {
  assert.doesNotMatch(FILL_SRC, /\.click\s*\(|\.submit\s*\(|requestSubmit|['"]submit['"]|KeyboardEvent|keydown|keypress|keyup|['"]Enter['"]/);
});
