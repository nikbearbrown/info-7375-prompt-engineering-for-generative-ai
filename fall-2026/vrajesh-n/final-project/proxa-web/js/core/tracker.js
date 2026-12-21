// C9 (docs/CONTRACT.md): the application tracker. Pure: stages on the job record, the board, follow-ups and CSV.
// A job is applied only when the user says so; nothing here contacts anyone or submits anything.
export const STAGES = ['approved', 'applied', 'interviewing', 'offer', 'rejected', 'withdrawn'];
const COLUMNS = [['approved', 'Approved', ['approved']], ['applied', 'Applied', ['applied']], ['interviewing', 'Interviewing', ['interviewing']],
  ['offer', 'Offer', ['offer']], ['closed', 'Closed', ['rejected', 'withdrawn']]];
const DAY = 864e5, FOLLOW_UP_DAYS = 14, MAX_HISTORY = 50, MAX_NOTES = 2000;

// Only resumes the user approved can be tracked; one tracked once stays tracked after a later refuse.
const trackable = job => job?.decision?.decision === 'approve' || !!job?.track;
export const stageOf = job => (job?.track?.stage && STAGES.includes(job.track.stage) ? job.track.stage : job?.decision?.decision === 'approve' ? 'approved' : null);
const base = job => job.track || { stage: 'approved', history: [], notes: '' };
const mustTrack = job => { if (!trackable(job)) throw new Error('Only a job whose resume you approved can be tracked'); };

export function moveTo(job, stage, now = Date.now()) {
  if (!STAGES.includes(stage)) throw new Error(`Unknown stage: ${stage}`);
  mustTrack(job);
  if (stageOf(job) === stage) return job.track ?? base(job);
  const t = base(job);
  return { stage, history: [...(t.history || []), { stage, at: now }].slice(-MAX_HISTORY), notes: t.notes || '' };
}

export function setNotes(job, text) {
  mustTrack(job);
  return { ...base(job), notes: String(text ?? '').slice(0, MAX_NOTES) };
}

// When the job last moved: its last tracked move, else its approval, else when it was saved.
export const lastMove = job => job.track?.history?.at(-1)?.at || job.decision?.at || job.added || 0;
const appliedAt = job => (job.track?.history || []).find(h => h.stage === 'applied')?.at || 0;

export function board(jobs, now = Date.now()) {
  const cards = jobs.filter(j => stageOf(j)).map(job => {
    const stage = stageOf(job), at = lastMove(job), days = Math.max(0, Math.floor((now - at) / DAY));
    return { job, stage, at, days, followUp: stage === 'applied' && days >= FOLLOW_UP_DAYS };
  });
  return COLUMNS.map(([key, title, stages]) => ({ key, title, cards: cards.filter(c => stages.includes(c.stage)).sort((a, b) => b.at - a.at) }));
}

export function summary(jobs, now = Date.now()) {
  const out = Object.fromEntries(STAGES.map(s => [s, 0]));
  for (const j of jobs) { const s = stageOf(j); if (s) out[s]++; }
  out.appliedThisWeek = jobs.filter(j => stageOf(j) && (j.track?.history || []).some(h => h.stage === 'applied' && now - h.at <= 7 * DAY)).length;
  return out;
}

// A cell that a spreadsheet would read as a formula is prefixed with ' (CSV injection).
const cell = v => {
  let s = String(v ?? '');
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
// The user's own calendar day, not UTC: a move on a Boston evening is that day.
export const localDay = t => { if (!t) return ''; const d = new Date(t), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };
const day = localDay;
export function toCsv(jobs) {
  const rows = jobs.filter(j => stageOf(j)).sort((a, b) => lastMove(b) - lastMove(a))
    .map(j => [j.company, j.title, j.location, stageOf(j), day(lastMove(j)), day(appliedAt(j)), j.url, j.track?.notes]);
  return [['Company', 'Title', 'Location', 'Stage', 'Last move', 'Applied', 'Posting', 'Notes'], ...rows].map(r => r.map(cell).join(',')).join('\r\n');
}

// C9c: marks the user made in the side panel. Only a known job still at "approved" moves, to applied at the mark's time.
export function applyMarks(jobs, marks) {
  const byId = new Map(jobs.map(j => [j.id, j])), changed = new Map();
  for (const m of [...(marks || [])].sort((a, b) => a.at - b.at)) {
    const job = changed.get(m.jobId) || byId.get(m.jobId);
    if (job && stageOf(job) === 'approved' && Number.isFinite(m.at)) changed.set(job.id, { ...job, track: moveTo(job, 'applied', m.at) });
  }
  return [...changed.values()];
}
