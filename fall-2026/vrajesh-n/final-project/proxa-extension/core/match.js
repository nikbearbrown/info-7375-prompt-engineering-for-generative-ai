// C8b (docs/CONTRACT.md): how well one posting fits the master, for the job page panel. No model, deterministic.
// The C5 screens explain a drop; skills give the overlap. Missing skills are shown as gaps, never added to a resume (C1).
// The extension keeps a byte-for-byte copy (tests/job-panel.test.js).
import { makeOpts, quickReject, screen } from '../finder.js';
import { skillRe } from './criteria.js';
import { masterText } from './trace.js';
import { SKILLS } from './skills.js';

// In a posting, a skill name that is also an everyday word ("React", "Go", "Rust") counts only in its exact case.
const termRe = k => new RegExp('(?<![A-Za-z0-9])' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-z0-9+#])', k.length <= 3 || /^[A-Z][a-z]+$/.test(k) ? '' : 'i');
const anyIn = (names, text, re) => names.some(n => re(n).test(text));

export function fit(job, master, criteria = {}) {
  // The user opened this page, so how old the posting is does not matter here.
  const o = makeOpts({ ...criteria, hours: 0 });
  const s = screen(job, o);
  const reason = quickReject(job, o) || s.drop || '';
  const text = `${job.title || ''}\n${job.description || ''}`;
  const matched = (master.skills || []).filter(k => skillRe(k).test(text));
  const mine = masterText(master);
  const company = String(job.company || '');
  const missing = SKILLS.filter(names => anyIn(names, text, termRe) && !anyIn(names, mine, skillRe) && !anyIn(names, company, skillRe)).map(([name]) => name);
  const n = matched.length + missing.length;
  return { reason, flags: s.flags || [], matched, missing, score: n ? Math.round((100 * matched.length) / n) : null };
}
