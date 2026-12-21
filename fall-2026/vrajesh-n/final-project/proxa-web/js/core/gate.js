// C2 human gate (docs/CONTRACT.md). An approval is bound to the exact HTML the user saw, the master it came from
// and the job description, by SHA-256. Any change, or 24 hours passing, and the approval stops counting.
import { checkTailored } from './trace.js';

export const DECISIONS = ['approve', 'refuse', 'defer'];
export const MAX_AGE_MS = 24 * 3600e3;

// Key-sorted JSON, so the same master always hashes the same regardless of key order.
export const canonical = v => JSON.stringify(v, (k, x) => x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.entries(x).sort(([a], [b]) => a < b ? -1 : 1)) : x);

// C18a (review V1): after the master changes, a resume written from the old one is checked again against the new one.
// A failure takes it back to check-failed and drops any approval; a pass is ready again with no problems.
export function recheckJob(job, master, bannedWords = '') {
  if (!job?.tailored || !['ready', 'check-failed'].includes(job.status)) return job;
  const { ok, problems } = checkTailored(job.tailored, master, { bannedWords });
  return ok ? { ...job, status: 'ready', problems: [] } : { ...job, status: 'check-failed', problems, decision: null };
}

export async function sha256(s) {
  const d = await globalThis.crypto.subtle.digest('SHA-256', new TextEncoder().encode(String(s)));
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, '0')).join('');
}
// The job is identified by id, company, title, url and description together (review R16), not the description alone.
const jobOf = job => ({ id: job.id, company: job.company, title: job.title, url: job.url, description: job.description || job.jd || '' });
const hashes = async ({ job, master, html }) => ({ resumeHash: await sha256(html), masterHash: await sha256(canonical(master)), jdHash: await sha256(canonical(jobOf(job))) });

export async function makeProposal({ job, master, html, now = Date.now() }) {
  if (typeof html !== 'string' || !html) throw new Error('Nothing to approve: the resume is empty.');
  if (!jobOf(job).description) throw new Error('Nothing to approve against: the job has no description.');
  return { jobId: job.id, ...(await hashes({ job, master, html })), createdAt: now };
}

export function decide(proposal, decision, at = Date.now()) {
  if (!DECISIONS.includes(decision)) throw new Error(`Unknown decision "${decision}". Use approve, refuse or defer.`);
  return { proposal, decision, at };
}

export async function check(d, current, now = Date.now()) {
  if (d?.decision !== 'approve') return { valid: false, reason: 'not-approved' };
  const p = d.proposal;
  if (!p || typeof p.resumeHash !== 'string' || !Number.isFinite(d.at) || !Number.isFinite(p.createdAt)) return { valid: false, reason: 'malformed' };
  // Both the approval and the proposal it approved must be from the last 24 hours, and not from the future (R15).
  const fresh = t => now - t >= 0 && now - t < MAX_AGE_MS;
  if (!fresh(d.at) || !fresh(p.createdAt) || d.at < p.createdAt) return { valid: false, reason: 'expired' };
  const h = await hashes(current);
  if (h.resumeHash !== p.resumeHash) return { valid: false, reason: 'resume-changed' };
  if (h.masterHash !== p.masterHash) return { valid: false, reason: 'master-changed' };
  if (h.jdHash !== p.jdHash) return { valid: false, reason: 'jd-changed' };
  return { valid: true, reason: '' };
}
