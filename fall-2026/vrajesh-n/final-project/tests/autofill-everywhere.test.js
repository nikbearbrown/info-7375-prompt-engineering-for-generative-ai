// C7 (docs/CONTRACT.md): autofill everywhere. Written before core/profile.js, checkAnswer and the C7 parts of fill.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { MASTER, GOOD, JOB } from './fixtures.js';
import { renderResume } from '../proxa-web/js/core/render.js';
import { makeProposal, decide } from '../proxa-web/js/core/gate.js';
import { resumePdf } from '../proxa-web/js/core/pdf.js';
import { handoff, fillFields } from '../proxa-web/js/core/handoff.js';
import { profileFields, splitDates } from '../proxa-web/js/core/profile.js';
import { checkAnswer } from '../proxa-web/js/core/trace.js';

const plain = x => JSON.parse(JSON.stringify(x));
const FILL_SRC = readFileSync(new URL('../proxa-extension/fill.js', import.meta.url), 'utf8');
const ctx = vm.createContext({ URL });
vm.runInContext(FILL_SRC, ctx);
const { proxaClassify: classify, proxaPlan: plan, proxaChoose: choose, proxaSameCompany: sameCompany, proxaQuestionKey: questionKey } = ctx;

// ---- C7a profile ----
test('C7a splitDates reads month and year, and "Present" as current', () => {
  assert.deepEqual(plain(splitDates('Jan 2026 - Sep 2026')), { start: { month: 1, year: 2026 }, end: { month: 9, year: 2026 }, current: false });
  assert.deepEqual(plain(splitDates('June 2023 to Present')), { start: { month: 6, year: 2023 }, end: {}, current: true });
  assert.deepEqual(plain(splitDates('03/2021 - 11/2022')), { start: { month: 3, year: 2021 }, end: { month: 11, year: 2022 }, current: false });
  assert.deepEqual(plain(splitDates('2019 - 2023')), { start: { year: 2019 }, end: { year: 2023 }, current: false });
  assert.deepEqual(plain(splitDates('Summer term')), { start: {}, end: {}, current: false });
  assert.deepEqual(plain(splitDates('')), { start: {}, end: {}, current: false });
});

test('C7a profileFields takes facts from the master only, and self-identification defaults to decline', () => {
  const p = profileFields(MASTER);
  for (const [k, v] of Object.entries(fillFields(MASTER))) assert.equal(p[k], v, k);
  assert.equal(p.experience.length, 2);
  assert.deepEqual(plain(p.experience[0]), { company: 'Northwind Labs', title: 'Software Engineer Intern', location: 'Boston, MA', dates: 'Jan 2026 - Sep 2026', start: { month: 1, year: 2026 }, end: { month: 9, year: 2026 }, current: false });
  assert.equal(p.experience[1].company, 'Contoso Data');
  assert.deepEqual(plain(p.education), [{ school: 'Example University', degree: 'MS Information Systems', dates: 'Sep 2024 - Dec 2026', start: { month: 9, year: 2024 }, end: { month: 12, year: 2026 }, current: false }]);
  assert.equal(p.company, 'Northwind Labs');
  assert.equal(p.title, 'Software Engineer Intern');
  assert.equal(p.school, 'Example University');
  assert.equal(p.degree, 'MS Information Systems');
  assert.deepEqual(plain(p.skills), MASTER.skills);
  for (const k of ['gender', 'race', 'hispanic', 'veteran', 'disability']) assert.equal(p[k], 'decline', k);
  for (const k of ['authorized', 'sponsorship', 'relocate', 'availableDate', 'salary']) assert.ok(!(k in p), `${k} must be absent, not guessed`);
  assert.ok(!JSON.stringify(p).includes('Acme'), 'nothing from the job');
});

test('C7a profileFields passes the user\'s own answers through, and only known keys', () => {
  const p = profileFields(MASTER, { authorized: 'yes', sponsorship: 'no', relocate: 'no', availableDate: 'January 2027', salary: '$120,000', gender: 'Female', veteran: 'no', note: 'ignored', email: 'evil@x.com' });
  assert.equal(p.authorized, 'yes');
  assert.equal(p.sponsorship, 'no');
  assert.equal(p.relocate, 'no');
  assert.equal(p.availableDate, 'January 2027');
  assert.equal(p.salary, '$120,000');
  assert.equal(p.gender, 'Female');
  assert.equal(p.veteran, 'no');
  assert.equal(p.race, 'decline');
  assert.ok(!('note' in p));
  assert.equal(p.email, MASTER.email, 'answers never override master facts');
});

