// C9 (docs/CONTRACT.md): the application tracker. Written before core/tracker.js and the extension's applied marks.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { STAGES, stageOf, moveTo, setNotes, board, summary, toCsv, applyMarks } from '../proxa-web/js/core/tracker.js';

const stub = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : stub), apply: () => stub });
globalThis.chrome ??= stub;

const DAY = 864e5, NOW = Date.UTC(2026, 11, 20, 12);
const plain = x => JSON.parse(JSON.stringify(x));
const approved = (id, o = {}) => ({ id, company: 'Acme', title: 'Software Engineer', url: `https://careers.acme.example/${id}`, added: NOW - 30 * DAY, decision: { decision: 'approve', at: NOW - 20 * DAY }, ...o });

// ---- C9a stages ----
test('C9a the stages, and approved is derived from the decision', () => {
  assert.deepEqual(STAGES, ['approved', 'applied', 'interviewing', 'offer', 'rejected', 'withdrawn']);
  assert.equal(stageOf(approved('a')), 'approved');
  assert.equal(stageOf({ id: 'b', status: 'ready' }), null, 'not approved, not tracked');
  assert.equal(stageOf({ id: 'c', decision: { decision: 'refuse' } }), null);
  assert.equal(stageOf(approved('d', { track: { stage: 'offer', history: [], notes: '' } })), 'offer');
});

test('C9a moveTo records each move in order; only approved jobs; unknown stages throw; the same stage changes nothing', () => {
  const j = approved('a');
  const t1 = moveTo(j, 'applied', NOW - 10 * DAY);
  assert.deepEqual(plain(t1), { stage: 'applied', history: [{ stage: 'applied', at: NOW - 10 * DAY }], notes: '' });
  const t2 = moveTo({ ...j, track: t1 }, 'interviewing', NOW);
  assert.deepEqual(t2.history.map(h => h.stage), ['applied', 'interviewing']);
  assert.equal(moveTo({ ...j, track: t2 }, 'interviewing', NOW + DAY), t2, 'same stage: the same track back');
  assert.throws(() => moveTo(j, 'hired', NOW), /stage/);
  assert.throws(() => moveTo({ id: 'x', status: 'ready' }, 'applied', NOW), /approved/);
  // A job tracked once stays trackable after a later refuse (it was approved).
  assert.equal(moveTo({ ...j, decision: { decision: 'refuse' }, track: t1 }, 'rejected', NOW).stage, 'rejected');
  assert.ok(!('track' in j), 'moveTo does not change the job it is given');
});

test('C9a history is capped at 50 moves and notes at 2000 characters', () => {
  let j = approved('a');
  for (let i = 0; i < 60; i++) j = { ...j, track: moveTo(j, i % 2 ? 'applied' : 'interviewing', NOW + i) };
  assert.equal(j.track.history.length, 50);
  assert.equal(j.track.history.at(-1).at, NOW + 59, 'the newest moves are kept');
  const t = setNotes(j, 'n'.repeat(5000));
  assert.equal(t.notes.length, 2000);
  assert.equal(t.stage, j.track.stage);
  assert.equal(setNotes(approved('b'), 'Recruiter: Sam').stage, 'approved', 'notes on an untracked approved job');
  assert.throws(() => setNotes({ id: 'x' }, 'hi'), /approved/);
});

