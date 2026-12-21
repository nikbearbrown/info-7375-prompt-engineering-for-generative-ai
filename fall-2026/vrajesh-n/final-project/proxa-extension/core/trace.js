// C1 truthfulness check (docs/CONTRACT.md). Pure code, no model: every tailored bullet must trace to a master bullet,
// and no number, technical term or skill may appear that the master does not contain.
// ponytail: lexical check only. It does not bind a number to what it counts ("300 users" -> "300 customers" passes),
// and a reworded claim that changes meaning ("helped" -> "led") passes. The human gate is there for those (audit R3, R5).

const ZW = /[\u200B-\u200D\u2060\uFEFF\u00AD]/g;
// NFKC folds fullwidth digits and letters to ASCII; thousands separators go so 1,000 and 1000 compare equal.
const norm = s => String(s ?? '').normalize('NFKC').replace(ZW, '').replace(/(\d),(?=\d{3}\b)/g, '$1');
const NUM = /\d+(?:\.\d+)?/g;
const nums = s => new Set((norm(s).match(NUM) || []).map(Number));
const NUM_WORDS = /\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|dozens?|twice|double[ds]?|triple[ds]?|tenfold|half)\b/gi;
const QUALIFIER = /\b(over|more than|nearly|almost|up to|at least|around|approximately|roughly|about)\s+\d|\d\s*\+/gi;
const DASH = /[\u2010-\u2015\u2212]|--/;
const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

// Common acronyms that say nothing about a specific tool, and a short list of well-known tools that people write in
// lowercase. ponytail: fixed vocabulary; a tool missing from TECH and written in lowercase still passes.
const GENERIC = new Set(['api', 'apis', 'rest', 'ui', 'ux', 'ci', 'cd', 'http', 'json', 'sql', 'e.g', 'i.e', 'etc']);
const TECH = new Set('kubernetes k8s docker terraform kafka redis rust java kotlin scala golang django flask graphql grpc mongodb mysql postgres postgresql cassandra elasticsearch spark hadoop airflow snowflake bigquery databricks aws gcp azure react angular vue svelte nextjs next.js typescript javascript python pytorch tensorflow langchain helm jenkins ansible linux fastapi tailwind nosql dynamodb firebase supabase prisma webpack vite rabbitmq celery pandas numpy kubeflow openai llm rag'.split(' '));

