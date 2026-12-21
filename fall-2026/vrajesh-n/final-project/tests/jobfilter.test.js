// C14 (docs/CONTRACT.md): Jobs that filter like filters. Written before core/jobfilter.js and finder.js fetchBoards.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { MASTER } from './fixtures.js';
import { fetchBoards, DEFAULTS, placeLabel } from '../proxa-web/js/finder.js';
import { FILTER_DEFAULTS, POSTED, EXPERIENCE, filterJobs, changedFilters, needsDetail, MAX_DETAIL } from '../proxa-web/js/core/jobfilter.js';

const NOW = 1_800_000_000_000, H = 3600e3;
const J = (id, o = {}) => ({ id, title: 'Software Engineer', company: 'Acme', location: 'Boston, MA', posted: NOW - 2 * H, board: 'lever', description: 'Python and React.', ...o });
const C = (o = {}) => ({ ...FILTER_DEFAULTS, roles: '', exclude: 'senior', skipCompanies: '', hours: 0, maxYears: 0, usOnly: false, skipDefense: false, ...o });
const ids = r => r.items.map(x => x.job.id);

test('C14a filter defaults match the finder defaults the loop and the extension use', () => {
  for (const k of ['hours', 'maxYears', 'usOnly', 'skipDefense']) assert.equal(FILTER_DEFAULTS[k], DEFAULTS[k], k);
  assert.deepEqual(POSTED.map(([h]) => h), [24, 72, 168, 720, 0]);
  assert.deepEqual(EXPERIENCE.map(([y]) => y), [1, 2, 3, 5, 0]);
  assert.equal(FILTER_DEFAULTS.sort, 'match');
  assert.equal(changedFilters(FILTER_DEFAULTS), 0);
  assert.equal(changedFilters({ ...FILTER_DEFAULTS, hours: 24, remote: true, q: 'stripe' }), 3);
});

test('C14a fetchBoards keeps every title match whatever its age or place, and reads no Greenhouse description', async () => {
  const calls = [];
  const f = async url => {
    calls.push(url);
    const body = url.includes('boards-api.greenhouse.io/v1/boards/acme/jobs') ? { jobs: [
      { id: 1, title: 'Software Engineer', location: { name: 'London, UK' }, absolute_url: 'https://x/1', first_published: '2020-01-01T00:00:00Z' },
      { id: 2, title: 'Senior Software Engineer', location: { name: 'Boston, MA' }, absolute_url: 'https://x/2', first_published: '2026-12-19T00:00:00Z' },
      { id: 3, title: 'Account Executive', location: { name: 'Boston, MA' }, absolute_url: 'https://x/3', first_published: '2026-12-19T00:00:00Z' },
      { id: 4, title: 'Backend Engineer', location: { name: 'Remote, US' }, absolute_url: 'https://x/4', first_published: '2026-12-19T00:00:00Z' }] }
      : url.includes('api.lever.co') ? [{ id: 'a', text: 'Software Engineer', categories: { location: 'Austin, TX' }, hostedUrl: 'https://l/a', createdAt: 5, descriptionPlain: 'Go.', lists: [] }] : {};
    return { ok: true, json: async () => body };
  };
  const r = await fetchBoards({ ...DEFAULTS, roles: 'software engineer, backend', exclude: 'senior', skipCompanies: 'skipme', boards: 'greenhouse:acme, lever:skipme, lever:other' }, () => {}, f);
  assert.deepEqual(r.jobs.map(j => j.id).sort(), ['gh:acme:1', 'gh:acme:4', 'lv:other:a']);
  assert.ok(!calls.some(u => /jobs\/\d+$/.test(u)), 'no Greenhouse detail call at search time');
  assert.equal(r.stats.boards, 3);
  const gh = r.jobs.find(j => j.id === 'gh:acme:1');
  assert.equal(needsDetail(gh), true);
  assert.equal(needsDetail(r.jobs.find(j => j.id === 'lv:other:a')), false);
  assert.equal(needsDetail({ ...gh, read: true }), false);
});

test('C14a date posted: within the hours chosen; a job with no date only with any time', () => {
  const jobs = [J('new', { posted: NOW - 5 * H }), J('old', { posted: NOW - 100 * H }), J('nodate', { posted: 0 })];
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ hours: 24 }), NOW)), ['new']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ hours: 168 }), NOW)).sort(), ['new', 'old']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ hours: 0 }), NOW)).sort(), ['new', 'nodate', 'old']);
});

test('C14a location, remote, defense, sponsorship, agencies', () => {
  const jobs = [J('bos'), J('lon', { location: 'London, UK' }), J('rem', { location: 'Remote, US' }), J('def', { company: 'Anduril' }),
    J('nosp', { description: 'Python. We are unable to sponsor visas.' }), J('agency', { description: 'Python. On behalf of our client, a bank.' })];
  assert.ok(!ids(filterJobs(jobs, MASTER, C({ usOnly: true }), NOW)).includes('lon'));
  assert.ok(ids(filterJobs(jobs, MASTER, C({ usOnly: false }), NOW)).includes('lon'));
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ remote: true }), NOW)), ['rem']);
  assert.ok(!ids(filterJobs(jobs, MASTER, C({ skipDefense: true }), NOW)).includes('def'));
  assert.ok(!ids(filterJobs(jobs, MASTER, C({ hideNoSponsor: true }), NOW)).includes('nosp'));
  assert.ok(ids(filterJobs(jobs, MASTER, C(), NOW)).includes('nosp'));
  assert.ok(!ids(filterJobs(jobs, MASTER, C({ hideAgency: true }), NOW)).includes('agency'));
});

