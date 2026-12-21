// C10a (docs/CONTRACT.md): the agent feed. Ranks the jobs the board search kept by fit with the master. No model.
import { fit } from './match.js';

const MAX = 100;
export function rankFeed(jobs, master, criteria = {}) {
  return (jobs || []).map(job => ({ job, fit: fit(job, master, criteria) }))
    .filter(x => !x.fit.reason)
    .sort((a, b) => (b.fit.score ?? -1) - (a.fit.score ?? -1) || b.fit.matched.length - a.fit.matched.length || (b.job.posted || 0) - (a.job.posted || 0))
    .slice(0, MAX);
}