// ---- C9b board, follow-ups and summary ----
test('C9b board: five columns, newest move first, days since the last move, follow up after 14 days applied', () => {
  const jobs = [
    approved('new'),
    approved('a1', { track: { stage: 'applied', history: [{ stage: 'applied', at: NOW - 15 * DAY }], notes: '' } }),
    approved('a2', { track: { stage: 'applied', history: [{ stage: 'applied', at: NOW - 3 * DAY }], notes: '' } }),
    approved('i1', { track: { stage: 'interviewing', history: [{ stage: 'applied', at: NOW - 30 * DAY }, { stage: 'interviewing', at: NOW - 20 * DAY }], notes: '' } }),
    approved('r1', { track: { stage: 'rejected', history: [{ stage: 'rejected', at: NOW - DAY }], notes: '' } }),
    approved('w1', { track: { stage: 'withdrawn', history: [{ stage: 'withdrawn', at: NOW - 2 * DAY }], notes: '' } }),
    { id: 'ready', status: 'ready' },
  ];
  const b = board(jobs, NOW);
  assert.deepEqual(b.map(c => c.key), ['approved', 'applied', 'interviewing', 'offer', 'closed']);
  const ids = k => b.find(c => c.key === k).cards.map(c => c.job.id);
  assert.deepEqual(ids('approved'), ['new']);
  assert.deepEqual(ids('applied'), ['a2', 'a1'], 'newest move first');
  assert.deepEqual(ids('closed'), ['r1', 'w1']);
  assert.deepEqual(ids('offer'), []);
  const card = id => b.flatMap(c => c.cards).find(c => c.job.id === id);
  assert.equal(card('a1').days, 15);
  assert.equal(card('a1').followUp, true);
  assert.equal(card('a2').followUp, false);
  assert.equal(card('i1').followUp, false, 'only applied jobs are flagged');
  assert.equal(card('new').days, 20, 'an approved job counts from its approval');
});

test('C9b summary counts each stage and the applications of the last 7 days', () => {
  const jobs = [
    approved('new'),
    approved('a1', { track: { stage: 'applied', history: [{ stage: 'applied', at: NOW - 2 * DAY }], notes: '' } }),
    approved('i1', { track: { stage: 'interviewing', history: [{ stage: 'applied', at: NOW - 6 * DAY }, { stage: 'interviewing', at: NOW - DAY }], notes: '' } }),
    approved('o1', { track: { stage: 'offer', history: [{ stage: 'applied', at: NOW - 40 * DAY }, { stage: 'offer', at: NOW - DAY }], notes: '' } }),
  ];
  assert.deepEqual(plain(summary(jobs, NOW)), { approved: 1, applied: 1, interviewing: 1, offer: 1, rejected: 0, withdrawn: 0, appliedThisWeek: 2 });
});

// ---- C9d CSV ----
test('C9d CSV of every tracked job, quoted, with spreadsheet formulas neutralized', () => {
  const jobs = [
    approved('a1', { company: 'Acme, Inc.', title: 'Engineer "II"', location: 'Boston, MA', track: { stage: 'applied', history: [{ stage: 'applied', at: NOW - DAY }], notes: '=HYPERLINK("http://x")' } }),
    approved('new'),
    { id: 'ready', status: 'ready', company: 'Nope' },
  ];
  const lines = toCsv(jobs).split('\r\n');
  assert.equal(lines[0], 'Company,Title,Location,Stage,Last move,Applied,Posting,Notes');
  assert.equal(lines.length, 3, 'header plus the two approved jobs');
  assert.ok(lines.some(l => l.startsWith('"Acme, Inc.","Engineer ""II""","Boston, MA",applied,2026-12-19,2026-12-19,https://careers.acme.example/a1,"\'=HYPERLINK(""http://x"")"')), lines.join('\n'));
  assert.ok(!toCsv([approved('z', { company: '+cmd', title: '-x', location: '@y' })]).split('\r\n')[1].match(/(^|,)[=+\-@]/), 'no cell starts with a formula character');
});

// ---- C9c marks from the side panel ----
// C13d changed this (2026-12-20): the side panel's applied marks are now 'applied' events, with fill and draft events,
// kept by addEvent/takeEvents and tested in models.test.js.

test('C9c the app moves known, approved jobs to applied at the mark\'s time, and ignores the rest', () => {
  const jobs = [approved('a'), approved('b', { track: { stage: 'interviewing', history: [{ stage: 'interviewing', at: NOW - DAY }], notes: '' } }), { id: 'c', status: 'ready' }];
  const changed = applyMarks(jobs, [{ jobId: 'a', at: NOW - 2 * DAY }, { jobId: 'b', at: NOW }, { jobId: 'c', at: NOW }, { jobId: 'zzz', at: NOW }]);
  assert.deepEqual(changed.map(j => j.id), ['a'], 'b already moved past applied, c was never approved, zzz is unknown');
  assert.deepEqual(plain(changed[0].track.history), [{ stage: 'applied', at: NOW - 2 * DAY }]);
});

