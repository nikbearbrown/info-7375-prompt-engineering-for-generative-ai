// C10 (docs/CONTRACT.md): the agent feed ranking. Written before core/feed.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MASTER } from './fixtures.js';
import { rankFeed } from '../proxa-web/js/core/feed.js';

const J = (id, description, o = {}) => ({ id, title: 'Software Engineer', company: 'Acme', location: 'Boston, MA', posted: 1000, description, ...o });
const C = { roles: '', exclude: 'senior', hours: 0 };

test('C10a ranked by skill overlap, then matched skills, then newest; no score last', () => {
  const r = rankFeed([
    J('half', 'Python and Kubernetes.'),                       // 1 of 2: 50
    J('none', 'A friendly team that values kindness.'),        // no listed skill: null
    J('full-new', 'Python, React and AWS.', { posted: 3000 }), // 3 of 3: 100, newer
    J('full-old', 'Python, React and AWS.', { posted: 2000 }),
    J('full-few', 'Python only.', { posted: 9000 }),           // 1 of 1: 100, fewer matched
  ], MASTER, C);
  assert.deepEqual(r.map(x => x.job.id), ['full-new', 'full-old', 'full-few', 'half', 'none']);
  assert.equal(r[0].fit.score, 100);
  assert.deepEqual([...r[3].fit.missing], ['Kubernetes']);
  assert.equal(r[4].fit.score, null);
});

test('C10a a job with a screen reason is dropped, and at most 100 are kept', () => {
  const r = rankFeed([J('ok', 'Python.'), J('clear', 'Python. Active TS/SCI clearance required.'), J('senior', 'Python.', { title: 'Senior Software Engineer' })], MASTER, C);
  assert.deepEqual(r.map(x => x.job.id), ['ok']);
  assert.equal(rankFeed(Array.from({ length: 150 }, (_, i) => J(`j${i}`, 'Python.')), MASTER, C).length, 100);
  assert.deepEqual(rankFeed([], MASTER, C), []);
});
