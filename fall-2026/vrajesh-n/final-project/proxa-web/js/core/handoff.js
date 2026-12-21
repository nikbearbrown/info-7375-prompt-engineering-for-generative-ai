// C6b (docs/CONTRACT.md): what the app hands the Proxa extension so it can fill one application form. Built only from
// a valid approval (C2 check), contact details only from the master, the resume file the user approved, and the
// approval's own expiry. C7 adds the profile values, and the master, the job's title, company and description and the
// banned words, so the side panel can draft and check answers to free-text questions. It never gets the tailored JSON.
import { check, MAX_AGE_MS } from './gate.js';
import { profileFields } from './profile.js';

const full = u => (/^https?:\/\//i.test(u) ? u : `https://${u}`);
export function fillFields(m) {
  const parts = String(m.name || '').trim().split(/\s+/).filter(Boolean);
  const links = String(m.links || '').split(/[\s|,;]+/).filter(x => !x.includes('@') && /\.[a-z]{2,}/i.test(x));
  const linkedin = links.find(l => /linkedin\.com/i.test(l)) || '', github = links.find(l => /github\.com/i.test(l)) || '';
  const website = links.find(l => l !== linkedin && l !== github) || '';
  return {
    firstName: parts[0] || '', lastName: parts.slice(1).join(' '), fullName: parts.join(' '),
    email: m.email || '', phone: m.phone || '', location: m.location || '',
    linkedin: linkedin && full(linkedin), github: github && full(github), website: website && full(website),
  };
}

// The employer's hosted application form. Greenhouse ids carry the board and job; Lever and Ashby use the posting URL.
export function formUrl(job) {
  const [kind, token, id] = String(job.id || '').split(':');
  if (kind === 'gh' && token && id) return `https://job-boards.greenhouse.io/${encodeURIComponent(token)}/jobs/${encodeURIComponent(id)}`;
  try {
    const u = new URL(job.url);
    if (kind === 'lv' && u.protocol === 'https:' && u.hostname === 'jobs.lever.co') return `${u.origin}${u.pathname.replace(/\/(apply)?\/?$/, '')}/apply`;
    if (kind === 'ab' && u.protocol === 'https:' && u.hostname === 'jobs.ashbyhq.com') return `${u.origin}${u.pathname.replace(/\/(application)?\/?$/, '')}/application`;
  } catch { /* no usable URL */ }
  return '';
}

const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
const base64 = bytes => { let s = ''; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000)); return btoa(s); };

export async function handoff({ job, master, html, decision, pdf, answers = {}, bannedWords = '', now = Date.now() }) {
  const g = await check(decision, { job, master, html }, now);
  if (!g.valid) throw Object.assign(new Error(`Approval no longer valid: ${g.reason}`), { reason: g.reason });
  const p = decision.proposal;
  return {
    jobId: job.id, company: job.company, title: job.title, formUrl: formUrl(job), fields: fillFields(master),
    pdf: { name: `${master.name} - ${job.company}.pdf`.replace(/[^\w .()-]/g, ''), base64: base64(pdf), sha256: hex(await crypto.subtle.digest('SHA-256', pdf)) },
    resumeHash: p.resumeHash, validUntil: Math.min(decision.at, p.createdAt) + MAX_AGE_MS,
    profile: profileFields(master, answers),
    facts: { master, job: { title: job.title || '', company: job.company || '', description: job.description || '' } },
    bannedWords: String(bannedWords || ''),
  };
}
