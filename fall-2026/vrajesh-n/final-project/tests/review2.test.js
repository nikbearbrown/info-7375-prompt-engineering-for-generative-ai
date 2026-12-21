// C18 (docs/CONTRACT.md): fixes for review 2 (audit/review-2-system-2026-12-21.md). Written before the code.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { JSDOM } from 'jsdom';
import { MASTER, GOOD, clone } from './fixtures.js';
import { renderResume } from '../proxa-web/js/core/render.js';
import { recheckJob } from '../proxa-web/js/core/gate.js';
import { checkAnswer, flaggedLeft } from '../proxa-web/js/core/trace.js';

const read = p => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8');
const FILL = read('proxa-extension/fill.js');
const page = (body, url = 'https://job-boards.greenhouse.io/acme/jobs/1') => {
  const dom = new JSDOM(`<!DOCTYPE html><body>${body}</body>`, { url, runScripts: 'outside-only' });
  dom.window.CSS = dom.window.CSS || {}; dom.window.CSS.escape = dom.window.CSS.escape || (s => s);
  // jsdom has no layout, so no innerText; Chrome's innerText is textContent for these plain labels.
  Object.defineProperty(dom.window.HTMLElement.prototype, 'innerText', { get() { return this.textContent; } });
  dom.window.eval(FILL);
  return dom.window;
};
const REC = { fields: { firstName: 'Alex', lastName: 'Rivera', email: 'alex.rivera@example.com' },
  profile: { authorized: 'yes', sponsorship: 'no', salary: '120000', race: 'decline' }, answers: {} };