// ---- C7c classify ----
test('C7c classify reads the user\'s own history fields, and profile questions on selects and radios', () => {
  const cases = [
    [{ label: 'Current company', name: 'org', type: 'text' }, 'company'],
    [{ label: 'Employer', type: 'text', block: { kind: 'experience', n: 0 } }, 'company'],
    [{ label: 'Company', type: 'text', block: { kind: 'experience', n: 1 } }, 'company'],
    [{ label: 'Job Title', type: 'text', block: { kind: 'experience', n: 0 } }, 'title'],
    [{ label: 'Current title', type: 'text' }, 'title'],
    [{ label: 'School', type: 'text', block: { kind: 'education', n: 0 } }, 'school'],
    [{ label: 'Name of school', type: 'text' }, 'school'],
    [{ label: 'University', type: 'text' }, 'school'],
    [{ label: 'Degree', type: 'text', block: { kind: 'education', n: 0 } }, 'degree'],
    [{ label: 'From', type: 'text', block: { kind: 'experience', n: 0 } }, 'from'],
    [{ label: 'Start date', type: 'text', block: { kind: 'experience', n: 0 } }, 'from'],
    [{ label: 'End date', type: 'text', block: { kind: 'experience', n: 0 } }, 'to'],
    [{ label: 'To', type: 'text', block: { kind: 'education', n: 0 } }, 'to'],
    [{ label: 'Start month', tag: 'select', type: 'select-one', block: { kind: 'experience', n: 0 } }, 'startMonth'],
    [{ label: 'Start year', type: 'text', block: { kind: 'experience', n: 0 } }, 'startYear'],
    [{ label: 'End month', tag: 'select', type: 'select-one', block: { kind: 'education', n: 0 } }, 'endMonth'],
    [{ label: 'End year', tag: 'select', type: 'select-one', block: { kind: 'education', n: 0 } }, 'endYear'],
    [{ label: 'When can you start?', type: 'text' }, 'availableDate'],
    [{ label: 'Earliest start date', type: 'text' }, 'availableDate'],
    [{ label: 'Desired salary', type: 'text' }, 'salary'],
    [{ label: 'Salary expectations', type: 'text' }, 'salary'],
    [{ label: 'Are you legally authorized to work in the United States?', tag: 'select', type: 'select-one' }, 'authorized'],
    [{ label: 'Are you authorized to work in the US?', type: 'radio' }, 'authorized'],
    [{ label: 'Will you now or in the future require sponsorship for employment visa status?', type: 'radio' }, 'sponsorship'],
    [{ label: 'Are you willing to relocate?', tag: 'select', type: 'select-one' }, 'relocate'],
    [{ label: 'Gender', tag: 'select', type: 'select-one' }, 'gender'],
    [{ label: 'Race', tag: 'select', type: 'select-one' }, 'race'],
    [{ label: 'Please identify your race/ethnicity', type: 'radio' }, 'race'],
    [{ label: 'Are you Hispanic/Latino?', tag: 'select', type: 'select-one' }, 'hispanic'],
    [{ label: 'Veteran Status', tag: 'select', type: 'select-one' }, 'veteran'],
    [{ label: 'Disability Status', type: 'radio' }, 'disability'],
    [{ label: 'Highest level of education', tag: 'select', type: 'select-one' }, 'degree'],
  ];
  for (const [d, want] of cases) assert.equal(classify(d), want, JSON.stringify(d));
});

test('C7c classify: free-text questions are "question"; other people\'s details, checkboxes and unknown selects stay refused', () => {
  for (const d of [
    { label: 'Why do you want to work at Acme?', tag: 'textarea' },
    { label: 'Tell us about a project you are proud of', tag: 'textarea' },
    { label: 'What interests you about this role?', type: 'text' },
    { label: 'Additional information', tag: 'textarea' },
  ]) assert.equal(classify(d), 'question', JSON.stringify(d));
  for (const d of [
    { label: 'Referrer email', type: 'email' }, { label: 'How did you hear about us?', type: 'text' }, { label: 'How did you hear about us?', tag: 'select', type: 'select-one' },
    { label: 'Emergency contact phone', type: 'tel' }, { label: 'Reference name', type: 'text' }, { label: 'Name of your current manager', type: 'text' },
    { label: 'Supervisor title', type: 'text' }, { label: 'Recruiter name', type: 'text' }, { label: 'Preferred first name', type: 'text' }, { label: 'Pronouns', type: 'text' },
    { label: 'Cover Letter', id: 'cover_letter', type: 'file' }, { label: 'Cover letter', tag: 'textarea' },
    { label: 'I agree to the privacy notice', type: 'checkbox' }, { label: 'I am authorized to work in the US', type: 'checkbox' }, { label: 'Currently work here', type: 'checkbox' },
    { label: 'Country', tag: 'select', type: 'select-one' }, { label: 'First time applying?', type: 'radio' },
  ]) assert.equal(classify(d), null, JSON.stringify(d));
});

