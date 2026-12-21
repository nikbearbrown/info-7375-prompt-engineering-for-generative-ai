// C5 matching (docs/CONTRACT.md). No model: the finder's existing screens, then skill overlap with the master.
// Deterministic for a given job, master, criteria and time (the finder's "posted within" check reads the clock).
import { makeOpts, quickReject, screen } from '../finder.js';

// Skills of 3 letters or fewer ("Go", "R", "C") must match their exact case, so the word "go" is not the language (R27).
export const skillRe = k => new RegExp('(?<![A-Za-z0-9])' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-z0-9])', k.length <= 3 ? '' : 'i');
const minOf = c => Number.isFinite(Number(c.minSkills)) && Number(c.minSkills) > 0 ? Number(c.minSkills) : 2;

// Title, company, location and age only: cheap, needs no job description (the loop runs it before reading one, R24).
export const preScreen = (job, criteria = {}) => quickReject(job, makeOpts(criteria));

export function matchJob(job, master, criteria = {}) {
  const o = makeOpts(criteria);
  const r = quickReject(job, o);
  if (r) return { ok: false, reason: r, matched: [] };
  const s = screen(job, o);
  if (s.drop) return { ok: false, reason: s.drop, matched: [] };
  const text = `${job.title || ''}\n${job.description || ''}`;
  const matched = (master.skills || []).filter(k => skillRe(k).test(text));
  if (matched.length < minOf(criteria)) return { ok: false, reason: 'low-overlap', matched };
  return { ok: true, reason: '', matched, flags: s.flags || [] };
}
