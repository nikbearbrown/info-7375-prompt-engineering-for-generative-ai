// --evidence-targets (PLAN.md Revision 3, plan.json 1.2.0): for one run, the shortlist sent to
// claude is a committed list of target postings instead of the filter's top postings.
// SIMULATED: stubbed network and claude, synthetic postings.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { runAgent } from '../src/run.mjs';
import { checkEdge } from '../src/edges.mjs';
import { readTrace } from '../src/verify/summary-trace.mjs';

test('E_scores in evidence-targets mode: any decision may be shortlisted, but only target ids, and within the budget', () => {
  const postings = [{ id: '1' }, { id: '2' }, { id: '3' }];
  const scores = [{ id: '1', decision: 'reject' }, { id: '2', decision: 'keep' }, { id: '3', decision: 'reject' }];
  assert.equal(checkEdge('E_scores', { postings, scores, shortlist: ['1', '3'], maxShortlist: 2, targets: ['1', '3'] }).ok, true);
  assert.match(checkEdge('E_scores', { postings, scores, shortlist: ['1', '2'], maxShortlist: 2, targets: ['1'] }).failures.join(), /not in the targets/);
  assert.match(checkEdge('E_scores', { postings, scores, shortlist: ['1', '3'], maxShortlist: 1, targets: ['1', '3'] }).failures.join(), /exceeds/);
  assert.match(checkEdge('E_scores', { postings, scores, shortlist: ['1'], maxShortlist: 2 }).failures.join(), /reject/, 'without targets the old rule holds');
});

const LONG = 'Own the payments roadmap with engineering and design. '.repeat(10);
const job = (id, veto) => ({ id, title: `Product Manager ${id}`, location: { name: 'US-SF-HQ' }, absolute_url: `https://stripe.com/jobs/${id}`,
  content: `${LONG}${veto ? ' We are unable to provide visa sponsorship for this role.' : ''}` });
const net = async url => {
  const res = (status, body) => ({ status, headers: new Headers(), text: async () => JSON.stringify(body) });
  if (url.includes('/jobs?content=true')) return res(200, { jobs: [job(11), job(12, true), job(13)] });
  if (url.includes('?mode=json')) return res(200, []);
  return res(200, { id: Number(url.split('/').pop()) });
};

test('SIMULATED: --evidence-targets sends exactly the targets that are in today\'s listing to claude, in file order; a missing target is recorded; the run id says EVIDENCE-TARGETS', async () => {
  const out = mkdtempSync(join(tmpdir(), 'js4-targets-'));
  const file = join(out, 'targets.json');
  writeFileSync(file, JSON.stringify({ targets: [{ board: 'gh-stripe', id: '12' }, { board: 'gh-stripe', id: '99' }, { board: 'gh-stripe', id: '11' }] }));
  const asked = [];
  const claude = prompt => { asked.push(JSON.parse(/<posting_json>\n([\s\S]*)\n<\/posting_json>/.exec(prompt)[1]).id); return { error: null, text: '{"claims":[{"type":"location","value":"US-SF-HQ"}]}', models: ['stub'] }; };
  let t = Date.parse('2026-12-06T22:00:00Z');
  const r = await runAgent({ outRoot: out, statePath: join(out, 'state', 'memory.json'), label: 'SIMULATED-day3b', boardIds: ['gh-stripe'], evidenceTargetsFile: file, fetchImpl: net, callClaudeImpl: claude, now: () => new Date(t += 5) });
  assert.match(r.runId, /-EVIDENCE-TARGETS$/);
  assert.deepEqual(asked, ['12', '11']);
  const scores = JSON.parse(readFileSync(join(r.runDir, 'scores.json'), 'utf8'));
  assert.equal(scores.scores.find(s => s.id === '12').decision, 'reject');
  assert.deepEqual(scores.shortlist, ['gh-stripe:12', 'gh-stripe:11']);
  const tr = readTrace(join(r.runDir, 'trace.jsonl'));
  assert.ok(tr.some(e => e.event === 'target_missing' && e.posting === 'gh-stripe:99'));
  assert.ok(tr.some(e => e.event === 'edge' && e.name === 'E_scores' && e.ok));
  const rep = readFileSync(join(r.runDir, 'REPORT.md'), 'utf8');
  assert.match(rep, /EVIDENCE-TARGETS/);
  assert.match(rep, /gh-stripe:99/);
  assert.equal(r.exit, 10, 'a missing target makes the run incomplete');
});