test('C14a United States only: foreign places out, US ones in, whatever the capitals', () => {
  const at = l => J(l, { location: l });
  const places = ['Remote - Estonia', 'Athens, Greece', 'Tallinn', 'Auckland, New Zealand', 'Remote - United States', 'Remote, USA', 'New York, NY', 'Toronto, Canada; New York, NY', 'Remote', ''];
  const kept = ids(filterJobs(places.map(at), MASTER, C({ usOnly: true }), NOW));
  assert.deepEqual(kept, ['Remote - United States', 'Remote, USA', 'New York, NY', 'Toronto, Canada; New York, NY', 'Remote', '']);
});

test('C14b experience applies once a description is read; an unread job is kept, unscored and last', () => {
  const jobs = [J('five', { description: 'Python. 5+ years of experience.' }), J('two', { description: 'Python. 2+ years of experience.' }),
    J('unread', { board: 'greenhouse', description: '', posted: NOW - H })];
  const r = filterJobs(jobs, MASTER, C({ maxYears: 3 }), NOW);
  assert.deepEqual(ids(r), ['two', 'unread']);
  const u = r.items.find(x => x.job.id === 'unread');
  assert.equal(u.pending, true); assert.equal(u.fit.score, null);
  assert.deepEqual(r.pending.map(j => j.id), ['unread']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ maxYears: 0 }), NOW)).sort(), ['five', 'two', 'unread']);
});

test('C14b at most 80 unread jobs are asked for at a time, newest first, only among those shown', () => {
  const jobs = Array.from({ length: 120 }, (_, i) => J(`g${i}`, { board: 'greenhouse', description: '', posted: NOW - i * 60e3 }));
  jobs.push(J('lon', { board: 'greenhouse', description: '', location: 'London, UK' }));
  const r = filterJobs(jobs, MASTER, C({ usOnly: true }), NOW);
  assert.equal(MAX_DETAIL, 80);
  assert.equal(r.pending.length, 80);
  assert.equal(r.pending[0].id, 'g0');
  assert.ok(!r.pending.some(j => j.id === 'lon'));
});

test('C14a text search over title, company, location and matched skills; order by match or newest', () => {
  const jobs = [J('a', { company: 'Stripe', description: 'Python, React, AWS.', posted: NOW - 9 * H }), J('b', { company: 'Figma', description: 'Python and Kubernetes.', posted: NOW - H }),
    J('c', { title: 'Backend Engineer', location: 'Denver, CO', description: 'FastAPI.' })];
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ q: 'stripe' }), NOW)), ['a']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ q: 'denver' }), NOW)), ['c']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ q: 'fastapi' }), NOW)), ['c']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ q: 'backend' }), NOW)), ['c']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ sort: 'match' }), NOW)), ['a', 'c', 'b']);
  assert.deepEqual(ids(filterJobs(jobs, MASTER, C({ sort: 'newest' }), NOW)), ['b', 'c', 'a']);
  assert.equal(filterJobs(jobs, MASTER, C(), NOW).total, 3);
});

test('C14c the Jobs page has no board list; Settings has the background rules', () => {
  const app = readFileSync(new URL('../proxa-web/js/app.js', import.meta.url), 'utf8');
  const jobsSrc = app.slice(app.indexOf('async function jobsPage'), app.indexOf('/* ---------------- agent sessions'));
  assert.ok(!/c-boards|c-exclude|c-skip/.test(jobsSrc), 'boards, excluded words and skipped companies are not on the Jobs page');
  assert.ok(/id="c-boards"/.test(app) && /id="c-exclude"/.test(app) && /id="c-skip"/.test(app), 'they are in Settings');
});

test('C14a a job in several places shows a US place first and how many more', () => {
  assert.equal(placeLabel('Remote, Canada; Remote, United States'), 'Remote, United States +1', 'GitLab, demo dry run 2026-12-21');
  assert.equal(placeLabel('Toronto, ON; New York, NY; London'), 'New York, NY +2');
  assert.equal(placeLabel('Boston, MA'), 'Boston, MA');
  assert.equal(placeLabel('London; Berlin'), 'London +1', 'no US place: the first one');
  assert.equal(placeLabel(' Remote ; '), 'Remote', 'empty parts are not counted');
  assert.equal(placeLabel(''), '');
  assert.equal(placeLabel(undefined), '');
  const app = readFileSync(new URL('../proxa-web/js/app.js', import.meta.url), 'utf8');
  assert.ok(!/location\.split\(/.test(app), 'every place in the app uses placeLabel');
});
