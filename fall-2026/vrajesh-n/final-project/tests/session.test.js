// C12c and C12d (docs/CONTRACT.md): agent sessions and the Home queue. Written before core/session.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newSession, addStep, addChat, withSession, latest, agentList, homeQueue, MAX_STEPS, MAX_SESSIONS } from '../proxa-web/js/core/session.js';

const DAY = 864e5, NOW = 1_800_000_000_000;

test('C12c steps are appended in order, never edited, and capped', () => {
  const s0 = newSession({ provider: 'claude', now: 1 });
  assert.equal(s0.provider, 'claude'); assert.deepEqual(s0.steps, []); assert.deepEqual(s0.chat, []); assert.ok(s0.id);
  const s1 = addStep(s0, 'job', 'Session started', null, 2);
  const s2 = addStep(s1, 'reply', 'The model answered', { text: 'x'.repeat(30000) }, 3);
  assert.equal(s0.steps.length, 0, 'the old session is not changed');
  assert.deepEqual(s2.steps.map(x => x.kind), ['job', 'reply']);
  assert.equal(s2.steps[1].data.text.length, 20000);
  assert.equal(s2.steps[1].at, 3);
  let s = s0;
  for (let i = 0; i < 250; i++) s = addStep(s, 'note', `step ${i}`, null, i);
  assert.equal(s.steps.length, MAX_STEPS);
  assert.equal(s.steps.at(-1).kind, 'limit');
  assert.equal(s.steps.at(-2).text, `step ${MAX_STEPS - 2}`);
});

test('C12c the chat keeps capped turns; a job keeps its last sessions', () => {
  let s = newSession({ provider: 'claude', now: 1 });
  for (let i = 0; i < 60; i++) s = addChat(s, i % 2 ? 'copilot' : 'user', 'y'.repeat(5000), i);
  assert.equal(s.chat.length, 50);
  assert.equal(s.chat[0].text.length, 4000);
  let job = { id: 'j1' };
  const first = newSession({ provider: 'claude', now: 1 });
  for (let i = 0; i < 12; i++) job = withSession(job, i === 0 ? first : newSession({ provider: 'claude', now: i + 1 }));
  assert.equal(job.sessions.length, MAX_SESSIONS);
  assert.ok(!job.sessions.some(x => x.id === first.id), 'the oldest session went first');
  const last = latest(job), updated = addStep(last, 'approve', 'You approved the resume', null, 99);
  job = withSession(job, updated);
  assert.equal(job.sessions.length, MAX_SESSIONS, 'the same session is replaced, not added');
  assert.equal(latest(job).steps.at(-1).kind, 'approve');
  assert.equal(latest({ id: 'x' }), null);
});

test('C12c the Agent list holds jobs with a session or a resume, latest activity first', () => {
  const s = (at, stepAt) => ({ ...newSession({ provider: 'claude', now: at }), steps: stepAt ? [{ at: stepAt, kind: 'note', text: '' }] : [] });
  const jobs = [
    { id: 'old', added: 5, tailored: { summary: '' } },
    { id: 'none', added: 50 },
    { id: 'a', added: 1, sessions: [s(10, 40)] },
    { id: 'b', added: 1, sessions: [s(20, 0)] },
  ];
  assert.deepEqual(agentList(jobs).map(x => x.job.id), ['a', 'b', 'old']);
  assert.equal(agentList(jobs).find(x => x.job.id === 'old').session, null);
});

test('C12d Home lists what needs you: review, apply, follow up, interview', () => {
  const approve = at => ({ decision: 'approve', at, proposal: {} });
  const jobs = [
    { id: 'review', status: 'ready', added: NOW - DAY },
    { id: 'failed', status: 'check-failed', added: NOW - DAY },
    { id: 'apply', status: 'ready', decision: approve(NOW - 2 * DAY) },
    { id: 'follow', status: 'ready', decision: approve(NOW - 30 * DAY), track: { stage: 'applied', history: [{ stage: 'applied', at: NOW - 20 * DAY }], notes: '' } },
    { id: 'fresh', status: 'ready', decision: approve(NOW - 3 * DAY), track: { stage: 'applied', history: [{ stage: 'applied', at: NOW - 3 * DAY }], notes: '' } },
    { id: 'talk', status: 'ready', decision: approve(NOW - 9 * DAY), track: { stage: 'interviewing', history: [{ stage: 'interviewing', at: NOW - 4 * DAY }], notes: '' } },
    { id: 'refused', status: 'ready', decision: { decision: 'refuse', at: NOW } },
  ];
  const q = homeQueue(jobs, NOW);
  assert.deepEqual(q.map(x => [x.kind, x.job.id]), [['review', 'review'], ['apply', 'apply'], ['interview', 'talk'], ['follow', 'follow']]);
  assert.deepEqual(homeQueue([], NOW), []);
});
