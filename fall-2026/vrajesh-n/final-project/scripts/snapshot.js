// One-off: saves public job postings for the evaluation, then splits them into dev and held-out.
// NETWORK: public Greenhouse and Ashby job-board JSON (the same endpoints the app reads). No login, no scraping of HTML pages.
// Usage: node scripts/snapshot.js   -> eval/data/jobs-<date>.json and eval/split.json
import fs from 'node:fs';
import { createHash } from 'node:crypto';
import { makeOpts, quickReject, stripHtml } from '../proxa-web/js/finder.js';

const BOARDS = ['greenhouse:stripe', 'greenhouse:databricks', 'greenhouse:figma', 'greenhouse:airbnb', 'greenhouse:cloudflare', 'greenhouse:discord', 'greenhouse:robinhood', 'greenhouse:vercel', 'ashby:ramp', 'ashby:notion'];
const PER_BOARD = 5, HELDOUT_SHARE = 0.3;
const o = makeOpts({ hours: 0 });   // role and exclude filters only; age does not matter for a saved set

const get = async u => { const r = await fetch(u); if (!r.ok) throw new Error(`${r.status} ${u}`); return r.json(); };
const fetchers = {
  greenhouse: async t => (await get(`https://boards-api.greenhouse.io/v1/boards/${t}/jobs?content=true`)).jobs.map(x => ({
    id: `gh:${t}:${x.id}`, board: 'greenhouse', company: x.company_name || t, title: x.title, location: x.location?.name || '',
    url: x.absolute_url, posted: Date.parse(x.updated_at) || 0, description: stripHtml(x.content) })),
  ashby: async t => (await get(`https://api.ashbyhq.com/posting-api/job-board/${t}`)).jobs.filter(x => x.isListed !== false).map(x => ({
    id: `ab:${t}:${x.id}`, board: 'ashby', company: t, title: x.title, location: x.location || '',
    url: x.jobUrl, posted: Date.parse(x.publishedAt) || 0, description: x.descriptionPlain || stripHtml(x.descriptionHtml) })),
};

const jobs = [], boards = [];
for (const b of BOARDS) {
  const [kind, token] = b.split(':');
  try {
    const all = (await fetchers[kind](token)).filter(j => !quickReject(j, o) && j.description.length > 400);
    all.sort((a, b) => a.id < b.id ? -1 : 1);   // deterministic pick
    jobs.push(...all.slice(0, PER_BOARD)); boards.push({ board: b, matchingTitles: all.length, kept: Math.min(PER_BOARD, all.length) });
  } catch (e) { boards.push({ board: b, error: e.message }); }
}
const day = new Date().toISOString().slice(0, 10);
fs.mkdirSync('eval/data', { recursive: true });
fs.writeFileSync(`eval/data/jobs-${day}.json`, JSON.stringify({ fetchedAt: new Date().toISOString(), label: 'public job postings', boards, jobs }, null, 1));

// Split by a hash of the job id, so it does not depend on order or on anything Claude or I could tune.
const heldout = j => createHash('sha256').update(j.id).digest()[0] < 256 * HELDOUT_SHARE;
const split = { rule: `sha256(job.id)[0] < ${256 * HELDOUT_SHARE} -> heldout`, file: `eval/data/jobs-${day}.json`,
  dev: jobs.filter(j => !heldout(j)).map(j => j.id), heldout: jobs.filter(heldout).map(j => j.id) };
fs.writeFileSync('eval/split.json', JSON.stringify(split, null, 1));
console.log(JSON.stringify({ boards, total: jobs.length, dev: split.dev.length, heldout: split.heldout.length }, null, 1));
