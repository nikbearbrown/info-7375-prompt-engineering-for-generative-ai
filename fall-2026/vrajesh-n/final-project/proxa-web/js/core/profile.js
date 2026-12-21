// C7a (docs/CONTRACT.md): every value autofill may use. Facts come from the master only; answers a resume cannot hold
// (work authorization, sponsorship, start date, salary, voluntary self-identification) come from the user's own Profile
// page. Nothing from the tailored resume, the job or Claude, and nothing guessed: a missing value is absent.
import { fillFields } from './handoff.js';

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
// One side of a date range: "Jan 2026", "January 2026", "03/2021", "2019". Anything else gives {}.
function side(s) {
  const t = String(s || '').trim().toLowerCase();
  let m = t.match(/^([a-z]{3})[a-z]*\.?\s+(\d{4})$/);
  if (m && MONTHS.includes(m[1])) return { month: MONTHS.indexOf(m[1]) + 1, year: Number(m[2]) };
  m = t.match(/^(\d{1,2})\s*\/\s*(\d{4})$/);
  if (m && +m[1] >= 1 && +m[1] <= 12) return { month: Number(m[1]), year: Number(m[2]) };
  m = t.match(/^(\d{4})$/);
  return m ? { year: Number(m[1]) } : {};
}
const PRESENT = /^(present|current|now|today)$/i;
export function splitDates(dates) {
  const parts = String(dates || '').split(/\s+(?:-|to|until)\s+|\s*[\u2013\u2014]\s*/i).map(x => x.trim());
  if (parts.length !== 2) return { start: {}, end: {}, current: false };
  const current = PRESENT.test(parts[1]);
  return { start: side(parts[0]), end: current ? {} : side(parts[1]), current };
}

// Profile answers the user may set, and the self-identification ones that default to declining.
export const ANSWER_KEYS = ['authorized', 'sponsorship', 'relocate', 'availableDate', 'salary', 'gender', 'race', 'hispanic', 'veteran', 'disability'];
export const SELF_ID = ['gender', 'race', 'hispanic', 'veteran', 'disability'];
export const DECLINE = 'decline';

export function profileFields(master, answers = {}) {
  const exp = (master.experience || []).map(e => ({ company: e.company || '', title: e.title || '', location: e.location || '', dates: e.dates || '', ...splitDates(e.dates) }));
  const edu = (master.education || []).map(e => ({ school: e.school || '', degree: e.degree || '', dates: e.dates || '', ...splitDates(e.dates) }));
  const out = { ...fillFields(master), experience: exp, education: edu, skills: [...(master.skills || [])] };
  if (exp[0]?.company) out.company = exp[0].company;
  if (exp[0]?.title) out.title = exp[0].title;
  if (edu[0]?.school) out.school = edu[0].school;
  if (edu[0]?.degree) out.degree = edu[0].degree;
  for (const k of SELF_ID) out[k] = DECLINE;
  for (const k of ANSWER_KEYS) {
    const v = String(answers?.[k] ?? '').trim();
    if (v) out[k] = v.slice(0, 200);
  }
  return out;
}
