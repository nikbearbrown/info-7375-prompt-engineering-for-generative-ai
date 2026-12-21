// C14 (docs/CONTRACT.md): the Jobs page filters. Pure. The board search (finder.js fetchBoards) keeps every job whose
// title matches; these filters then run on that list in the browser, with no new search.
import { fit } from './match.js';
import { makeOpts, quickReject } from '../finder.js';

export const POSTED = [[24, 'Past 24 hours'], [72, 'Past 3 days'], [168, 'Past week'], [720, 'Past month'], [0, 'Any time']];
export const EXPERIENCE = [[1, 'Up to 1 year'], [2, 'Up to 2 years'], [3, 'Up to 3 years'], [5, 'Up to 5 years'], [0, 'Any experience']];
export const FILTER_DEFAULTS = { hours: 72, maxYears: 3, usOnly: true, remote: false, skipDefense: true, hideNoSponsor: false, hideAgency: false, sort: 'match', q: '' };
export const MAX_DETAIL = 80;

export const changedFilters = c => Object.keys(FILTER_DEFAULTS).filter(k => k !== 'sort' && (c[k] ?? FILTER_DEFAULTS[k]) !== FILTER_DEFAULTS[k]).length;

// A Greenhouse job comes without its description; it is read once, when the filters show it (C14b).
export const needsDetail = j => j.board === 'greenhouse' && !j.read && !j.description;

const placeOpts = c => makeOpts({ roles: '', exclude: '', skipCompanies: '', hours: 0, usOnly: !!c.usOnly, skipDefense: !!c.skipDefense });

export function filterJobs(jobs, master, criteria = {}, now = Date.now()) {
  const c = { ...FILTER_DEFAULTS, ...criteria };
  const hours = Number(c.hours) || 0, q = String(c.q || '').trim().toLowerCase(), place = placeOpts(c);
  const items = [];
  for (const job of jobs || []) {
    if (hours && (!job.posted || now - job.posted > hours * 3600e3)) continue;
    if (quickReject(job, place)) continue;
    if (c.remote && !/remote/i.test(job.location || '')) continue;
    const pending = needsDetail(job);
    const f = fit(job, master, c);
    if (f.reason) continue;
    if (c.hideNoSponsor && f.flags.includes('No sponsorship')) continue;
    if (c.hideAgency && f.flags.includes('Agency')) continue;
    if (q && ![job.title, job.company, job.location, ...f.matched].some(s => String(s || '').toLowerCase().includes(q))) continue;
    items.push({ job, fit: pending ? { ...f, score: null } : f, pending });
  }
  const newest = (a, b) => (b.job.posted || 0) - (a.job.posted || 0);
  items.sort(c.sort === 'newest' ? newest
    : (a, b) => a.pending - b.pending || (b.fit.score ?? -1) - (a.fit.score ?? -1) || b.fit.matched.length - a.fit.matched.length || newest(a, b));
  const pending = items.filter(x => x.pending).map(x => x.job).sort((a, b) => (b.posted || 0) - (a.posted || 0)).slice(0, MAX_DETAIL);
  return { items, total: items.length, pending };
}