// ---- C7c choose ----
const opts = (...texts) => texts.map((text, i) => ({ text, value: `v${i}` }));
test('C7c choose picks the one option that matches the answer, in common wordings, or none', () => {
  assert.equal(choose('authorized', 'yes', opts('Select...', 'Yes', 'No')), 1);
  assert.equal(choose('authorized', 'no', opts('Select...', 'Yes', 'No')), 2);
  assert.equal(choose('authorized', 'yes', opts('I am authorized to work in the US', 'I am not authorized to work in the US')), 0);
  assert.equal(choose('authorized', 'no', opts('I am authorized to work in the US', 'I am not authorized to work in the US')), 1);
  assert.equal(choose('sponsorship', 'no', opts('Yes, I will require sponsorship', 'No, I will not require sponsorship')), 1);
  assert.equal(choose('sponsorship', 'yes', opts('Yes, I will require sponsorship', 'No, I will not require sponsorship')), 0);
  assert.equal(choose('veteran', 'no', opts('I am not a protected veteran', 'I identify as one or more of the classifications of protected veteran', 'I don\'t wish to answer')), 0);
  assert.equal(choose('veteran', 'yes', opts('I am not a protected veteran', 'I identify as one or more of the classifications of protected veteran', 'I don\'t wish to answer')), 1);
  assert.equal(choose('veteran', 'decline', opts('I am not a protected veteran', 'I identify as one or more of the classifications of protected veteran', 'I don\'t wish to answer')), 2);
  assert.equal(choose('disability', 'decline', opts('Yes, I have a disability', 'No, I do not have a disability', 'I do not want to answer')), 2);
  assert.equal(choose('disability', 'no', opts('Yes, I have a disability', 'No, I do not have a disability', 'I do not want to answer')), 1);
  assert.equal(choose('gender', 'decline', opts('Male', 'Female', 'Decline To Self Identify')), 2);
  assert.equal(choose('race', 'decline', opts('Asian', 'White', 'Two or More Races', 'Prefer not to say')), 3);
  assert.equal(choose('gender', 'Female', opts('Male', 'Female', 'Decline To Self Identify')), 1);
  assert.equal(choose('race', 'Asian', opts('Asian', 'White', 'Two or More Races', 'I decline to self-identify')), 0);
  assert.equal(choose('degree', 'MS Information Systems', opts('High school', 'Associate\'s Degree', 'Bachelor\'s Degree', 'Master\'s Degree', 'Doctorate')), 3);
  assert.equal(choose('degree', 'BS Computer Science', opts('Bachelor\'s Degree', 'Master\'s Degree')), 0);
  assert.equal(choose('degree', 'PhD Physics', opts('Bachelor\'s', 'Master\'s', 'Ph.D.')), 2);
  assert.equal(choose('startMonth', 9, opts('Month', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')), 9);
  assert.equal(choose('startMonth', 3, opts('MM', '01', '02', '03', '04')), 3);
  assert.equal(choose('endYear', 2026, opts('2024', '2025', '2026', '2027')), 2);
  // No single match: leave it.
  assert.equal(choose('authorized', 'yes', opts('Select...', 'Citizen', 'Permanent resident', 'Visa holder')), -1);
  assert.equal(choose('gender', 'decline', opts('Male', 'Female')), -1);
  assert.equal(choose('authorized', 'yes', opts('Yes', 'Yes, with restrictions', 'No')), 0, 'an exact "Yes" wins over a qualified yes');
  assert.equal(choose('authorized', '', opts('Yes', 'No')), -1);
  assert.equal(choose('authorized', undefined, opts('Yes', 'No')), -1);
});

// ---- C7c plan ----
const REC = () => ({ fields: fillFields(MASTER), profile: profileFields(MASTER, { authorized: 'yes', sponsorship: 'no', salary: '$120,000' }), answers: {}, pdf: { name: 'r.pdf', base64: 'JVBERi0x' } });
const sel = (label, texts, extra = {}) => ({ tag: 'select', type: 'select-one', label, value: '', options: opts(...texts), ...extra });

test('C7c plan fills repeating blocks in master order, and never more blocks than the page has', () => {
  const exp = n => ({ kind: 'experience', n });
  const steps = plain(plan([
    { label: 'Company', type: 'text', value: '', block: exp(0) },
    { label: 'Title', type: 'text', value: '', block: exp(0) },
    { label: 'From', type: 'text', value: '', block: exp(0) },
    { label: 'To', type: 'text', value: '', block: exp(0) },
    { label: 'Company', type: 'text', value: '', block: exp(1) },
    { label: 'Title', type: 'text', value: 'Typed by me', block: exp(1) },
    { label: 'School', type: 'text', value: '', block: { kind: 'education', n: 0 } },
    sel('Degree', ['Bachelor\'s', 'Master\'s'], { block: { kind: 'education', n: 0 } }),
    sel('Start month', ['Month', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], { block: { kind: 'education', n: 0 } }),
  ], REC()));
  assert.deepEqual(steps, [
    { i: 0, key: 'company', value: 'Northwind Labs' },
    { i: 1, key: 'title', value: 'Software Engineer Intern' },
    { i: 2, key: 'from', value: '01/2026' },
    { i: 3, key: 'to', value: '09/2026' },
    { i: 4, key: 'company', value: 'Contoso Data' },
    { i: 6, key: 'school', value: 'Example University' },
    { i: 7, key: 'degree', option: 1 },
    { i: 8, key: 'startMonth', option: 9 },
  ]);
  // A third block on the page with only two master entries is left empty.
  assert.deepEqual(plain(plan([{ label: 'Company', type: 'text', value: '', block: exp(2) }], REC())), []);
});

test('C7c plan answers profile questions once per radio group, leaves unanswered questions, and fills a question only from a kept draft', () => {
  const rec = REC();
  const q = 'Why do you want to work at Acme?';
  rec.answers[questionKey(q)] = 'I build FastAPI services and React front ends, which is the work this team does.';
  const steps = plain(plan([
    { type: 'radio', label: 'Are you legally authorized to work in the United States?', group: 'auth', option: 'Yes', value: 'y' },
    { type: 'radio', label: 'Are you legally authorized to work in the United States?', group: 'auth', option: 'No', value: 'n' },
    sel('Will you require sponsorship?', ['Select', 'Yes', 'No']),
    sel('Are you willing to relocate?', ['Yes', 'No']),
    sel('Veteran Status', ['I am not a protected veteran', 'I identify as a protected veteran', 'I don\'t wish to answer']),
    { label: 'Desired salary', type: 'text', value: '' },
    { label: q, tag: 'textarea', value: '' },
    { label: 'Anything else we should know?', tag: 'textarea', value: '' },
    { label: 'I agree to the terms', type: 'checkbox', value: 'on' },
    sel('Gender', ['Male', 'Female', 'Decline to self identify'], { value: 'v1' }),
  ], rec));
  assert.deepEqual(steps, [
    { i: 0, key: 'authorized', radio: true },
    { i: 2, key: 'sponsorship', option: 2 },
    { i: 4, key: 'veteran', option: 2 },
    { i: 5, key: 'salary', value: '$120,000' },
    { i: 6, key: 'question', value: rec.answers[questionKey(q)] },
  ]);
});

test('C7c plan keeps C6c: contact fields, one resume, only empty fields', () => {
  const steps = plain(plan([
    { label: 'First Name', type: 'text', value: '' },
    { label: 'Email', type: 'email', value: 'typed@me.com' },
    { label: 'Resume', type: 'file', hasFile: false },
    { label: 'CV', type: 'file', hasFile: false },
  ], REC()));
  assert.deepEqual(steps, [{ i: 0, key: 'firstName', value: 'Alex' }, { i: 2, key: 'resume' }]);
});

test('C7c questionKey ignores case, spacing, asterisks and trailing punctuation', () => {
  assert.equal(questionKey('  Why do you want to work at Acme? * '), questionKey('why do you want to work at acme'));
  assert.notEqual(questionKey('Why Acme?'), questionKey('Why this role?'));
});

// ---- C7b sameCompany ----
test('C7b sameCompany: the page must name the job\'s company', () => {
  const page = (title, url, heading = '') => ({ title, url, heading });
  assert.ok(sameCompany(page('Apply - Software Engineer', 'https://gusto.wd5.myworkdayjobs.com/en-US/careers/job/123'), 'Gusto, Inc.'));
  assert.ok(sameCompany(page('Software Engineer | Careers at Acme', 'https://careers.example.com/jobs/1'), 'Acme Corp'));
  assert.ok(sameCompany(page('Job application', 'https://apply.example.com/x', 'Contoso Data: Full Stack Engineer'), 'Contoso Data'));
  assert.ok(sameCompany(page('Northwind Labs careers', 'https://x.icims.com/jobs/9/job'), 'Northwind Labs LLC'));
  assert.ok(!sameCompany(page('Software Engineer | Careers at Initech', 'https://initech.wd1.myworkdayjobs.com/job/1'), 'Acme Corp'));
  assert.ok(!sameCompany(page('Acmeco careers', 'https://acmeco.com/jobs'), 'Acme'), 'whole words only');
  assert.ok(!sameCompany(page('Careers', 'https://example.com'), ''));
  // Security review of 2742b7f: the address path is the page's own text, so it is not read (only the host).
  assert.ok(!sameCompany(page('Apply now', 'https://jobs-portal.example/acme/apply'), 'Acme'), 'path is ignored');
});

// ---- C7c checkAnswer ----
test('C7c checkAnswer passes master facts and the job\'s own name, and fails invented numbers, tools and dashes', () => {
  const extra = 'Acme Software Engineer, New Grad';
  assert.equal(checkAnswer('At Northwind Labs I built a FastAPI service that streams answers to 300 internal users, and I want to do that at Acme.', MASTER, { extra }).ok, true);
  const bad = checkAnswer('I led a team of 12 engineers running Kubernetes at Acme.', MASTER, { extra });
  assert.equal(bad.ok, false);
  assert.ok(bad.problems.some(p => p.rule === 'new-number'));
  assert.ok(bad.problems.some(p => p.rule === 'new-term'));
  assert.ok(checkAnswer('I build APIs \u2014 fast ones.', MASTER, { extra }).problems.some(p => p.rule === 'dash'));
  assert.ok(checkAnswer('I leveraged React.', MASTER, { extra, bannedWords: 'leveraged' }).problems.some(p => p.rule === 'banned-word'));
  assert.equal(checkAnswer(42, MASTER).ok, false);
});

// ---- C7 handoff and the extension's copy of the check ----
test('C7 handoff carries the profile, the facts for drafting and the banned words', async () => {
  const html = renderResume(MASTER, GOOD), now = Date.now();
  const p = await makeProposal({ job: JOB, master: MASTER, html, now: now - 1000 });
  const d = decide(p, 'approve', now - 500);
  const r = await handoff({ job: JOB, master: MASTER, html, decision: d, pdf: resumePdf(MASTER, GOOD), now, answers: { authorized: 'yes' }, bannedWords: 'leveraged' });
  assert.deepEqual(plain(r.profile), plain(profileFields(MASTER, { authorized: 'yes' })));
  assert.deepEqual(plain(r.facts.master), plain(MASTER));
  assert.deepEqual(plain(r.facts.job), { title: JOB.title, company: JOB.company, description: JOB.description });
  assert.equal(r.bannedWords, 'leveraged');
  assert.deepEqual(r.fields, fillFields(MASTER), 'C6b fields unchanged');
});

test('C7 the extension\'s check is byte for byte the app\'s', () => {
  const app = readFileSync(new URL('../proxa-web/js/core/trace.js', import.meta.url));
  const ext = readFileSync(new URL('../proxa-extension/core/trace.js', import.meta.url));
  assert.ok(app.equals(ext), 'copy proxa-web/js/core/trace.js to proxa-extension/core/trace.js');
});

test('C7d the fill script never clicks, submits, focuses or presses keys', () => {
  assert.doesNotMatch(FILL_SRC, /\.click\s*\(|\.submit\s*\(|requestSubmit|['"]submit['"]|['"]click['"]|MouseEvent|PointerEvent|\.focus\s*\(|\.blur\s*\(|KeyboardEvent|keydown|keypress|keyup|['"]Enter['"]/);
});
