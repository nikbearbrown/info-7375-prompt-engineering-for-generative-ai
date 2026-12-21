// C12c, C12d (docs/CONTRACT.md): agent sessions and the Home queue. Pure. A session is the record of one Create resume:
// every step the agent took and every action the user took, appended in order and never edited, plus the C11 chat.
// Sessions live on the job record (job.sessions), in this browser only.
import { board } from './tracker.js';

export const MAX_STEPS = 200, MAX_SESSIONS = 10;
const MAX_DATA = 20000, MAX_CHAT = 50, MAX_TURN = 4000;

const uid = () => globalThis.crypto?.randomUUID?.() || `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
const capData = data => data && typeof data === 'object'
  ? Object.fromEntries(Object.entries(data).map(([k, v]) => [k, typeof v === 'string' ? v.slice(0, MAX_DATA) : Array.isArray(v) ? v.slice(0, 100) : v]))
  : null;

export const newSession = ({ provider = '', now = Date.now() } = {}) => ({ id: uid(), at: now, provider, steps: [], chat: [] });

export function addStep(session, kind, text, data = null, now = Date.now()) {
  const steps = session.steps || [];
  if (steps.length >= MAX_STEPS) return session;
  const step = steps.length === MAX_STEPS - 1
    ? { at: now, kind: 'limit', text: `This session reached ${MAX_STEPS} steps; later steps are not recorded.` }
    : { at: now, kind, text: String(text ?? ''), ...(data ? { data: capData(data) } : {}) };
  return { ...session, steps: [...steps, step] };
}

export const addChat = (session, role, text, now = Date.now()) =>
  ({ ...session, chat: [...(session.chat || []), { at: now, role, text: String(text ?? '').slice(0, MAX_TURN) }].slice(-MAX_CHAT) });

// The same session id replaces its old copy; a new one is added, and only the last MAX_SESSIONS are kept.
export function withSession(job, session) {
  const list = job.sessions || [];
  const i = list.findIndex(s => s.id === session.id);
  const sessions = i >= 0 ? list.map((s, k) => (k === i ? session : s)) : [...list, session].slice(-MAX_SESSIONS);
  return { ...job, sessions };
}

export const latest = job => job?.sessions?.at(-1) || null;
const activity = job => { const s = latest(job); return s ? Math.max(s.at || 0, s.steps?.at(-1)?.at || 0) : job.added || 0; };

export const agentList = jobs => jobs.filter(j => latest(j) || j.tailored)
  .map(job => ({ job, session: latest(job), at: activity(job) }))
  .sort((a, b) => b.at - a.at);

const statusOf = j => j.decision?.decision || j.status;
export function homeQueue(jobs, now = Date.now()) {
  const items = [];
  for (const job of jobs) if (statusOf(job) === 'ready') items.push({ kind: 'review', job, at: job.added || 0 });
  for (const col of board(jobs, now)) for (const c of col.cards) {
    if (c.stage === 'approved') items.push({ kind: 'apply', job: c.job, at: c.at });
    else if (c.stage === 'interviewing') items.push({ kind: 'interview', job: c.job, at: c.at });
    else if (c.followUp) items.push({ kind: 'follow', job: c.job, at: c.at });
  }
  return items.sort((a, b) => b.at - a.at);
}

// C13d: what the user did in the extension with a handoff (fill, draft, applied), appended to the session the handoff
// came from, or the job's latest if that one is gone. Unknown jobs are ignored. Returns only the jobs that changed.
export function logEvents(jobs, events) {
  const byId = new Map(jobs.map(j => [j.id, j])), changed = new Map();
  for (const e of [...(events || [])].sort((a, b) => a.at - b.at)) {
    const job = changed.get(e.jobId) || byId.get(e.jobId);
    if (!job) continue;
    const s = job.sessions?.find(x => x.id === e.sessionId) || latest(job)
      || addStep(newSession({ provider: job.provider || '', now: e.at }), 'note', 'This job was made before sessions were recorded; only its result was kept.', null, e.at);
    changed.set(job.id, withSession(job, addStep(s, e.kind, e.text, null, e.at)));
  }
  return [...changed.values()];
}