const split = s => norm(s).split(/[\s,;:()\/"'!?\[\]{}&~\u2018\u2019\u201C\u201D-]+/).map(t => t.replace(/^[$#~]+/, '').replace(/[.,]+$/, '')).filter(t => /[A-Za-z0-9]/.test(t));
const isNumber = t => /^\d+(\.\d+)?%?\+?x?$/i.test(t);
const known = (t, vocab) => { const l = t.toLowerCase(); return vocab.has(l) || vocab.has(l.replace(/e?s$/, '')) || GENERIC.has(l); };

// Words that name a technology: inner capital, digit or + # or inner dot; or a capitalized word that does not start a
// sentence; or a well-known tool name in any case.
function terms(s) {
  const out = [];
  for (const sentence of norm(s).split(/(?<=[.!?])\s+/)) {
    split(sentence).forEach((t, i) => {
      if (isNumber(t)) return;
      if (/[A-Z]/.test(t.slice(1)) || /\d/.test(t) || /[+#]/.test(t) || /\w\.\w/.test(t) || (i > 0 && /^[A-Z]/.test(t)) || TECH.has(t.toLowerCase())) out.push(t);
    });
  }
  return out;
}

export function masterText(m) {
  const parts = [m.name, m.summary, m.location, m.links, ...(m.skills || [])];
  for (const e of m.experience || []) parts.push(e.company, e.title, e.dates, e.location, ...(e.bullets || []).map(b => b.text));
  for (const p of m.projects || []) parts.push(p.name, p.stack, ...(p.bullets || []).map(b => b.text));
  for (const e of m.education || []) parts.push(e.school, e.degree, e.dates);
  return parts.filter(Boolean).join('\n');
}

const vocabOf = text => new Set(split(text).map(x => x.toLowerCase()));

// Checks one piece of text against its allowed source text. Shared by the tailored-resume check and the master check.
function checkText(s, where, source, vocab, banned, add) {
  if (typeof s !== 'string') return add('malformed', where, 'text is not a string');
  const allowed = nums(source);
  const newNums = [...nums(s)].filter(n => !allowed.has(n));
  const srcWords = new Set((norm(source).match(NUM_WORDS) || []).map(w => w.toLowerCase()));
  const newWords = (norm(s).match(NUM_WORDS) || []).filter(w => !srcWords.has(w.toLowerCase()));
  const srcQual = new Set((norm(source).match(QUALIFIER) || []).map(q => q.replace(/\s*\d.*$/, '').toLowerCase() || '+'));
  const newQual = (norm(s).match(QUALIFIER) || []).map(q => q.replace(/\s*\d.*$/, '').toLowerCase() || '+').filter(q => !srcQual.has(q));
  if (newNums.length || newWords.length || newQual.length) add('new-number', where, [...newNums, ...newWords, ...newQual].join(', '));
  const newTerms = terms(s).filter(t => !known(t, vocab));
  if (newTerms.length) add('new-term', where, [...new Set(newTerms)].join(', '));
  if (DASH.test(s)) add('dash', where, '');
  const hit = banned.filter(([, re]) => re.test(norm(s)));
  if (hit.length) add('banned-word', where, hit.map(([w]) => w).join(', '));
}

// Banned words match whole words and their simple inflections: "utilized" also catches "utilize" and "utilizing".
const bannedList = words => String(words).split(',').map(w => w.trim().toLowerCase()).filter(Boolean).map(w => {
  const stem = w.length > 4 ? w.replace(/(ing|ed|es|d|s)$/, '') : w;
  return [w, new RegExp(`\\b${reEsc(stem)}(e|es|ed|d|ing|s)?\\b`, 'i')];
});

// C1.8, review R41: contact details come from the profile header, never from model-written text, even when the master
// bullet holds them. Domains are matched in lower case so terms such as Node.js or ASP.NET are not taken for addresses.
const CONTACT = /[\w.+-]+@[\w-]+\.[\w.-]+|\bhttps?:\/\/\S+|\bwww\.\S+|\b[a-z0-9-]+\.(?:com|org|net|io|dev|ai|app|me|co|edu)(?:\/\S*)?(?![\w.])/;
const contact = (text, where, add) => { const m = String(text || '').match(CONTACT); if (m) add('contact', where, m[0]); };

export function checkTailored(t, master, { bannedWords = '' } = {}) {
  const problems = [];
  const add = (rule, where, detail) => problems.push({ rule, where, detail });
  const okShape = t && typeof t === 'object' && !Array.isArray(t) && ['experience', 'projects', 'skills'].every(k => t[k] == null || Array.isArray(t[k]))
    && (t.summary == null || typeof t.summary === 'string');
  if (!okShape) return { ok: false, problems: [{ rule: 'malformed', where: 'output', detail: 'not a tailored resume object' }] };

  const all = masterText(master);
  const vocab = vocabOf(all);
  const banned = bannedList(bannedWords);

  if (t.summary) { checkText(t.summary, 'summary', all, vocab, banned, add); contact(t.summary, 'summary', add); }
  for (const [kind, list] of [['experience', master.experience || []], ['projects', master.projects || []]]) {
    for (const entry of t[kind] || []) {
      const src = list.find(e => e.id === entry?.id);
      if (!src) { add('unknown-entry', `${kind}:${entry?.id}`, ''); continue; }
      if (!Array.isArray(entry.bullets)) { add('malformed', `${kind}:${entry.id}`, 'bullets is not a list'); continue; }
      for (const b of entry.bullets) {
        const where = `${kind}:${entry.id}:${b?.src}`;
        const mb = (src.bullets || []).find(x => x.id === b?.src);
        if (!mb) { add('unknown-source', where, ''); continue; }
        checkText(b.text, where, mb.text, vocab, banned, add);
        contact(b.text, where, add);
      }
    }
  }
  const kept = new Set((t.experience || []).map(e => e?.id));
  const missing = (master.experience || []).filter(e => !kept.has(e.id)).map(e => e.id);
  if (missing.length) add('missing-entry', 'experience', missing.join(', '));
  const skills = new Set((master.skills || []).map(s => norm(s).toLowerCase()));
  const extra = (t.skills || []).filter(s => typeof s !== 'string' || !skills.has(norm(s).toLowerCase()));
  if (extra.length) add('new-skill', 'skills', extra.join(', '));
  return { ok: !problems.length, problems };
}

// C7c: an answer Claude drafted for a free-text question on an application form. It is checked against the whole master
// plus `extra` (the user's profile answers and the job's company and title), so it may name the employer it is written
// for, but no number, tool, skill or employer the master does not hold.
// C18c (review V3): `names` (the job's company and title) are removed from the text as whole phrases before the check,
// so an answer may name the job without the title's words becoming facts it may claim. `extra` adds to the source and
// is kept for the copilot's advice, which may discuss the posting.
const phraseRe = n => new RegExp(`(^|[^\\w])${String(n).trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+')}(?![\\w])`, 'gi');
export function checkAnswer(text, master, { extra = '', names = [], bannedWords = '' } = {}) {
  const problems = [];
  const add = (rule, where, detail) => problems.push({ rule, where, detail });
  const source = `${masterText(master)}\n${extra}\nI`;   // answers are first person; resume bullets never are
  let said = text;
  if (typeof said === 'string') for (const n of names.filter(x => typeof x === 'string' && x.trim()).sort((a, b) => b.length - a.length)) said = said.replace(phraseRe(n), '$1 ');
  checkText(said, 'answer', source, vocabOf(source), bannedList(bannedWords), add);
  return { ok: !problems.length, problems };
}

// C18n (review V14): which flagged terms and numbers an edited draft still holds. A flagged draft may be kept only when
// none is left, so a one-character edit does not make a model's claim the user's own.
export function flaggedLeft(problems, text) {
  const s = String(text || '');
  return [...new Set((problems || []).filter(p => ['new-term', 'new-number', 'banned-word', 'contact'].includes(p.rule) && p.detail)
    .flatMap(p => String(p.detail).split(/,\s*/)).filter(d => d && phraseRe(d).test(s)))];
}

// Review R40: the master itself comes from a model reading the upload. Every number and technical term in the master
// must appear in the uploaded text; anything else is shown to the user before they confirm the master.
export function checkMasterSource(master, rawText) {
  const problems = [];
  const add = (rule, where, detail) => problems.push({ rule, where, detail });
  const vocab = vocabOf(rawText);
  const pieces = [['summary', master.summary], ...(master.skills || []).map(s => ['skills', s])];
  for (const e of master.experience || []) pieces.push([e.id, `${e.company} ${e.title} ${e.dates}`], ...(e.bullets || []).map(b => [b.id, b.text]));
  for (const p of master.projects || []) pieces.push([p.id, `${p.name} ${p.stack}`], ...(p.bullets || []).map(b => [b.id, b.text]));
  for (const [where, s] of pieces) if (s) checkText(s, where, rawText, vocab, [], add);
  return problems.filter(p => p.rule !== 'dash');
}
