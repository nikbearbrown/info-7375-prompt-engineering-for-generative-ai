// The Replay model is a seeded stand-in for Claude. These checks make sure it drives the real loop and the real C1 check.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { replay } from '../proxa-web/js/replay.js';
import { DEMO_MASTER, DEMO_RESUME_TEXT } from '../proxa-web/js/demo.js';
import { normalizeMaster, masterPrompt } from '../proxa-web/js/core/master.js';
import { checkMasterSource } from '../proxa-web/js/core/trace.js';
import { runLoop } from '../proxa-web/js/core/agent.js';
import { guard } from '../proxa-web/js/core/policy.js';

const master = normalizeMaster(DEMO_MASTER);
const JOB = { id: 'gh:acme:9', company: 'Acme', title: 'Software Engineer', location: 'Boston, MA', posted: Date.now(),
  description: 'Build Python services with FastAPI and React. You know PostgreSQL, Docker, AWS and Kubernetes.' };

function harness(opts) {
  const saved = [], log = [];
  const invoke = guard({
    search_jobs: async () => [{ ...JOB }],
    ask_claude: async req => replay(req, opts),
    save_local: async rec => { saved.push(rec); },
  }, ['search_jobs', 'ask_claude', 'save_local'], log);
  return { saved, log, run: () => runLoop({ master, invoke, criteria: { roles: 'software engineer', exclude: '', hours: 0 } }) };
}

test('the demo master traces to the sample resume text', () => {
  assert.deepEqual(checkMasterSource(master, DEMO_RESUME_TEXT), []);
});
test('replay reads only the sample resume', () => {
  assert.deepEqual(normalizeMaster(JSON.parse(replay(masterPrompt(DEMO_RESUME_TEXT)))), master);
  assert.throws(() => replay(masterPrompt('Someone Else\nBuilt things')), /only knows the sample resume/);
});
test('replay accepts the sample resume as text extracted from a PDF (spacing differs)', async () => {
  const fromPdf = DEMO_RESUME_TEXT.split('\n').filter(Boolean).join(' \n');
  assert.deepEqual(normalizeMaster(JSON.parse(replay(masterPrompt(fromPdf)))), master);
});
test('the shipped sample PDF is the sample resume, read by pdf.js-like text extraction', async () => {
  const { readFileSync } = await import('node:fs');
  const pdf = readFileSync(new URL('../proxa-web/sample/alex-rivera-resume.pdf', import.meta.url), 'latin1');
  const lines = [...pdf.matchAll(/\(((?:\\.|[^\\)])*)\) Tj/g)].map(m => m[1].replace(/\\(.)/g, '$1'));
  assert.equal(lines.join('\n').replace(/\s+/g, ' '), DEMO_RESUME_TEXT.replace(/\s+/g, ' '));
});
test('replay tailoring passes C1 and reaches ready in one call', async () => {
  const h = harness(); const r = await h.run();
  assert.equal(r.stop, 'no-candidates'); assert.equal(r.calls, 1);
  assert.equal(h.saved[0].status, 'ready');
});
test('seeded fabrication is caught by C1 and repaired with one more call', async () => {
  const h = harness({ fabricate: true }); const r = await h.run();
  assert.equal(r.calls, 2);
  assert.equal(h.saved[0].status, 'ready');
  assert.ok(!JSON.stringify(h.saved[0].tailored).includes('Kubernetes'));
  assert.deepEqual(h.log.map(e => e.tool), ['search_jobs', 'ask_claude', 'ask_claude', 'save_local']);
});