// ---- C18a (V1) ----
test('C18a V1 a master edit that removes a role makes an old resume fail and drops its approval', () => {
  const m2 = clone(MASTER); m2.experience = m2.experience.slice(1);   // the Northwind role is deleted; ids shift
  m2.experience.forEach((e, i) => { e.id = `e${i + 1}`; e.bullets.forEach((b, j) => { b.id = `e${i + 1}b${j + 1}`; }); });
  const job = { id: 'j1', status: 'ready', problems: [], tailored: clone(GOOD), decision: { decision: 'approve', at: 1 } };
  const out = recheckJob(job, m2, '');
  assert.equal(out.status, 'check-failed');
  assert.ok(out.problems.length > 0);
  assert.equal(out.decision, null);
  const same = recheckJob({ ...job, status: 'check-failed', problems: [{ rule: 'x' }] }, MASTER, '');
  assert.equal(same.status, 'ready'); assert.deepEqual(same.problems, []);
  assert.deepEqual(same.decision, job.decision, 'an unchanged pass keeps the decision; the gate hashes decide it');
});
test('C18a V1 renderResume drops a bullet whose source is not in that master entry', () => {
  const t = clone(GOOD); t.experience[1].bullets.push({ src: 'e1b1', text: 'Built a FastAPI service streaming answers to 300 internal users' });
  const html = renderResume(MASTER, t);
  const contoso = html.slice(html.indexOf('Contoso'));
  assert.ok(!/300 internal users/.test(contoso.slice(0, contoso.indexOf('</ul>'))));
});
test('C18a V1 the app re-checks resumes on a master change and again at Approve', () => {
  const app = read('proxa-web/js/app.js');
  assert.match(app, /recheckJob\(/);
  assert.match(app, /old\?\.hash !== hash\)[^\n]*recheck/i);
  const decide = app.slice(app.indexOf('const decideAs'), app.indexOf('const decideAs') + 1200);
  assert.match(decide, /checkTailored\(/);
});

// ---- C18b (V2) ----
test('C18b V2 a question about authorization without sponsorship is left for the user', () => {
  const w = page('');
  assert.equal(w.proxaClassify({ tag: 'select', label: 'Are you legally authorized to work in the US without visa sponsorship?' }), null);
  assert.equal(w.proxaClassify({ tag: 'select', label: 'Will you now or in the future require visa sponsorship?' }), 'sponsorship');
  assert.equal(w.proxaClassify({ tag: 'select', label: 'Are you legally authorized to work in the United States?' }), 'authorized');
});
test('C18b V2 an option is read from its leading yes or no, and mixed options are left', () => {
  const w = page(''), o = ts => ts.map(text => ({ text }));
  assert.equal(w.proxaChoose('authorized', 'yes', o(['Yes', 'No'])), 0);
  assert.equal(w.proxaChoose('authorized', 'yes', o(['Yes, I am authorized to work in the US and do not require sponsorship',
    'Yes, I am authorized but will require sponsorship', 'No, I am not authorized to work in the US'])), -1);
  assert.equal(w.proxaChoose('disability', 'no', o(['Yes, I have a disability (or previously had one)', 'No, I do not have a disability and have not had one'])), 1);
  assert.equal(w.proxaChoose('relocate', 'no', o(['Yes, I am willing to relocate', 'No, I would not relocate'])), 1);
});

// ---- C18c (V3) ----
test('C18c V3 a drafted answer may name the job but not claim what the title names', () => {
  const names = ['Acme', 'Senior Kubernetes Platform Engineer, Go and Terraform'];
  assert.equal(checkAnswer('I have run Kubernetes clusters in production with Go and Terraform.', MASTER, { names }).ok, false);
  assert.equal(checkAnswer('I want to join Acme as a Senior Kubernetes Platform Engineer, Go and Terraform, and I built a FastAPI service.', MASTER, { names }).ok, true);
  const sp = read('proxa-extension/sidepanel.js');
  assert.match(sp, /checkAnswer\([^)]*names/);
  assert.doesNotMatch(sp, /PROFILE_FOR_DRAFT\.map\(k => rec\.profile/);
});

// ---- C18d (V4) and C18o (V15) ----
test('C18d C18o Fill on a DOM: fills visible fields, skips hidden ones, never submits', () => {
  const w = page(`<form id="f" onsubmit="window.submitted=true;return false">
    <label for="fn">First name</label><input id="fn">
    <label for="em">Email</label><input id="em" type="email">
    <div style="display:none"><label for="sal">Desired salary</label><input id="sal"></div>
    <div hidden><label for="ln">Last name</label><input id="ln"></div>
    <div style="position:absolute;left:-9999px"><label for="ln2">Last name</label><input id="ln2"></div>
    <label for="auth">Are you legally authorized to work in the US without visa sponsorship?</label>
    <select id="auth"><option></option><option>Yes</option><option>No</option></select>
    <button type="submit">Submit</button></form>`);
  let submitted = false;
  w.document.getElementById('f').addEventListener('submit', () => { submitted = true; });
  w.HTMLFormElement.prototype.submit = () => { submitted = true; };
  w.HTMLFormElement.prototype.requestSubmit = () => { submitted = true; };
  const out = w.proxaFill(REC, 'https://job-boards.greenhouse.io');
  const $ = id => w.document.getElementById(id);
  assert.equal($('fn').value, 'Alex'); assert.equal($('em').value, 'alex.rivera@example.com');
  assert.equal($('sal').value, '', 'hidden salary left alone');
  assert.equal($('ln').value, '', '[hidden] left alone');
  assert.equal($('auth').selectedIndex, 0, 'authorization without sponsorship left for the user');
  assert.equal(submitted, false);
  assert.ok(out.filled.length >= 2);
});
test('C18d V4 the side panel lists every Profile answer Fill may use and says the site sees filled fields', () => {
  const sp = read('proxa-extension/sidepanel.js');
  for (const k of ['authorized', 'sponsorship', 'salary', 'race', 'disability', 'veteran']) assert.ok(sp.includes(`'${k}'`), k);
  assert.match(sp, /site can see/i);
});

test('C18d V4 a radio or file input inside a hidden box is never filled, even within a visible fieldset (security review of 0769d5e)', () => {
  const w = page(`<form><fieldset><legend>Will you require visa sponsorship?</legend>
    <div style="display:none"><input type="radio" name="sp1" id="s1y" value="yes"><label for="s1y">Yes</label><input type="radio" name="sp1" id="s1n" value="no"><label for="s1n">No</label></div></fieldset>
    <fieldset><legend>Will you need sponsorship in the future?</legend>
    <label><input type="radio" name="sp2" value="yes" style="opacity:0">Yes</label><label><input type="radio" name="sp2" value="no" style="display:none">No</label></fieldset>
    <div class="field" hidden><label for="cv">Resume</label><input type="file" id="cv"></div></form>`);
  w.proxaFill({ ...REC, pdf: null }, 'https://job-boards.greenhouse.io');
  const checked = n => w.document.querySelector(`input[name="${n}"]:checked`)?.value || '';
  assert.equal(checked('sp1'), '', 'radios in a display:none box are left');
  assert.equal(checked('sp2'), 'no', 'a styled radio whose own label is shown is still filled');
});
test('C18d V4 a field inside a transparent box is never filled (second security review of the rule)', () => {
  const w = page(`<form><div style="opacity:0"><label for="fn">First name</label><input id="fn"></div>
    <div style="opacity:0"><input type="radio" name="sp3" id="s3n" value="no"><label for="s3n">No</label><input type="radio" name="sp3" id="s3y" value="yes"><label for="s3y">Yes</label></div>
    <label for="em">Email</label><input id="em" type="email"></form>`);
  w.proxaFill(REC, 'https://job-boards.greenhouse.io');
  assert.equal(w.document.getElementById('fn').value, '');
  assert.equal(w.document.querySelector('input[name="sp3"]:checked'), null);
  const w2 = page('<div style="opacity:0.3"><div style="opacity:0.2"><label for="fn">First name</label><input id="fn"></div></div>');
  w2.proxaFill(REC, 'https://job-boards.greenhouse.io');
  assert.equal(w2.document.getElementById('fn').value, '', 'opacity 0.3 x 0.2 = 0.06 is hidden (third review)');
  assert.equal(w.document.getElementById('em').value, 'alex.rivera@example.com');
});

// ---- C18g (V7) ----
test('C18g V7 re-reading a job drops its decision and unstages it; unstage does not wait for detection', () => {
  const app = read('proxa-web/js/app.js');
  assert.doesNotMatch(app, /const unstage = p => \(conn\.extension \?/);
  const reread = app.slice(app.indexOf("source: 'page', from: j.from") - 400, app.indexOf("source: 'page', from: j.from") + 300);
  assert.match(reread, /decision: null/);
  assert.match(reread, /unstage\(\{ jobId: id \}\)/);
});

// ---- C18i (V9) ----
test('C18i V9 the bridge runs only on the app pages, and the landing and privacy pages have a CSP', () => {
  const man = JSON.parse(read('proxa-extension/manifest.json'));
  const matches = man.content_scripts.flatMap(c => c.matches);
  assert.ok(matches.length && matches.every(m => m.endsWith('/app/*')), matches.join(' '));
  assert.match(read('proxa-extension/background.js'), /\/app\//);
  for (const f of ['proxa-web/index.html', 'proxa-web/privacy.html']) assert.match(read(f), /http-equiv="Content-Security-Policy"/, f);
});

// ---- C18m (V13) ----
test('C18m V13 Fill refuses when the page is no longer on the checked origin', () => {
  const w = page('<label for="fn">First name</label><input id="fn">', 'https://evil.example/form');
  const out = w.proxaFill(REC, 'https://job-boards.greenhouse.io');
  assert.equal(w.document.getElementById('fn').value, '');
  assert.ok(out.moved);
  assert.match(read('proxa-extension/sidepanel.js'), /proxaFill\(x, o\)/);
});

// ---- C18n (V14) ----
test('C18n V14 a flagged draft stays blocked until the flagged term or number is gone', () => {
  const flagged = [{ rule: 'new-term', detail: 'Kubernetes' }, { rule: 'new-number', detail: '12' }];
  assert.deepEqual(flaggedLeft(flagged, 'I ran Kubernetes for 12 teams.!'), ['Kubernetes', '12']);
  assert.deepEqual(flaggedLeft(flagged, 'I ran services for many teams.'), []);
  assert.match(read('proxa-extension/sidepanel.js'), /flaggedLeft\(/);
});

// ---- C18p (V16) ----
test('C18p V16 the README does not claim Proxa never sends anything', () => {
  const r = read('README.md');
  assert.doesNotMatch(r, /never submits, applies, sends or posts/);
  assert.match(r, /visible to the site before you press Submit/);
});
