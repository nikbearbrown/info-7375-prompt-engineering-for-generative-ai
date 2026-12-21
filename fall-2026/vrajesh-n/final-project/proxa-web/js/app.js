// Proxa web app (C12): Home -> Jobs (find, Create resume) -> Agent (one session per resume: every step, the decision,
// Apply with autofill, the chat) -> Tracker -> Profile (master resume, answers, models, settings).
// Every resume waits for a human decision bound to the exact HTML shown (core/gate.js); Download and autofill work only
// while that approval is valid. Proxa never submits an application.
import * as db from './db.js';
import { connection, ask } from './ai.js';
import { icon, hydrateIcons } from './icons.js';
import { symbol, lockup } from './brand.js';
import * as auth from './auth.js';
import { GOOGLE_CLIENT_ID, CONNECTOR_DOWNLOAD, EXTENSION_STORE_URL } from './config.js';
import { extractText } from './upload.js';
import { DEMO_RESUME_TEXT } from './demo.js';
import { DEFAULTS as FIND, fetchBoards, greenhouseDetail, placeLabel } from './finder.js';
import { tailorOne, parseTailored } from './core/agent.js';
import { fit } from './core/match.js';
import { FILTER_DEFAULTS, POSTED, EXPERIENCE, filterJobs, changedFilters } from './core/jobfilter.js';
import { copilotPrompt, checkReply } from './core/copilot.js';
import { newSession, addStep, addChat, withSession, latest, agentList, homeQueue, logEvents } from './core/session.js';
import { PROVIDERS, AVAILABLE, MODEL_NAMES, cleanPrefs, label } from './core/models.js';
import { STAGES, stageOf, moveTo, setNotes, board, summary, toCsv, applyMarks, localDay } from './core/tracker.js';
import { normalizeMaster, masterPrompt } from './core/master.js';
import { checkMasterSource, checkTailored } from './core/trace.js';
import { renderResume, printable } from './core/render.js';
import { makeProposal, decide, check, sha256, canonical, MAX_AGE_MS, recheckJob } from './core/gate.js';
import { resumePdf } from './core/pdf.js';
import { handoff } from './core/handoff.js';
import { profileFields, DECLINE } from './core/profile.js';
import * as bridge from './bridge.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const view = $('#view');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const logoSq = name => `<div class="logo-sq" aria-hidden="true">${esc(String(name || '?').trim().slice(0, 1).toUpperCase())}</div>`;
const ago = t => { const d = (Date.now() - t) / 1000; return d < 60 ? 'just now' : d < 3600 ? `${Math.floor(d / 60)}m ago` : d < 86400 ? `${Math.floor(d / 3600)}h ago` : d < 604800 ? `${Math.floor(d / 86400)}d ago` : new Date(t).toLocaleDateString(); };
const when = t => new Date(t).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
const first = n => String(n || '').trim().split(/\s+/)[0];
// Only http(s) links ever become an href (security review S5).
const safeUrl = u => { try { const x = new URL(u); return /^https?:$/.test(x.protocol) ? x.href : ''; } catch { return ''; } };

function toast(msg, kind = '') {
  let box = $('.toasts'); if (!box) { box = document.createElement('div'); box.className = 'toasts'; box.setAttribute('role', 'status'); document.body.append(box); }
  // The same message again (several quick saves) restarts the one on screen instead of stacking copies.
  const last = box.lastElementChild;
  if (last?.dataset.msg === `${kind}:${msg}`) { clearTimeout(last.timer); last.timer = setTimeout(() => last.remove(), 3600); return; }
  const t = document.createElement('div'); t.className = 'toast'; t.dataset.msg = `${kind}:${msg}`; t.innerHTML = `${icon(kind === 'err' ? 'alert' : 'check')}<span>${esc(msg)}</span>`; box.append(t); t.timer = setTimeout(() => t.remove(), 3600);
}
const setTheme = t => { document.documentElement.dataset.theme = t; localStorage.setItem('proxa-theme', t); };
const toggleTheme = () => setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');

/* ---------------- shared state ---------------- */
const STATUS = { ready: ['To review', 'c-ready'], 'check-failed': ['Check failed', 'c-rejected'], skipped: ['Skipped', 'c-queued'], approve: ['Approved', 'c-offer'], refuse: ['Refused', 'c-rejected'], defer: ['Deferred', 'c-approved'] };
const statusOf = j => j.decision?.decision || j.status;
const chip = j => { const [t, c] = STATUS[statusOf(j)] || [statusOf(j), '']; return `<span class="chip ${c}">${esc(t)}</span>`; };
const INVALID = { 'not-approved': 'it is not approved', expired: 'more than 24 hours passed since you approved it', 'resume-changed': 'the resume changed', 'master-changed': 'your master resume changed', 'jd-changed': 'the job posting changed', malformed: 'the approval record is damaged' };
const getMaster = async () => (await db.kvGet('master'))?.master || null;
const CRIT_KEYS = ['roles', 'exclude', 'skipCompanies', 'hours', 'maxYears', 'usOnly', 'skipDefense', 'boards'];
const getCriteria = async () => ({ ...FILTER_DEFAULTS, ...Object.fromEntries(CRIT_KEYS.map(k => [k, FIND[k]])), minSkills: 2, ...(await db.kvGet('criteria', {})) });
// C6c: a new decision on a job, or a new master, removes handoffs the extension holds. No extension, nothing to remove.
// C18g: sent even before the extension is detected, so a void never waits on detection.
const unstage = p => bridge.call('unstage', p, conn.extension ? 5000 : 1500).catch(() => {});
// C18a: after the master changes, every resume written from the old one is checked again against the new one.
async function recheckAll(m) {
  const words = (await db.getSettings()).bannedWords;
  for (const j of await db.jobsAll()) { const n = recheckJob(j, m, words); if (n !== j && (n.status !== j.status || n.problems.length !== (j.problems || []).length)) await db.jobPut(n); }
}
// C8c: the extension scores job pages against the confirmed master, so it gets a fresh copy whenever the master, the
// criteria or the banned words change, and drops it on sign out and Delete all data.
const forgetExt = () => (conn.extension ? bridge.call('forget', {}, 5000).catch(() => {}) : Promise.resolve());
async function syncExt() {
  if (!conn.extension) return;
  const m = await getMaster();
  if (!m) return forgetExt();
  const s = await db.getSettings(), u = auth.current();
  await bridge.call('sync', { master: m, criteria: await getCriteria(), bannedWords: s.bannedWords, account: { name: u?.name || '', email: u?.email || '' }, models: cleanPrefs(s.models), testMode: s.provider === 'replay' }, 5000).catch(() => {});
}
// C13d: what the user did in the side panel with a handoff (fill, draft, "I submitted it") joins that job's Agent
// session; "I submitted it" also moves an approved job to Applied (C9c).
let taking = null;   // one take at a time, so two quick triggers never log an event twice
const takeEvents = () => (taking ||= takeEventsNow().finally(() => { taking = null; }));
async function takeEventsNow() {
  if (!conn.extension) return 0;
  const events = await bridge.call('events', {}, 5000).catch(() => []);
  if (!events?.length) return 0;
  const jobs = await db.jobsAll(), logged = new Map(logEvents(jobs, events).map(j => [j.id, j]));
  const moved = applyMarks(jobs.map(j => logged.get(j.id) || j), events.filter(e => e.kind === 'applied'));
  for (const j of moved) logged.set(j.id, j);
  for (const j of logged.values()) await db.jobPut(j);
  if (moved.length) toast(`${moved.length === 1 ? `${moved[0].title} at ${moved[0].company} is` : `${moved.length} jobs are`} now Applied, from the extension`);
  return logged.size;
}
// Signing out also drops what the extension holds for this account: approved resumes, master, account and models.
const signOut = async () => { feedCache = null; await unstage({ all: true }); await forgetExt(); auth.signOut(); toast('Signed out'); showAuth(); };

let conn = { ready: false };
async function refreshConn() {
  conn = await connection();
  const { prefs } = conn, def = prefs?.default, back = prefs?.backup;
  const [dot, name, sub] = conn.replay ? ['warn', 'Replay model', 'Test mode, not a real model']
    : !conn.extension ? ['bad', 'No model connected', 'Install the extension']
    : !conn.connector ? ['bad', 'No connector', 'Install the connector']
    : !def ? ['bad', 'No model connected', 'Connect one in Profile']
    : conn.usable(def) ? ['ok', label(def), back ? `Default, backup ${label(back)}` : 'Default model']
    : back && conn.usable(back) ? ['warn', label(back), `Backup: ${label(def)} not ready`]
    : ['warn', `${label(def)} not ready`, 'Open Profile, Models'];
  $('#conn').innerHTML = `<span class="dot ${dot}"></span><div class="grow"><b>${esc(name)}</b><span>${esc(sub)}</span></div>`;
  return conn;
}
async function counts() {
  const jobs = await db.jobsAll();
  $('#cnt-ready').textContent = jobs.filter(j => statusOf(j) === 'ready').length || '';
  return jobs;
}
const empty = (ic, title, text, cta = '') => `<div class="empty"><div class="art">${icon(ic)}</div><h3>${esc(title)}</h3><p>${esc(text)}</p>${cta}</div>`;

/* ---------------- home (C12d) ---------------- */
const QUEUE = { review: ['Review the resume', 'file', 'wait'], apply: ['Apply with autofill', 'autofill', 'info'], follow: ['Follow up', 'clock', 'bad'], interview: ['Interview', 'users', 'good'] };
const sessionHref = id => `#/agent/${encodeURIComponent(id)}`;
async function home() {
  const u = auth.current(), m = await db.kvGet('master'), all = await counts(), found = await db.kvGet('feed', null);
  const matches = m?.master && found ? filterJobs(found.jobs, m.master, await getCriteria()).total : 0;
  const sum = summary(all), q = homeQueue(all);
  const setup = [
    [!!m, 'Add your master resume', 'Every resume is built only from it', '#/profile/master'],
    [!!conn.extension, 'Install the Proxa extension', 'It connects your model and fills application forms', '#/profile/models'],
    [conn.ready, 'Connect a model', 'Claude or ChatGPT on your computer, through the extension and the local connector', '#/profile/models'],
  ].filter(([ok]) => !ok);
  const tiles = [['Matches', matches, 'target', '#/jobs'], ['To review', all.filter(j => statusOf(j) === 'ready').length, 'file', '#/agent'], ['To apply', sum.approved, 'autofill', '#/tracker'],
    ['Applied', sum.applied, 'calendar', '#/tracker'], ['Interviewing', sum.interviewing, 'users', '#/tracker'], ['Offers', sum.offer, 'award', '#/tracker']];
  view.innerHTML = `<div class="fade"><div class="head"><div><h1>Hi, ${esc(first(u.name))}</h1><p class="lead">Where your applications stand. Find jobs, create a resume for the ones you want, apply with autofill, and track each one.</p></div>
    <a class="btn pri" href="#/jobs">${icon('search')}Find jobs</a></div>
  ${setup.length ? `<div class="card setup"><div class="card-h"><h3>Finish setting up</h3><span class="muted" style="font-size:12.5px">${3 - setup.length} of 3 done</span></div><div class="card-b">${setup.map(([, t, d, href]) =>
    `<a href="${href}" class="check" style="color:inherit;text-decoration:none"><span class="tick">${icon('check')}</span><div class="grow"><b>${esc(t)}</b><span>${esc(d)}</span></div>${icon('right')}</a>`).join('')}</div></div>` : ''}
  <div class="pipe">${tiles.map(([k, v, i, href]) => `<a class="card stat" href="${href}"><div class="k"><span class="ib">${icon(i)}</span>${k}</div><div class="v">${v}</div></a>`).join('')}</div>
  <div class="card"><div class="card-h"><h3>Needs you</h3></div>
    ${q.length ? `<div class="hq">${q.slice(0, 12).map(({ kind, job, at }) => { const [label, ic, tone] = QUEUE[kind]; return `<a class="hq-row" href="${sessionHref(job.id)}"><span class="ib" style="background:var(--${tone}-bg);color:var(--${tone})">${icon(ic)}</span><div class="grow"><b>${esc(label)}</b><span>${esc(job.title)} at ${esc(job.company)}</span></div><span class="s">${esc(ago(at))}</span>${icon('right')}</a>`; }).join('')}</div>`
      : empty('check', 'Nothing waiting on you', 'When a resume is ready to review, a job is ready to apply, or an application needs a follow up, it shows here.', `<a class="btn" href="#/jobs">${icon('search')}Find jobs</a>`)}</div></div>`;
}

/* ---------------- jobs (C12b, C14) ---------------- */
// Find jobs reads the boards once (every job whose title matches); the filters then act on that list at once (C14a).
// Greenhouse descriptions are read only for the jobs the filters show (C14b).
let findRun = null;   // { msg } while a search runs
let jobsTab = 'found', rolesOpen = false, shown = 50;
const live = new Set();   // job ids whose resume is being written right now
const reading = new Set();   // job ids whose description is being read
let feedCache = null;   // the saved search, kept in memory while descriptions arrive
const loadFeed = async () => (feedCache ??= await db.kvGet('feed', null));
const roleList = c => String(c.roles || '').split(',').map(x => x.trim()).filter(Boolean);
const saveCriteria = async patch => { await db.kvSet('criteria', { ...(await db.kvGet('criteria', {})), ...patch }); syncExt(); };

async function jobsPage() {
  const master = await getMaster(), criteria = await getCriteria();
  const roles = roleList(criteria), few = rolesOpen ? roles : roles.slice(0, 4);
  const sel = (id, label, opts, val) => `<label class="fsel"><select id="${id}" aria-label="${label}">${opts.map(([v, t]) => `<option value="${v}" ${String(v) === String(val) ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`;
  const tog = (key, text) => `<button type="button" class="fchip" data-tog="${key}" aria-pressed="${!!criteria[key]}">${icon('check')}${text}</button>`;
  view.innerHTML = `<div class="fade"><div class="head"><div><h1>Jobs</h1><p class="lead">Jobs from company career pages that match the titles you search, ranked by how many of the skills they name are in your master resume. Pick one and click Create resume.</p></div></div>
  ${master ? '' : `<div class="banner warn">${icon('alert')}<div class="grow">Add your master resume first. Jobs are ranked against it and every resume is built from it.</div><a class="btn sm" href="#/profile/master">Master resume</a></div>`}
  <div class="card js-search"><div class="js-bar"><div class="js-roles" id="js-roles">${icon('search')}${few.map(r => `<span class="rchip">${esc(r)}<button type="button" data-rmrole="${esc(r)}" aria-label="Remove ${esc(r)}">${icon('x')}</button></span>`).join('')}${roles.length > 4 ? `<button type="button" class="rmore" id="js-more">${rolesOpen ? 'Show less' : `+${roles.length - 4} more`}</button>` : ''}<input id="js-add" placeholder="${roles.length ? 'Add a job title' : 'Job title, for example software engineer'}" aria-label="Add a job title" autocomplete="off"></div>
    <button class="btn pri" id="fd-go" ${master && !findRun && roles.length ? '' : 'disabled'}>${findRun ? '<span class="spin"></span>Searching' : 'Find jobs'}</button></div>
    <div class="fbar" id="fbar" ${jobsTab === 'found' ? '' : 'hidden'}>${sel('f-hours', 'Date posted', POSTED, criteria.hours)}${sel('f-years', 'Experience', EXPERIENCE, criteria.maxYears)}${sel('f-place', 'Location', [['us', 'United States'], ['any', 'Anywhere']], criteria.usOnly ? 'us' : 'any')}
      ${tog('remote', 'Remote only')}${tog('hideNoSponsor', 'Hide no sponsorship')}${tog('hideAgency', 'Hide agencies')}${tog('skipDefense', 'Hide defense')}</div></div>
  <div class="toolbar"><div class="seg" role="tablist"><button data-t="found" class="${jobsTab === 'found' ? 'on' : ''}" role="tab" aria-selected="${jobsTab === 'found'}">From your search <span class="muted" id="n-found"></span></button><button data-t="mine" class="${jobsTab === 'mine' ? 'on' : ''}" role="tab" aria-selected="${jobsTab === 'mine'}">Saved <span class="muted" id="n-mine"></span></button></div>
    <span class="grow"></span><button type="button" class="linkish" id="f-reset" hidden>Reset filters</button>${jobsTab === 'found' ? `<label class="fq">${icon('search')}<input id="f-q" type="search" placeholder="Search in results" aria-label="Search in results" value="${esc(criteria.q || '')}"></label>${sel('f-sort', 'Sort', [['match', 'Best match'], ['newest', 'Newest']], criteria.sort)}` : ''}</div>
  <p class="hint js-status" id="fd-status"></p>
  <div class="card" id="fd-card"></div></div>`;

  $('#js-add').onkeydown = async e => {
    if (e.key !== 'Enter' && e.key !== ',') return;
    e.preventDefault();
    const add = e.target.value.split(',').map(x => x.trim().toLowerCase()).filter(x => x && !roles.includes(x));
    if (!add.length) return;
    await saveCriteria({ roles: [...roles, ...add].join(', ') }); await jobsPage(); $('#js-add')?.focus(); runFind();
  };
  $$('[data-rmrole]').forEach(b => b.onclick = async () => { await saveCriteria({ roles: roles.filter(r => r !== b.dataset.rmrole).join(', ') }); await jobsPage(); if (roleList(await getCriteria()).length) runFind(); });
  $('#js-more') && ($('#js-more').onclick = () => { rolesOpen = !rolesOpen; jobsPage(); });
  $('#fd-go').onclick = () => runFind();
  const onSel = (id, fn) => $(`#${id}`) && ($(`#${id}`).onchange = async e => { shown = 50; await saveCriteria(fn(e.target.value)); drawResults(); });
  onSel('f-hours', v => ({ hours: Number(v) }));
  onSel('f-years', v => ({ maxYears: Number(v) }));
  onSel('f-place', v => ({ usOnly: v === 'us' }));
  onSel('f-sort', v => ({ sort: v }));
  $$('[data-tog]').forEach(b => b.onclick = async () => { const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); shown = 50; await saveCriteria({ [b.dataset.tog]: on }); drawResults(); });
  $('#f-reset').onclick = async () => { const { sort, ...rest } = FILTER_DEFAULTS; shown = 50; await saveCriteria(rest); jobsPage(); };
  let qt; $('#f-q') && ($('#f-q').oninput = e => { clearTimeout(qt); qt = setTimeout(async () => { shown = 50; await saveCriteria({ q: e.target.value }); drawResults(); }, 150); });
  $$('.toolbar [data-t]').forEach(b => b.onclick = () => { jobsTab = b.dataset.t; shown = 50; jobsPage(); });
  await drawResults();
}

// The results, the counts, the status line and Reset filters, drawn without touching the search bar or the filters.
async function drawResults() {
  if (!$('#fd-card')) return;
  const master = await getMaster(), criteria = await getCriteria(), saved = await loadFeed(), all = await db.jobsAll();
  const byId = new Map(all.map(j => [j.id, j]));
  const res = master && saved ? filterJobs(saved.jobs, master, criteria) : { items: [], total: 0, pending: [] };
  const mine = master ? all.map(job => ({ job, fit: fit(job, master, criteria), pending: false })) : [];
  const items = jobsTab === 'found' ? res.items : mine;
  $('#n-found').textContent = master && saved ? res.total : '';
  $('#n-mine').textContent = all.length;
  const n = changedFilters(criteria);
  $('#f-reset').hidden = !n; $('#f-reset').textContent = `Reset filters (${n})`;
  const unread = res.items.filter(x => x.pending).length;
  $('#fd-status').textContent = findRun ? findRun.msg : jobsTab !== 'found' || !saved ? ''
    : `${res.total} of ${saved.jobs.length} jobs match your filters. Searched ${ago(saved.at)} across ${saved.boards} company career pages.${unread ? ` Reading ${unread} job descriptions.` : ''}`;
  const chips = (xs, cls) => xs.map(x => `<span class="chip plain ${cls}">${esc(x)}</span>`).join('');
  const action = (j, pending) => { const have = byId.get(j.id);
    if (live.has(j.id)) return `<a class="btn sm" href="${sessionHref(j.id)}"><span class="spin"></span>Creating</a>`;
    if (have && (latest(have) || have.tailored)) return `<span class="fd-act">${chip(have)}<a class="btn sm" href="${sessionHref(j.id)}">Open</a></span>`;
    return `<button class="btn sm pri" data-create="${esc(j.id)}" ${master && !pending ? '' : 'disabled'}>${icon('file')}Create resume</button>`; };
  const row = ({ job: j, fit: f, pending }) => `<article class="fd-row">
      <div class="fd-score${f.score === null ? ' none' : ''}" title="Skill overlap with your master resume">${pending ? '<span class="spin"></span><span>reading</span>' : `<b>${f.score === null ? '-' : `${f.score}%`}</b><span>overlap</span>`}</div>
      <div class="grow fd-main"><a class="fd-title" href="${esc(safeUrl(j.url))}" target="_blank" rel="noopener noreferrer">${esc(j.title)}</a>
        <span class="s">${esc(j.company)}${j.location ? ` · ${esc(placeLabel(j.location))}` : ''}${j.posted ? ` · posted ${esc(ago(j.posted))}` : ''}</span>
        <div class="fd-chips">${pending ? '<span class="fd-wait">Reading the job description for skills and requirements</span>' : `${chips(f.matched, 'c-approved')}${chips(f.missing, 'fd-gap')}${chips(f.flags, '')}`}</div></div>
      ${action(j, pending)}</article>`;
  $('#fd-card').innerHTML = items.length ? `<div class="fd-list">${items.slice(0, shown).map(row).join('')}</div>${items.length > shown ? `<div class="fd-more"><button class="btn" id="fd-more">Show ${Math.min(50, items.length - shown)} more</button></div>` : ''}<p class="hint" style="padding:0 20px 16px">Filled skills are in your master. Dashed ones the posting names and your master does not show: gaps for you to judge, never added to a resume.</p>`
    : jobsTab === 'found' ? empty('search', saved ? 'No jobs match these filters' : 'No search yet', saved ? 'Loosen a filter above, or add another job title.' : 'Add the job titles you want and click Find jobs. Proxa reads public company career pages and ranks what it finds. No model is used until you create a resume.',
      saved && n ? '<button class="btn" id="fd-loosen">Reset filters</button>' : '')
    : empty('briefcase', 'No saved jobs', 'A job is saved when you create a resume for it, or send it from the extension.');
  $('#fd-more') && ($('#fd-more').onclick = () => { shown += 50; drawResults(); });
  $('#fd-loosen') && ($('#fd-loosen').onclick = () => $('#f-reset').click());
  $$('[data-create]').forEach(b => b.onclick = async () => {
    const it = items.find(x => x.job.id === b.dataset.create); if (!it) return;
    const j = it.job;
    if (!byId.has(j.id)) await db.jobPut({ id: j.id, title: j.title, company: j.company, location: j.location || '', url: safeUrl(j.url), posted: j.posted || 0, description: j.description || '',
      source: 'search', status: 'new', reason: '', tailored: null, raw: '', problems: [], matched: it.fit.matched, repaired: null, added: Date.now() });
    createResume(j.id);
    location.hash = sessionHref(j.id);
  });
  if (jobsTab === 'found' && res.pending.length) readDescriptions(res.pending);
}

// C14b: reads the descriptions of the shown jobs that came without one, 8 at once, each once, kept with the search.
let saveT = null, drawT = null;
async function readDescriptions(jobs) {
  const todo = jobs.filter(j => !reading.has(j.id));
  if (!todo.length) return;
  todo.forEach(j => reading.add(j.id));
  let i = 0;
  await Promise.all(Array.from({ length: Math.min(8, todo.length) }, async () => {
    while (i < todo.length) {
      const j = todo[i++];
      try { j.description = String(await greenhouseDetail(j)).slice(0, 30000); } catch { j.description = ''; }
      j.read = true; reading.delete(j.id);
      clearTimeout(saveT); saveT = setTimeout(() => feedCache && db.kvSet('feed', feedCache), 800);
      if (!drawT) drawT = setTimeout(() => { drawT = null; if (/^#\/jobs/.test(location.hash)) drawResults(); }, 600);
    }
  }));
}

async function runFind() {
  if (findRun || !(await getMaster())) return;
  findRun = { msg: 'Starting' }; jobsTab = 'found'; shown = 50;
  const onJobs = () => /^#\/jobs/.test(location.hash);
  const status = msg => { findRun.msg = msg; const el = $('#fd-status'); if (el && onJobs()) el.textContent = msg; };
  if (onJobs()) jobsPage();
  try {
    const res = await fetchBoards({ ...(await getCriteria()), sources: { boards: true, simplify: false } }, status);
    feedCache = { at: Date.now(), boards: res.stats.boards, jobs: res.jobs.map(j => ({ id: j.id, title: j.title, company: j.company, location: j.location || '', url: safeUrl(j.url), posted: j.posted || 0,
      board: j.board || '', token: j.token || '', nid: j.nid || '', description: String(j.description || '').slice(0, 30000) })) };
    reading.clear();
    await db.kvSet('feed', feedCache);
  } catch (e) { toast(e.message, 'err'); }
  findRun = null;
  if (onJobs()) jobsPage(); else toast('Job search finished');
}

/* ---------------- agent sessions (C12c) ---------------- */
// Create resume: one session on the job record. Every step is appended as it happens and the open session page redraws.
const onSession = id => location.hash === sessionHref(id);
const modelName = s => (s.provider === 'replay' ? 'the Replay model' : `your default model (${label(cleanPrefs(s.models).default) || 'none'})`);
const sessionProvider = s => (s.provider === 'replay' ? 'replay' : cleanPrefs(s.models).default);
async function createResume(id) {
  if (live.has(id)) return;
  const master = await getMaster(), s = await db.getSettings();
  if (!master) { toast('Add your master resume first', 'err'); return; }
  live.add(id);
  const job = await db.jobGet(id);
  let session = newSession({ provider: sessionProvider(s) }), pending = Promise.resolve();
  // Steps land in memory at once and are written one after another, so two quick steps never overwrite each other.
  const persist = () => { pending = pending.then(async () => { const fresh = await db.jobGet(id); await db.jobPut(withSession(fresh, session)); if (onSession(id)) agentSession(id); }).catch(() => {}); return pending; };
  const step = (kind, text, data) => { session = addStep(session, kind, text, data); return persist(); };
  const f = fit(job, master, await getCriteria()), model = modelName(s);
  let answeredBy = '';
  step('job', `Started for ${job.title} at ${job.company}`);
  step('fit', f.score === null ? 'The posting names none of the listed skills.' : `Skill overlap ${f.score}%: ${f.matched.join(', ') || 'none'} in your master.${f.missing.length ? ` ${f.missing.join(', ')} not in your master, so they stay out of the resume.` : ''}`);
  let calls = 0;
  const logged = async req => {
    calls++;
    const asked = calls === 1 ? model : answeredBy === 'replay' ? 'the Replay model' : label(answeredBy) || model;
    step('ask', calls === 1 ? `Asked ${asked} to write the resume from your master resume` : `Asked ${asked} for one repair`, { system: req.system, user: req.user });
    const r = await ask(req), text = String(r.text);
    for (const e of r.errors) step('error', `${label(e.provider)} failed (${e.message.replace(/\.$/, '')}), so the same request went to your backup`);
    answeredBy ||= r.provider;
    step('reply', `${r.provider === 'replay' ? 'The Replay model' : label(r.provider)} answered (${text.length.toLocaleString()} characters)`, { text });
    return text;
  };
  let rec;
  try {
    const r = await tailorOne({ job, master, ask: logged, bannedWords: s.bannedWords,
      onRepair: problems => step('repair', `The truthfulness check found ${problems.length} problem${problems.length > 1 ? 's' : ''} (${[...new Set(problems.map(p => p.rule))].join(', ')}), so Proxa asks for one repair`, { problems }) });
    if (r.repairError) step('error', `The repair call failed (${r.repairError.message}), so the first draft is kept`);
    step('check', r.status === 'ready' ? 'Truthfulness check passed: every line traces to your master resume' : `Truthfulness check: ${r.problems.length} problem${r.problems.length > 1 ? 's' : ''} remain`, r.problems.length ? { problems: r.problems } : null);
    step(r.status, r.status === 'ready' ? 'Resume ready for your review' : 'The resume still fails the check, so it cannot be approved. Try again or refuse it.');
    rec = { status: r.status, reason: '', tailored: r.tailored, raw: r.raw, problems: r.problems, matched: f.matched, repaired: r.firstProblems, provider: answeredBy || sessionProvider(s) };
  } catch (e) {
    step('error', `Stopped: ${e.message}`);
    rec = { status: job.tailored ? job.status : 'new', reason: `not tailored: ${e.message}` };
  }
  await pending;
  live.delete(id);
  const fresh = await db.jobGet(id);
  const { decision, ...rest } = fresh;
  // A new resume needs a new decision; a failed try keeps the old resume and its decision.
  await db.jobPut(rec.tailored ? { ...withSession(rest, session), ...rec, added: Date.now() } : { ...withSession(fresh, session), reason: rec.reason });
  if (decision && rec.tailored) await unstage({ jobId: id });
  counts();
  if (onSession(id)) agentSession(id); else toast(rec.status === 'ready' ? `Resume ready: ${job.title}` : `${job.title}: ${rec.tailored ? 'still fails the check' : 'stopped'}`, rec.status === 'ready' ? '' : 'err');
}
// A user action on a job, recorded in its latest session (or a new one for a job made before sessions).
async function logAction(id, kind, text) {
  const job = await db.jobGet(id); if (!job) return;
  const s = latest(job) || addStep(newSession({ provider: job.provider || '' }), 'note', 'This job was made before sessions were recorded; only its result was kept.');
  await db.jobPut(withSession(job, addStep(s, kind, text)));
}

async function agentPage() {
  const list = agentList(await counts());
  const row = ({ job, session, at }) => `<a class="ag-row" href="${sessionHref(job.id)}">${logoSq(job.company)}<div class="grow"><b>${esc(job.title)}</b><span class="s">${esc(job.company)} · ${esc(session?.steps.at(-1)?.text || 'Made before sessions were recorded')}</span></div>
    ${live.has(job.id) ? '<span class="chip c-ready">Working</span>' : chip(job)}<span class="s ag-at">${esc(ago(at))}</span></a>`;
  view.innerHTML = `<div class="fade"><div class="head"><div><h1>Agent</h1><p class="lead">One session for each resume you create. It records every step: what Proxa sent the model, what came back, the truthfulness check, and what you did next.</p></div></div>
  <div class="card">${list.length ? `<div class="ag-list">${list.map(row).join('')}</div>` : empty('run', 'No sessions yet', 'Pick a job on Jobs and click Create resume. Its session appears here with every step.', `<a class="btn pri" href="#/jobs">${icon('briefcase')}Jobs</a>`)}</div></div>`;
}

const STATUS_NEW = { new: ['No resume yet', 'c-queued'] };
const STEP_ICON = { job: 'briefcase', fit: 'target', ask: 'message', reply: 'read', repair: 'refresh', check: 'shield', ready: 'check', 'check-failed': 'alert', error: 'alert', approve: 'check', refuse: 'x', defer: 'clock', handoff: 'autofill', fill: 'autofill', draft: 'edit', applied: 'board', stage: 'board', note: 'info', limit: 'info' };
const STEP_TONE = { ready: 'good', approve: 'good', applied: 'good', 'check-failed': 'bad', error: 'bad', refuse: 'bad', repair: 'warn' };
const stepData = d => {
  if (!d) return '';
  const parts = [];
  if (d.system) parts.push(['Instructions sent', d.system]);
  if (d.user) parts.push(['Message sent', d.user]);
  if (d.text) parts.push(['Answer received', d.text]);
  if (d.problems?.length) parts.push(['Problems found', d.problems.map(p => `${p.rule} at ${p.where}${p.detail ? `: ${p.detail}` : ''}`).join('\n')]);
  return parts.length ? `<details class="lg-d"><summary>Show what was ${d.text ? 'received' : d.problems ? 'found' : 'sent'}</summary>${parts.map(([h, t]) => `<div class="lg-h">${esc(h)}</div><pre class="lg-pre">${esc(t)}</pre>`).join('')}</details>` : '';
};
const logList = (s, working) => `<ol class="lg">${s.steps.map(st => `<li class="lg-i ${STEP_TONE[st.kind] || ''}"><span class="lg-ic">${icon(STEP_ICON[st.kind] || 'info')}</span><div class="grow"><div class="lg-t">${esc(st.text)}</div><span class="lg-at">${esc(when(st.at))}</span>${stepData(st.data)}</div></li>`).join('')}${working ? '<li class="lg-i"><span class="lg-ic"><span class="spin"></span></span><div class="grow"><div class="lg-t">Working</div></div></li>' : ''}</ol>`;

// The C11 chat, inside the session. Text is escaped; blank lines make paragraphs and "- " lines make lists.
const chatBusy = new Set();
const CHAT_ASK = ['Why is this a match?', 'What should I highlight?', 'What am I missing?', 'Draft two sentences on why I fit this role'];
const richText = t => esc(String(t).trim()).split(/\n{2,}/).map(p => {
  let out = ''; const para = [], items = [];
  const flushP = () => { if (para.length) out += `<p>${para.join('<br>')}</p>`; para.length = 0; };
  const flushL = () => { if (items.length) out += `<ul>${items.map(l => `<li>${l}</li>`).join('')}</ul>`; items.length = 0; };
  for (const l of p.split('\n')) { const m = l.match(/^\s*[-*\u2022]\s+(.*)/); if (m) { flushP(); items.push(m[1]); } else { flushL(); para.push(l); } }
  flushP(); flushL(); return out;
}).join('');
const chatNote = c => {
  if (!c || c.ok) return '';
  const terms = [...new Set(c.problems.filter(p => p.rule === 'new-number' || p.rule === 'new-term').flatMap(p => p.detail.split(', ')))];
  const bits = [];
  if (c.gaps.length) bits.push(`It names ${esc(c.gaps.join(', '))}, which your master does not show. Do not claim ${c.gaps.length > 1 ? 'them' : 'it'}.`);
  if (terms.length) bits.push(`Not in your master resume or this posting: ${esc(terms.join(', '))}.`);
  if (c.problems.some(p => p.rule === 'dash')) bits.push('It uses a dash.');
  if (c.problems.some(p => p.rule === 'banned-word')) bits.push('It uses a word you banned.');
  return `<div class="ch-note">${icon('alert')}<span>Check before you use this. ${bits.join(' ')}</span></div>`;
};
function chatHtml(id, s, ctx) {
  const thread = s?.chat || [];
  const msgs = thread.map((m, i) => m.role === 'user' ? `<div class="ch-msg me">${richText(m.text)}</div>`
    : `<div class="ch-msg">${richText(m.text)}${chatNote(checkReply(m.text, ctx.master, { job: ctx.job, fit: ctx.fit, question: thread[i - 1]?.text || '', bannedWords: ctx.bannedWords }))}${s.provider === 'replay' ? '<span class="ch-by">Replay model, a seeded stand-in, not a real model</span>' : ''}</div>`).join('');
  return `<div class="card ch"><div class="ch-log" id="ch-log" aria-live="polite">${msgs || `<div class="ch-empty"><p>Ask about this job and your resume. Answers come from your master resume and this posting, and are checked against them.</p><div class="ch-sugg">${CHAT_ASK.map(q => `<button class="chip" data-q="${esc(q)}">${esc(q)}</button>`).join('')}</div></div>`}${chatBusy.has(id) ? '<div class="ch-msg wait"><span class="spin"></span>Thinking</div>' : ''}</div>
    <form class="ch-f" id="ch-f"><textarea id="ch-q" rows="2" maxlength="2000" placeholder="Ask about this job or your resume" aria-label="Your question" ${ctx.master ? '' : 'disabled'}></textarea><button class="btn pri" id="ch-send" aria-label="Send" ${chatBusy.has(id) || !ctx.master ? 'disabled' : ''}>${icon('right')}</button></form>
    <p class="ch-foot">Advice only: it cannot approve, apply or change anything.</p></div>`;
}
async function askChat(id, question) {
  question = String(question || '').trim(); if (!question || chatBusy.has(id)) return;
  const master = await getMaster(), st = await db.getSettings(); if (!master) return;
  let job = await db.jobGet(id);
  let s = latest(job) || addStep(newSession({ provider: sessionProvider(st) }), 'note', 'Chat started on a job made before sessions were recorded.');
  const history = (s.chat || []).map(m => ({ role: m.role, text: m.text }));
  const save = async () => { job = withSession(await db.jobGet(id), s); await db.jobPut(job); };
  s = addChat(s, 'user', question); chatBusy.add(id); await save(); if (onSession(id)) agentSession(id);
  try {
    const f = fit(job, master, await getCriteria());
    const text = String((await ask(copilotPrompt({ question, history, master, job, fit: f, bannedWords: st.bannedWords }))).text || '').trim();
    s = addChat(s, 'copilot', text);
  } catch (e) { toast(e.message, 'err'); }
  chatBusy.delete(id);
  // The session may have gained steps meanwhile; keep them and add only the chat.
  const now = latest(await db.jobGet(id));
  if (now && now.id === s.id) s = { ...now, chat: s.chat };
  await save(); if (onSession(id)) agentSession(id);
}

function printHtml(html, title) {
  const f = document.createElement('iframe');
  f.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
  f.srcdoc = printable(html, title);
  f.onload = () => { const t = document.title; document.title = title; f.contentWindow.print(); document.title = t; setTimeout(() => f.remove(), 60000); };
  document.body.append(f);
}
let sessTab = { id: '', tab: '' };
async function agentSession(id) {
  const job = await db.jobGet(id); if (!job) { location.replace('#/agent'); return; }
  const master = await getMaster(), st = await db.getSettings(), working = live.has(id);
  const html = job.tailored && master ? renderResume(master, job.tailored) : '';
  const gate = job.decision ? await check(job.decision, { job, master, html }) : null;
  const title = `${master?.name || 'Resume'} - ${job.company}`, link = safeUrl(job.url);
  const problems = job.problems || [], s = latest(job), earlier = (job.sessions || []).slice(0, -1).reverse();
  const f = master ? fit(job, master, await getCriteria()) : null;
  if (sessTab.id !== id) sessTab = { id, tab: html && !working ? 'resume' : 'log' };
  if (working && sessTab.tab !== 'chat') sessTab.tab = 'log';
  if (!html && ['resume', 'src'].includes(sessTab.tab)) sessTab.tab = 'log';
  const chipNew = () => { const [t, c] = STATUS[statusOf(job)] || STATUS_NEW[job.status] || [statusOf(job), '']; return `<span class="chip ${c}">${esc(t)}</span>`; };

  const decisionCard = () => {
    if (working) return `<div class="card pad"><h3 style="font-size:14px;display:flex;align-items:center;gap:8px"><span class="spin"></span>Writing the resume</h3><p class="t2" style="margin-top:6px;font-size:13px">Follow each step in the log. Nothing is used until you approve it.</p></div>`;
    if (!html) return `<div class="card pad"><h3 style="font-size:14px">No resume yet</h3>
      <p class="t2" style="margin-top:6px;font-size:13px">${/^not tailored: /.test(job.reason || '') ? `${esc(job.reason.replace(/^not tailored: /, 'The last try stopped: '))}.` : f?.reason ? `Your search would skip it (${esc(f.reason)}), but you can still create a resume for it.` : 'Proxa writes it from your master resume, then checks every line.'}</p>
      <button class="btn pri" id="d-create" style="margin-top:14px" ${master ? '' : 'disabled'}>${icon('file')}Create resume</button></div>`;
    const d = job.decision, valid = gate?.valid;
    const state = !d ? `<p class="t2" style="font-size:13px">${job.status === 'ready' ? 'This resume passed the truthfulness check. Read it, then decide.' : 'This resume still fails the truthfulness check, so it cannot be approved. Try again, or refuse it.'}</p>`
      : d.decision === 'approve' ? (valid ? `<div class="banner info" style="margin:0">${icon('check')}<div class="grow">Approved ${esc(when(d.at))}. Valid until ${esc(when(Math.min(d.at, d.proposal.createdAt) + MAX_AGE_MS))}.</div></div>`
        : `<div class="banner bad" style="margin:0">${icon('alert')}<div class="grow">Approval no longer valid: ${esc(INVALID[gate.reason] || gate.reason)}. Review it again.</div></div>`)
      : `<p class="t2" style="font-size:13px">You ${d.decision === 'refuse' ? 'refused' : 'deferred'} this resume ${esc(when(d.at))}.</p>`;
    const canApprove = job.status === 'ready' && !(d?.decision === 'approve' && valid);
    return `<div class="card"><div class="card-h"><h3>Your decision</h3>${chipNew()}</div><div class="card-b">${state}
      <div class="flex wrapf" style="margin-top:14px">
        <button class="btn pri" id="d-approve" ${canApprove ? '' : 'disabled'}>${icon('check')}Approve</button>
        <button class="btn" id="d-refuse" ${d?.decision === 'refuse' ? 'disabled' : ''}>${icon('x')}Refuse</button>
        <button class="btn" id="d-defer" ${d?.decision === 'defer' ? 'disabled' : ''}>${icon('clock')}Defer</button>
      </div>
      ${job.status === 'check-failed' ? `<button class="btn block" id="d-create" style="margin-top:10px">${icon('refresh')}Try again</button>` : ''}
      <div class="sep" style="margin:16px 0 14px"></div>
      <button class="btn pri block" id="d-fill" ${valid && conn.extension ? '' : 'disabled'}>${icon('autofill')}Apply with autofill</button>
      <button class="btn block" id="d-pdf" style="margin-top:8px" ${valid ? '' : 'disabled'}>${icon('download')}Download PDF</button>
      <p class="hint" style="margin-top:10px">${!valid ? 'Approve the resume to apply with it.' : !conn.extension ? 'Install the Proxa extension (Profile, Models) to fill the application form with this resume.' : 'Opens the application form. In the Proxa side panel click Fill: it fills your details and attaches this resume. You check the form and press Submit yourself.'}</p>
      ${d?.proposal?.resumeHash ? `<details class="hashes"><summary>Approval record</summary><div>An approval is bound by SHA-256 to this exact resume, your master resume and this posting. A change to any of them, or 24 hours, voids it.</div><div class="muted" style="font:11px/1.6 var(--mono);margin-top:6px;word-break:break-all">resume ${esc(d.proposal.resumeHash.slice(0, 16))}<br>master ${esc(d.proposal.masterHash.slice(0, 16))}<br>job ${esc(d.proposal.jdHash.slice(0, 16))}</div></details>` : ''}
    </div></div>`;
  };
  const checkCard = () => !job.tailored ? '' : `<div class="card"><div class="card-h"><h3>Truthfulness check</h3><span class="chip ${problems.length ? 'c-rejected' : 'c-offer'}">${problems.length ? `${problems.length} problem${problems.length > 1 ? 's' : ''}` : 'Passed'}</span></div><div class="card-b">
    ${problems.length ? problems.map(p => `<div class="rule"><span class="st no">${icon('x')}</span><div class="grow"><b>${esc(p.rule)}</b> <span class="muted">${esc(p.where)}</span>${p.detail ? `<div class="t2">${esc(p.detail)}</div>` : ''}</div></div>`).join('')
      : `<div class="rule"><span class="st ok">${icon('check')}</span><div class="grow">Every line traces to a line of your master resume, with no new numbers, tools or skills, no dashes and no banned words.</div></div>`}
    <p class="hint">${job.provider === 'replay' ? 'Written by the Replay model, a seeded stand-in, not a real model.' : PROVIDERS[job.provider] ? `Written by ${esc(label(job.provider))} (${esc(PROVIDERS[job.provider].cli)}).` : ''}</p></div></div>`;
  const sources = () => {
    const rows = [];
    for (const [kind, list] of [['experience', master.experience], ['projects', master.projects]]) for (const e of job.tailored[kind] || []) {
      const me = list.find(x => x.id === e.id);
      rows.push(`<h4 style="margin:14px 0 6px;font-size:13px">${esc(me ? (me.title ? `${me.title}, ${me.company}` : me.name) : e.id)}</h4>`);
      for (const b of e.bullets || []) {
        const src = me?.bullets.find(x => x.id === b.src), bad = problems.filter(p => p.where === `${kind}:${e.id}:${b.src}`);
        rows.push(`<div class="rule"><span class="st ${bad.length || !src ? 'no' : 'ok'}">${icon(bad.length || !src ? 'x' : 'check')}</span><div class="grow"><div>${esc(b.text)}</div><div class="muted" style="font-size:12px;margin-top:3px">${src ? `From your master: ${esc(src.text)}` : `No master line ${esc(b.src)}`}</div>${bad.map(p => `<div style="color:var(--bad);font-size:12px">${esc(p.rule)}${p.detail ? ': ' + esc(p.detail) : ''}</div>`).join('')}</div></div>`);
      }
    }
    return `<div class="card pad">${rows.join('')}</div>`;
  };
  const logTab = () => `<div class="card pad">${s ? logList(s, working) : '<p class="t2" style="font-size:13px">This resume was made before sessions were recorded, so only its result was kept.</p>'}
    ${earlier.length ? `<details class="lg-earlier"><summary>Earlier sessions (${earlier.length})</summary>${earlier.map(x => `<div class="lg-h">Started ${esc(when(x.at))}</div>${logList(x, false)}`).join('')}</details>` : ''}</div>`;
  const TABS = [['log', 'Log'], ...(html ? [['resume', 'Resume'], ['src', 'Where each line came from']] : []), ['jd', 'Job posting'], ['chat', 'Chat']];
  view.innerHTML = `<div class="fade">
  <a class="crumb" href="#/agent">${icon('left')}Agent</a>
  <div class="head"><div class="flex" style="gap:14px">${logoSq(job.company)}<div><h1>${esc(job.title)}</h1><p class="lead">${esc(job.company)}${job.location ? ' · ' + esc(placeLabel(job.location)) : ''}${f && f.score !== null ? ` · ${f.score}% skill overlap` : ''}${link ? ` · <a href="${esc(link)}" target="_blank" rel="noopener noreferrer">View posting ${icon('external')}</a>` : ''}</p></div></div></div>
  ${!master ? `<div class="banner warn">${icon('alert')}<div class="grow">You have no master resume, so this resume cannot be shown or approved.</div><a class="btn sm" href="#/profile/master">Master resume</a></div>` : ''}
  <div class="detail"><div style="display:flex;flex-direction:column;gap:16px">${decisionCard()}${trackCard(job)}${checkCard()}</div>
  <div><div class="tabs" role="tablist">${TABS.map(([k, t]) => `<button data-t="${k}" role="tab">${t}</button>`).join('')}</div><div id="tabbody"></div></div></div></div>`;
  const renderTab = () => {
    $$('.tabs button').forEach(b => { b.classList.toggle('on', b.dataset.t === sessTab.tab); b.setAttribute('aria-selected', String(b.dataset.t === sessTab.tab)); });
    const tb = $('#tabbody'), tab = sessTab.tab;
    // No allow-scripts: nothing in the preview can run. allow-same-origin keeps the frame in-process so it lays out at
    // the page's scale (an opaque-origin frame was laid out 1.25x too wide under Windows display scaling in testing).
    if (tab === 'resume') { tb.innerHTML = `<div class="paper-wrap"><iframe class="paper" sandbox="allow-same-origin" title="Resume preview"></iframe></div>`; $('.paper').srcdoc = printable(html, title); }
    if (tab === 'src') tb.innerHTML = sources();
    if (tab === 'log') tb.innerHTML = logTab();
    if (tab === 'jd') tb.innerHTML = `<div class="card pad"><div class="jd">${esc(job.description || 'No description.')}</div></div>`;
    if (tab === 'chat') {
      tb.innerHTML = chatHtml(id, s, { master, job, fit: f, bannedWords: st.bannedWords });
      const lg = $('#ch-log'); lg.scrollTop = lg.scrollHeight;
      const send = () => askChat(id, $('#ch-q').value);
      $('#ch-f').onsubmit = e => { e.preventDefault(); send(); };
      $('#ch-q').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } };
      $$('#ch-log [data-q]').forEach(b => b.onclick = () => askChat(id, b.dataset.q));
    }
  };
  $$('.tabs button').forEach(b => b.onclick = () => { sessTab.tab = b.dataset.t; renderTab(); });
  renderTab();
  const decideAs = async kind => {
    try {
      const fresh = await db.jobGet(id), m = await getMaster();
      if (kind === 'approve' && (fresh.tailored && m ? renderResume(m, fresh.tailored) : '') !== html) { toast('The resume changed while you were reading. Review it again.', 'err'); return agentSession(id); }
      // C18a: the truthfulness check runs again at the click, against the master as it is now.
      if (kind === 'approve' && !checkTailored(fresh.tailored, m, { bannedWords: (await db.getSettings()).bannedWords }).ok) {
        await db.jobPut(recheckJob(fresh, m, (await db.getSettings()).bannedWords)); counts();
        toast('This resume no longer passes the truthfulness check against your master resume. Create it again.', 'err'); return agentSession(id);
      }
      // The proposal hashes the HTML this page showed, so the approval is of exactly what was seen.
      let p;
      try { p = await makeProposal({ job: fresh, master: m, html }); }
      catch (e) { if (kind === 'approve') throw e; p = { jobId: id, resumeHash: '', masterHash: '', jdHash: '', createdAt: Date.now() }; }
      fresh.decision = decide(p, kind);
      await db.jobPut(fresh);
      await logAction(id, kind, { approve: 'You approved the resume', refuse: 'You refused the resume', defer: 'You deferred the resume' }[kind]);
      counts();
      await unstage({ jobId: id });   // any new decision voids a handoff made from the old one
      toast({ approve: 'Approved. You can apply with autofill now.', refuse: 'Refused', defer: 'Deferred' }[kind]);
      agentSession(id);
    } catch (e) { toast(e.message, 'err'); }
  };
  bindTrack(job, () => agentSession(id));
  $('#d-create') && ($('#d-create').onclick = () => { createResume(id); });
  $('#d-approve') && ($('#d-approve').onclick = () => decideAs('approve'));
  $('#d-refuse') && ($('#d-refuse').onclick = () => decideAs('refuse'));
  $('#d-defer') && ($('#d-defer').onclick = () => decideAs('defer'));
  // Both buttons check the approval again at the moment of use, against the job, master and resume as they are now.
  const current = async () => { const fresh = await db.jobGet(id), m = await getMaster(); return { job: fresh, master: m, html: fresh.tailored && m ? renderResume(m, fresh.tailored) : '' }; };
  const invalid = reason => { toast(`Approval no longer valid: ${INVALID[reason] || reason}`, 'err'); agentSession(id); };
  $('#d-pdf') && ($('#d-pdf').onclick = async () => {
    const c = await current(), g = await check(c.job.decision, c);
    if (!g.valid) return invalid(g.reason);
    let bytes;
    try { bytes = resumePdf(c.master, c.job.tailored); } catch { return printHtml(c.html, title); }   // a character the PDF font lacks: print instead
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
    a.download = `${title.replace(/[^\w .()-]/g, '')}.pdf`;
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  });
  $('#d-fill') && ($('#d-fill').onclick = async () => {
    const c = await current();
    try {
      const rec = await handoff({ ...c, decision: c.job.decision, pdf: resumePdf(c.master, c.job.tailored), answers: await db.kvGet('answers', {}), bannedWords: (await db.getSettings()).bannedWords });
      await bridge.call('handoff', { ...rec, sessionId: latest(c.job)?.id || '' }, 10000);
      const target = rec.formUrl || safeUrl(c.job.url);
      if (target) window.open(target, '_blank', 'noopener');
      await logAction(id, 'handoff', `Sent this resume to the extension${target ? ' and opened the application page' : ''}. Click Fill in the side panel, then press Submit yourself.`);
      toast('Sent to the Proxa extension. On the form, open the side panel and click Fill.');
      agentSession(id);
    } catch (e) { e.reason ? invalid(e.reason) : toast(e.message, 'err'); }
  });
}

/* ---------------- application tracker (C9) ---------------- */
// Where each approved job stands. The user moves a job when something happens; Proxa never applies or contacts anyone.
const STAGE_LABEL = { approved: 'Approved', applied: 'Applied', interviewing: 'Interviewing', offer: 'Offer', rejected: 'Rejected', withdrawn: 'Withdrawn' };
const STAGE_CHIP = { approved: 'c-queued', applied: 'c-approved', interviewing: 'c-ready', offer: 'c-offer', rejected: 'c-rejected', withdrawn: 'c-queued' };
const daysAgo = d => (d === 0 ? 'today' : d === 1 ? 'yesterday' : `${d} days ago`);
const stageSelect = (job, id) => `<select class="tk-move" id="${id}" data-job="${esc(job.id)}" aria-label="Stage of ${esc(job.title)} at ${esc(job.company)}">${STAGES.map(s => `<option value="${s}" ${stageOf(job) === s ? 'selected' : ''}>${STAGE_LABEL[s]}</option>`).join('')}</select>`;
async function moveJob(id, stage) {
  const job = await db.jobGet(id);
  const track = moveTo(job, stage);
  if (track === job.track) return false;
  await db.jobPut({ ...job, track });
  await logAction(id, 'stage', `You moved it to ${STAGE_LABEL[stage]}`);
  toast(`${job.title} at ${job.company}: ${STAGE_LABEL[stage]}`);
  return true;
}
function trackCard(job) {
  const stage = stageOf(job);
  if (!stage) return '';
  const hist = job.track?.history || [];
  return `<div class="card"><div class="card-h"><h3>Tracker</h3><span class="chip ${STAGE_CHIP[stage]}">${STAGE_LABEL[stage]}</span></div><div class="card-b">
    <label class="f" for="tk-stage">Where it stands</label>${stageSelect(job, 'tk-stage')}
    ${hist.length ? `<ol class="tk-hist">${[...hist].reverse().map(h => `<li><b>${esc(STAGE_LABEL[h.stage] || h.stage)}</b><span>${esc(when(h.at))}</span></li>`).join('')}</ol>` : '<p class="hint">Not applied yet. After you submit the form yourself, set it to Applied here, or click "I submitted it" in the Proxa side panel.</p>'}
    <label class="f" for="tk-notes">Notes</label><textarea id="tk-notes" rows="3" maxlength="2000" placeholder="Recruiter, interview dates, what to follow up">${esc(job.track?.notes || '')}</textarea>
    <div class="hint">Saved in this browser only. Proxa never contacts the company.</div></div></div>`;
}
function bindTrack(job, redraw) {
  const sel = $('#tk-stage'), notes = $('#tk-notes');
  if (sel) sel.onchange = async () => { try { if (await moveJob(job.id, sel.value)) redraw(); } catch (e) { toast(e.message, 'err'); } };
  if (notes) notes.onchange = async () => { const fresh = await db.jobGet(job.id); await db.jobPut({ ...fresh, track: setNotes(fresh, notes.value) }); toast('Notes saved'); };
}
async function tracker() {
  const all = await db.jobsAll(), cols = board(all), sum = summary(all), follow = cols.flatMap(c => c.cards).filter(c => c.followUp).length;
  const tracked = cols.reduce((n, c) => n + c.cards.length, 0);
  const card = c => `<article class="tk-card${c.followUp ? ' due' : ''}">
      <a class="tk-title" href="${sessionHref(c.job.id)}">${esc(c.job.title)}</a>
      <span class="tk-co">${esc(c.job.company)}${c.job.location ? ` · ${esc(placeLabel(c.job.location))}` : ''}</span>
      <a class="tk-res" href="${sessionHref(c.job.id)}">${icon('file')}View resume</a>
      <span class="tk-when">${esc(STAGE_LABEL[c.stage])} ${esc(daysAgo(c.days))}${c.followUp ? ' <span class="chip c-ready">Follow up</span>' : ''}</span>
      ${c.job.track?.notes ? `<p class="tk-note">${esc(c.job.track.notes)}</p>` : ''}
      ${stageSelect(c.job, `mv-${encodeURIComponent(c.job.id)}`)}</article>`;
  view.innerHTML = `<div class="fade"><div class="head"><div><h1>Tracker</h1><p class="lead">Every job whose resume you approved, where it stands, and the resume you applied with. Proxa never applies: move a job when something happens.</p></div>
    <button class="btn" id="tk-csv" ${tracked ? '' : 'disabled'}>${icon('download')}Download CSV</button></div>
  <div class="stats">${[['Applied this week', sum.appliedThisWeek, 'calendar', 'info'], ['Interviewing', sum.interviewing, 'users', 'wait'], ['Offers', sum.offer, 'award', 'good'], ['To follow up', follow, 'clock', 'bad']]
    .map(([k, v, i, c]) => `<div class="card stat"><div class="k"><span class="ib" style="background:var(--${c}-bg);color:var(--${c})">${icon(i)}</span>${k}</div><div class="v">${v}</div></div>`).join('')}</div>
  ${tracked ? `<div class="tk-board">${cols.map(c => `<section class="tk-col" aria-labelledby="col-${c.key}"><h2 id="col-${c.key}">${esc(c.title)}<span>${c.cards.length}</span></h2>${c.cards.map(card).join('') || '<p class="tk-empty">None</p>'}</section>`).join('')}</div>`
    : `<div class="card">${empty('board', 'Nothing to track yet', 'Approve a resume in its Agent session. It appears here, ready for you to apply.', `<a class="btn pri" href="#/jobs">${icon('briefcase')}Jobs</a>`)}</div>`}
  <p class="hint" style="margin-top:14px">An applied job with no news for 14 days is marked Follow up. That is a note for you; Proxa sends nothing.</p></div>`;
  $$('.tk-board .tk-move').forEach(sel => sel.onchange = async () => { try { if (await moveJob(sel.dataset.job, sel.value)) tracker(); } catch (e) { toast(e.message, 'err'); } });
  $('#tk-csv').onclick = () => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([toCsv(all)], { type: 'text/csv' }));
    a.download = `proxa-applications-${localDay(Date.now())}.csv`;
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  };
}

/* ---------------- a job sent from the extension (C8d) ---------------- */
// The side panel keeps one pending job; this page takes it, saves it as a job (the same address is the same job) and
// creates its resume in an Agent session. A job the search would skip is saved, and its session page offers Create resume.
const pageJobId = async url => `pg:${(await sha256(url)).slice(0, 24)}`;
async function inbox() {
  const box = (h, body) => { view.innerHTML = `<div class="fade"><div class="head"><div><h1>${esc(h)}</h1></div></div><div class="card pad inbox">${body}</div></div>`; };
  const master = await getMaster();
  if (!master) return box('Job from the extension', `<p class="t2">Add your master resume first. Every resume is built only from it. The job stays in the extension for an hour.</p><a class="btn pri" href="#/profile/master" style="margin-top:14px">${icon('file')}Master resume</a>`);
  box('Job from the extension', '<p class="flex t2"><span class="spin"></span>Taking the job from the Proxa extension</p>');
  let j = null;
  try { await bridge.call('here', {}, 1500); j = await bridge.call('inbox', {}, 5000); } catch { j = null; }
  if (!j || !safeUrl(j.url)) {
    return box('Nothing waiting', `<p class="t2">No job is waiting from the extension. Open a job posting, then in the Proxa side panel click <b>Read this job</b> and <b>Tailor in Proxa</b>. A job sent there waits for one hour.</p><a class="btn" href="#/jobs" style="margin-top:14px">${icon('briefcase')}Jobs</a>`);
  }
  const id = await pageJobId(j.url), old = await db.jobGet(id);
  const open = () => location.replace(sessionHref(id));
  if (old && old.description === j.description && old.tailored) { toast('You already have this job. Here is its session.'); return open(); }
  const f = fit(j, master, await getCriteria());
  if (old?.decision) await unstage({ jobId: id });   // C18g: a new posting or resume voids the old approval
  await db.jobPut({ ...(old || {}), decision: null, id, company: j.company, title: j.title, location: j.location || '', url: safeUrl(j.url), description: j.description, posted: j.posted || 0,
    source: 'page', from: j.from, status: 'new', reason: f.reason || '', tailored: null, raw: '', problems: [], matched: f.matched, repaired: null, added: Date.now() });
  counts();
  if (f.reason) { toast(`Saved. Your search would skip it: ${f.reason}`); return open(); }
  createResume(id);
  open();
}

/* ---------------- master resume ---------------- */
const pbody = () => $('#pbody') || view;
let ed = null;   // the master being edited: plain strings, bullets one per line
const toEditable = m => ({ ...m, skills: m.skills.join(', '), experience: m.experience.map(e => ({ ...e, bullets: e.bullets.map(b => b.text).join('\n') })),
  projects: m.projects.map(p => ({ ...p, bullets: p.bullets.map(b => b.text).join('\n') })), education: m.education.map(e => ({ ...e })) });
const fromEditable = e => normalizeMaster({ ...e, experience: e.experience.map(x => ({ ...x, bullets: x.bullets.split('\n') })), projects: e.projects.map(x => ({ ...x, bullets: x.bullets.split('\n') })) });
const place = w => String(w).replace(/^e(\d+)(?:b(\d+))?$/, (_, e, b) => `Role ${e}${b ? `, bullet ${b}` : ''}`).replace(/^p(\d+)(?:b(\d+))?$/, (_, p, b) => `Project ${p}${b ? `, bullet ${b}` : ''}`).replace(/^\w/, c => c.toUpperCase());
const setPath = (o, path, v) => { const ks = path.split('.'); let x = o; for (const k of ks.slice(0, -1)) x = x[k]; x[ks.at(-1)] = v; };

async function master() {
  const saved = await db.kvGet('master'), draft = await db.kvGet('draft');
  if (draft) return masterEditor(draft);
  pbody().innerHTML = `<div class="fade"><div class="head sub"><div><h2>Master resume</h2><p class="lead">The only source of facts. Every tailored resume is built from it, and the truthfulness check compares every line against it.</p></div>
    ${saved ? `<div class="flex"><button class="btn" id="m-edit">${icon('edit')}Edit</button><button class="btn pri" id="m-new">${icon('upload')}Upload a new resume</button></div>` : ''}</div>
  ${saved ? masterView(saved) : ''}
  <div class="card" id="uploader" ${saved ? 'hidden' : ''} style="${saved ? 'margin-top:16px' : ''}"><div class="card-h"><h3>Upload your resume</h3></div><div class="card-b">
    <p class="t2" style="font-size:13px;margin-bottom:12px">PDF, DOCX or TXT. The file is read in this browser and not stored; Proxa keeps only its text. Your model copies the facts into a structured master, then you check it.</p>
    <input type="file" id="m-file" accept=".pdf,.docx,.txt,.md,application/pdf,text/plain" aria-label="Resume file">
    <label class="f" for="m-text">Or paste the text</label><textarea id="m-text" rows="8" placeholder="Paste your resume here"></textarea>
    <div class="flex wrapf" style="margin-top:14px"><button class="btn pri" id="m-read">${icon('read')}Read my resume</button><button class="btn ghost" id="m-sample">Paste the sample resume</button><a class="btn ghost" href="../sample/alex-rivera-resume.pdf" download>${icon('download')}Sample PDF</a><span id="m-status" class="muted" style="font-size:12.5px"></span></div>
  </div></div></div>`;
  $('#m-new') && ($('#m-new').onclick = () => { $('#uploader').hidden = false; $('#uploader').scrollIntoView({ behavior: 'smooth' }); });
  $('#m-edit') && ($('#m-edit').onclick = async () => { await db.kvSet('draft', { master: saved.master, text: saved.text, fileName: saved.fileName, at: Date.now(), edit: true }); master(); });
  $('#m-sample').onclick = () => { $('#m-text').value = DEMO_RESUME_TEXT; $('#m-file').value = ''; };
  $('#m-read').onclick = async () => {
    const btn = $('#m-read'), status = $('#m-status'), file = $('#m-file').files[0];
    btn.disabled = true; btn.innerHTML = '<span class="spin"></span>Reading';
    try {
      status.textContent = file ? `Reading ${file.name}` : '';
      const text = file ? await extractText(file) : $('#m-text').value.trim();
      if (text.length < 80) throw new Error('That is too little text for a resume. Upload the file or paste the full text.');
      status.textContent = 'Asking your model to copy the facts into your master resume';
      const r = await ask(masterPrompt(text)), parsed = parseTailored(r.text);
      if (!parsed) throw new Error(`${r.provider === 'replay' ? 'The Replay model' : label(r.provider)} did not return a resume. Try again.`);
      await db.kvSet('draft', { master: normalizeMaster(parsed), text, fileName: file?.name || '', at: Date.now() });
      master();
    } catch (e) { toast(e.message, 'err'); status.textContent = ''; btn.disabled = false; btn.innerHTML = `${icon('read')}Read my resume`; }
  };
}
function masterView(saved) {
  const m = saved.master;
  return `<div class="card"><div class="card-h"><h3>${esc(m.name)}</h3><span class="chip c-offer">Confirmed ${esc(ago(saved.confirmedAt))}</span></div><div class="card-b">
    <p class="t2" style="font-size:13px">${esc([m.email, m.phone, m.location, m.links].filter(Boolean).join(' | '))}</p>
    ${m.summary ? `<p style="margin-top:10px;font-size:13.5px">${esc(m.summary)}</p>` : ''}
    ${m.experience.map(e => `<h4 style="margin:16px 0 4px;font-size:13.5px">${esc(e.title)}, ${esc(e.company)} <span class="muted" style="font-weight:400">${esc(e.dates)}</span></h4><ul style="margin:0;padding-left:18px;font-size:13px">${e.bullets.map(b => `<li>${esc(b.text)}</li>`).join('')}</ul>`).join('')}
    ${m.projects.map(p => `<h4 style="margin:16px 0 4px;font-size:13.5px">${esc(p.name)} <span class="muted" style="font-weight:400">${esc(p.stack)}</span></h4><ul style="margin:0;padding-left:18px;font-size:13px">${p.bullets.map(b => `<li>${esc(b.text)}</li>`).join('')}</ul>`).join('')}
    <h4 style="margin:16px 0 6px;font-size:13.5px">Skills</h4><div class="flex wrapf" style="gap:6px">${m.skills.map(s => `<span class="chip plain">${esc(s)}</span>`).join('')}</div>
    ${m.education.length ? `<h4 style="margin:16px 0 4px;font-size:13.5px">Education</h4>${m.education.map(e => `<div style="font-size:13px">${esc(e.degree)}, ${esc(e.school)} <span class="muted">${esc(e.dates)}</span></div>`).join('')}` : ''}
    <div class="muted" style="font:11px var(--mono);margin-top:16px;word-break:break-all">master sha256 ${esc(saved.hash)}</div>
  </div></div>`;
}
function masterEditor(draft) {
  ed = toEditable(draft.master);
  // The source-check banner is redrawn on its own, so editing a field never replaces the button being clicked.
  const drawProbs = () => {
    let probs = [];
    try { probs = draft.text ? checkMasterSource(fromEditable(ed), draft.text) : []; } catch { /* an invalid master is reported on confirm */ }
    $('#mprobs').innerHTML = probs.length ? `<div class="banner warn" style="align-items:flex-start">${icon('alert')}<div class="grow"><b>${probs.length} item${probs.length > 1 ? 's are' : ' is'} not in your uploaded text.</b> The model may have added ${probs.length > 1 ? 'them' : 'it'}. Remove ${probs.length > 1 ? 'them' : 'it'} unless true.<ul style="margin:6px 0 0;padding-left:18px">${probs.slice(0, 12).map(p => `<li>${esc(place(p.where))}: ${esc(p.rule)}${p.detail ? ' (' + esc(p.detail) + ')' : ''}</li>`).join('')}</ul></div></div>`
      : draft.text ? `<div class="banner info">${icon('check')}<div class="grow">Every number and tool here appears in your uploaded text.</div></div>` : '';
  };
  const draw = () => {
    const inp = (path, label, val, wide) => `<div ${wide ? 'style="grid-column:1/-1"' : ''}><label class="f">${label}<input data-k="${path}" value="${esc(val)}" style="margin-top:6px;font-weight:400"></label></div>`;
    const entry = (kind, e, i) => `<div class="card pad" style="margin-top:12px;box-shadow:none"><div class="flex"><b class="grow" style="font-size:13px">${kind === 'experience' ? 'Role' : 'Project'} ${i + 1}</b><button class="btn sm ghost" data-del="${kind}.${i}">${icon('trash')}Remove</button></div>
      <div class="row2">${kind === 'experience' ? inp(`experience.${i}.title`, 'Title', e.title) + inp(`experience.${i}.company`, 'Company', e.company) + inp(`experience.${i}.dates`, 'Dates', e.dates) + inp(`experience.${i}.location`, 'Location', e.location)
        : inp(`projects.${i}.name`, 'Name', e.name) + inp(`projects.${i}.stack`, 'Stack', e.stack)}</div>
      <label class="f">Bullets, one per line<textarea data-k="${kind}.${i}.bullets" rows="${Math.max(3, e.bullets.split('\n').length + 1)}" style="margin-top:6px;font-weight:400">${esc(e.bullets)}</textarea></label></div>`;
    pbody().innerHTML = `<div class="fade"><div class="head sub"><div><h2>Check your master resume</h2><p class="lead">${draft.edit ? 'Edit your confirmed master.' : `This is what your model read${draft.fileName ? ' from ' + esc(draft.fileName) : ''}.`} Fix anything wrong, then confirm. Proxa will only ever use these facts.</p></div>
      <div class="flex"><button class="btn ghost" id="e-cancel">Cancel</button><button class="btn pri" id="e-ok">${icon('check')}Confirm master</button></div></div>
    <div id="mprobs"></div>
    <div class="card"><div class="card-h"><h3>Contact and summary</h3></div><div class="card-b" style="padding-top:0"><div class="row2">${inp('name', 'Name', ed.name)}${inp('email', 'Email', ed.email)}${inp('phone', 'Phone', ed.phone)}${inp('location', 'Location', ed.location)}${inp('links', 'Links', ed.links, true)}</div>
      <label class="f">Summary<textarea data-k="summary" rows="2" style="margin-top:6px;font-weight:400">${esc(ed.summary)}</textarea></label>
      <label class="f">Skills, comma separated<textarea data-k="skills" rows="2" style="margin-top:6px;font-weight:400">${esc(ed.skills)}</textarea></label></div></div>
    <div class="card" style="margin-top:16px"><div class="card-h"><h3>Experience</h3><button class="btn sm" data-add="experience">${icon('plus')}Add role</button></div><div class="card-b" style="padding-top:0">${ed.experience.map((e, i) => entry('experience', e, i)).join('')}</div></div>
    <div class="card" style="margin-top:16px"><div class="card-h"><h3>Projects</h3><button class="btn sm" data-add="projects">${icon('plus')}Add project</button></div><div class="card-b" style="padding-top:0">${ed.projects.map((e, i) => entry('projects', e, i)).join('') || '<p class="muted" style="font-size:13px;margin-top:8px">None.</p>'}</div></div>
    <div class="card" style="margin-top:16px"><div class="card-h"><h3>Education</h3><button class="btn sm" data-add="education">${icon('plus')}Add</button></div><div class="card-b" style="padding-top:0">${ed.education.map((e, i) => `<div class="row2" style="grid-template-columns:1fr 1fr 160px auto;align-items:end">${inp(`education.${i}.degree`, 'Degree', e.degree)}${inp(`education.${i}.school`, 'School', e.school)}${inp(`education.${i}.dates`, 'Dates', e.dates)}<button class="btn ghost icon" data-del="education.${i}" aria-label="Remove">${icon('trash')}</button></div>`).join('') || '<p class="muted" style="font-size:13px;margin-top:8px">None.</p>'}</div></div>
    </div>`;
    const redraw = () => { const y = scrollY; draw(); scrollTo(0, y); };
    $$('[data-k]').forEach(el => { el.oninput = () => setPath(ed, el.dataset.k, el.value); el.onchange = drawProbs; });
    $$('[data-add]').forEach(b => b.onclick = () => { const k = b.dataset.add; ed[k].push(k === 'experience' ? { company: '', title: '', dates: '', location: '', bullets: '' } : k === 'projects' ? { name: '', stack: '', bullets: '' } : { school: '', degree: '', dates: '' }); redraw(); });
    $$('[data-del]').forEach(b => b.onclick = () => { const [k, i] = b.dataset.del.split('.'); ed[k].splice(Number(i), 1); redraw(); });
    drawProbs();
    $('#e-cancel').onclick = async () => { await db.kvSet('draft', null); master(); };
    $('#e-ok').onclick = async () => {
      try {
        const m = fromEditable(ed), old = await db.kvGet('master'), hash = await sha256(canonical(m));
        await db.kvSet('master', { master: m, text: draft.text, fileName: draft.fileName, confirmedAt: Date.now(), hash });
        await db.kvSet('draft', null);
        if (old?.hash !== hash) { await unstage({ all: true }); await recheckAll(m); }
        syncExt();
        toast(old && old.hash !== hash ? 'Master confirmed. Approvals made with the old master no longer count.' : 'Master confirmed');
        master();
      } catch (e) { toast(e.message, 'err'); }
    };
  };
  draw();
}

/* ---------------- application profile (C7a) ---------------- */
// Answers an application asks that a resume cannot hold. Stored in this browser only; sent to the extension with each
// Autofill handoff. Self-identification defaults to declining; nothing here is ever guessed.
const YN = [['', 'Not set'], ['yes', 'Yes'], ['no', 'No']];
const SELF = [['decline', 'Decline to answer'], ['yes', 'Yes'], ['no', 'No']];
const PROFILE_QS = [
  ['Work eligibility', 'Asked on most US applications.', [
    ['authorized', 'Are you legally authorized to work in the country of the job?', YN],
    ['sponsorship', 'Will you now or in the future need visa sponsorship?', YN],
    ['relocate', 'Are you willing to relocate?', YN]]],
  ['Availability and pay', 'Typed into the form as you write them here.', [
    ['availableDate', 'Earliest start date', 'e.g. January 2027'],
    ['salary', 'Salary expectation', 'e.g. $120,000']]],
  ['Voluntary self-identification', 'Each one stays "Decline to answer" until you change it.', [
    ['gender', 'Gender', [['decline', 'Decline to answer'], ['Female', 'Female'], ['Male', 'Male'], ['Non-binary', 'Non-binary']]],
    ['race', 'Race or ethnicity', [['decline', 'Decline to answer'], ...['American Indian or Alaska Native', 'Asian', 'Black or African American', 'Native Hawaiian or Other Pacific Islander', 'White', 'Two or More Races'].map(x => [x, x])]],
    ['hispanic', 'Hispanic or Latino', SELF],
    ['veteran', 'Protected veteran', SELF],
    ['disability', 'Disability', SELF]]],
];
const monthYear = s => s?.year ? (s.month ? `${String(s.month).padStart(2, '0')}/${s.year}` : String(s.year)) : '';
async function answers() {
  const answers = await db.kvGet('answers', {}), m = await getMaster();
  const field = ([k, label, how]) => Array.isArray(how)
    ? `<label class="f" for="p-${k}">${esc(label)}</label><select id="p-${k}" data-pk="${k}">${how.map(([v, t]) => `<option value="${esc(v)}" ${(answers[k] ?? (how === YN ? '' : DECLINE)) === v ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select>`
    : `<label class="f" for="p-${k}">${esc(label)}</label><input id="p-${k}" data-pk="${k}" value="${esc(answers[k] || '')}" placeholder="${esc(how)}" maxlength="200" autocomplete="off">`;
  const p = m ? profileFields(m, answers) : null;
  const dates = e => e.start.year ? `${monthYear(e.start)} to ${e.current ? 'present' : monthYear(e.end) || '?'}` : `<span class="pf-warn">"${esc(e.dates || 'no dates')}" is kept as written; date fields are left for you</span>`;
  pbody().innerHTML = `<div class="fade"><div class="head sub"><div><h2>Application answers</h2><p class="lead">The questions an application asks that a resume cannot answer. Autofill uses them only when you click Fill in the extension, and you still press Submit.</p></div></div>
  <div class="grid-2"><div style="display:flex;flex-direction:column;gap:16px">
    ${PROFILE_QS.map(([h, hint, qs]) => `<div class="card"><div class="card-h"><h3>${esc(h)}</h3></div><div class="card-b" style="padding-top:0">${qs.map(field).join('')}<div class="hint">${esc(hint)}</div></div></div>`).join('')}
  </div><div style="display:flex;flex-direction:column;gap:16px">
    <div class="card"><div class="card-h"><h3>From your master resume</h3><a class="btn sm" href="#/profile/master">${icon('file')}Master resume</a></div><div class="card-b">
      ${p ? `<p class="t2" style="font-size:13px">${esc([p.fullName, p.email, p.phone, p.location, p.linkedin, p.github, p.website].filter(Boolean).join(' | '))}</p>
      ${[...p.experience.map(e => [e.title, e.company, e]), ...p.education.map(e => [e.degree, e.school, e])].map(([a, b, e]) => `<div class="pf-row"><b>${esc(a)}, ${esc(b)}</b><span>${dates(e)}</span></div>`).join('')}
      <div class="hint">Autofill fills the experience and education sections a form already shows, in this order. It never adds a section.</div>`
      : '<p class="t2" style="font-size:13px">Confirm your master resume first. Your name, history and dates come only from it.</p>'}
    </div></div>
    <div class="card"><div class="card-h"><h3>How it is used</h3></div><div class="card-b"><p class="t2" style="font-size:13px">Saved in this browser only, and sent to the Proxa extension with each resume you send to Autofill. On a form, Proxa picks an option only when exactly one matches your answer; otherwise it leaves the question for you. It never ticks a checkbox. Changes apply to the next resume you send.</p></div></div>
  </div></div></div>`;
  // One copy for the page, written whole on each change, so two quick edits cannot overwrite each other.
  const current = { ...answers };
  $$('[data-pk]').forEach(el => el.onchange = async () => {
    current[el.dataset.pk] = el.value.trim().slice(0, 200);
    await db.kvSet('answers', { ...current }); toast('Saved');
  });
}

/* ---------------- models and settings ---------------- */
// C13b: the model tools the user connected, the default and the backup. Each runs on this computer with the user's
// own plan; the lock each one has, and its limit, is stated on its card (C13a).
const LIMIT = {
  claude: 'Runs with every tool turned off: it reads the prompt and writes an answer, nothing else.',
  codex: 'Codex has no single switch for its tools, so Proxa turns off each one that acts: the shell, commands, apps, browser, images, plugins and web search. It runs in a read-only sandbox in an empty temporary folder, so it cannot change files. A tool added in a later Codex version could still be on until Proxa turns it off too.',
};
let connectOpen = false;
// C16c: the sign-in the extension holds (C16b), as last read: { provider, state, error } or null. The link and the code
// are shown only in the extension's own sign-in tab; this page never sees them.
let signState = null, signPoll = null;
const signActive = v => v && (v.state === 'starting' || v.state === 'waiting');
const signCall = (payload, timeout = 10000) => bridge.call('signinPage', payload, timeout);
function watchSignin() {
  clearTimeout(signPoll);
  // A failed sign-in is watched too: Try again, or closing, in the Proxa sign-in tab changes it.
  if (!signActive(signState) && signState?.state !== 'failed') return;
  signPoll = setTimeout(async () => {
    if (!$('#pbody .md-grid')) return;   // left Profile, Models; the sign-in goes on, and the page picks it up again
    const was = signState;
    const v = await signCall({ action: 'state' }).catch(() => null);
    signState = v?.state === 'idle' ? (was.state === 'failed' ? was : { provider: was.provider, state: 'failed', error: 'The sign-in stopped. Start it again.' }) : v || was;
    if (signState.provider !== was.provider) signState = was;   // a sign-in for the other tool: this card keeps its own
    if (signState.state === was.state) return watchSignin();
    if (signState.state === 'done') { toast(`Signed in to ${PROVIDERS[was.provider].cli}`); signState = null; }
    models();
  }, 1200);
}
async function startSignin(p) {
  signState = { provider: p, state: 'starting' };
  await models();
  signState = await signCall({ action: 'open', provider: p }).catch(e => ({ provider: p, state: 'failed', error: e.message }));
  await models();
}
// What the card shows for a tool that is installed and not signed in.
function signBox(p) {
  const P = PROVIDERS[p], v = signState?.provider === p ? signState : null;
  if (signActive(v)) return `<div class="md-sign" aria-live="polite"><p class="sg-wait"><span class="spin"></span>Finish signing in in the Proxa tab that opened<button type="button" class="linkish" data-signcancel="${p}">Cancel</button></p></div>`;
  return `${v?.state === 'failed' ? `<div class="banner bad sg-err">${icon('alert')}<div class="grow">${esc(v.error)}</div></div>` : ''}
    <div class="sg-start"><button class="btn sm pri" data-signin="${p}">${icon('link')}${v?.state === 'failed' ? 'Try again' : `Sign in with ${esc(P.name)}`}</button></div>
    <p class="hint">Opens ${esc(P.by)}'s own sign-in page. Proxa never sees your password. Or run <code>${esc(P.login)}</code> in a terminal.</p>`;
}
const ON_WINDOWS = /win/i.test(navigator.userAgentData?.platform || navigator.platform || '');
async function saveModels(patch) {
  const s = await db.getSettings();
  await db.kvSet('settings', { ...s, models: cleanPrefs({ ...cleanPrefs(s.models), ...patch }) });
  await syncExt(); await refreshConn();
}
async function models() {
  const c = await refreshConn(), prefs = c.prefs;
  // A sign-in started earlier (or in another tab) is shown again where it stands.
  if (c.extension && c.connector && !signState) { const v = await signCall({ action: 'state' }, 5000).catch(() => null); if (signActive(v)) signState = v; }
  const tool = p => c.tools[p] || {};
  const state = p => !c.extension || !c.connector ? ['bad', 'Waiting for the connector'] : !tool(p).installed ? ['bad', `${PROVIDERS[p].cli} not found on this computer`]
    : !tool(p).loggedIn ? ['warn', 'Installed, not signed in'] : ['ok', `Ready${tool(p).plan ? `, ${tool(p).plan} plan` : ''}`];
  const fix = p => !c.extension || !c.connector || tool(p).loggedIn ? ''
    : !tool(p).installed ? `<p class="hint">Install <a href="${PROVIDERS[p].install}" target="_blank" rel="noopener">${esc(PROVIDERS[p].cli)}</a>, sign in, then click Check again.</p>`
    : signBox(p);
  const role = p => p === prefs.default ? '<span class="chip c-dark">Default</span>' : p === prefs.backup ? '<span class="chip c-approved">Backup</span>' : '';
  const card = p => {
    const [dot, st] = state(p), P = PROVIDERS[p];
    return `<div class="card md" data-p="${p}"><div class="card-h"><div class="md-h"><h3>${esc(P.name)}</h3><span class="s">${esc(P.cli)} · ${esc(P.by)}</span></div>${role(p)}</div><div class="card-b">
      <div class="flex"><span class="dot ${dot}"></span><b class="md-st">${esc(st)}</b></div>${fix(p)}
      ${P.models.length > 1 ? `<label class="f" for="md-m-${p}">Model</label><select id="md-m-${p}" data-model="${p}">${P.models.map(m => `<option value="${m}" ${prefs.model[p] === m ? 'selected' : ''}>${esc(MODEL_NAMES[m] || m)}</option>`).join('')}</select>` : ''}
      <p class="md-lim">${icon('shield')}<span>${esc(LIMIT[p])}</span></p>
      <div class="flex wrapf md-act">${p === prefs.default ? '' : `<button class="btn sm" data-def="${p}">Make default</button>`}${p === prefs.default ? '' : p === prefs.backup ? '<button class="btn sm" data-nobackup>No backup</button>' : `<button class="btn sm" data-backup="${p}">Make backup</button>`}<button class="btn sm ghost" data-rm="${p}">Remove</button></div>
    </div></div>`;
  };
  const more = AVAILABLE.filter(p => !prefs.connected.includes(p)), soon = Object.keys(PROVIDERS).filter(p => PROVIDERS[p].soon);
  const steps = [
    ['Add the extension', EXTENSION_STORE_URL ? `Add it from the Chrome Web Store, then come back to this page.<span class="step-act"><a class="btn sm pri" href="${EXTENSION_STORE_URL}" target="_blank" rel="noopener">${icon('plus')}Add to Chrome</a></span>`
      : 'chrome://extensions, turn on Developer mode, Load unpacked, choose the proxa-extension folder', c.extension],
    ['Install the connector', ON_WINDOWS ? `Download it and open ProxaConnector.exe once, then close every Chrome window and open Chrome again. Windows does not know this small program yet: if it says it protected your PC, click More info, then Run anyway.<span class="step-act"><a class="btn sm pri" href="${CONNECTOR_DOWNLOAD}">${icon('download')}Download the connector</a></span>`
      : 'Run sh proxa-connector/install.sh from the Proxa folder (needs Node.js), then close every Chrome window and open Chrome again', c.connector],
    ['Sign in to a model tool', 'Claude Code or Codex CLI, with your own account', false]];
  // C15c: an old connector is an update, not a first setup: one line and the download, nothing to read twice.
  const outdated = c.extension && /out of date/.test(c.error);
  const setup = outdated ? `<div class="card md-setup"><div class="card-h"><h3>Update the Proxa Connector</h3><span class="chip c-queued">Connector out of date</span></div><div class="card-b">
      <p class="t2" style="font-size:13px">The connector on this computer is older than this Proxa needs. ${ON_WINDOWS ? 'Download the new one and open it, then close every Chrome window and open Chrome again. If Windows says it protected your PC, click More info, then Run anyway.' : 'Run sh proxa-connector/install.sh again from the Proxa folder, then close every Chrome window and open Chrome again.'}</p>
      ${ON_WINDOWS ? `<div class="md-upd"><a class="btn sm pri" href="${CONNECTOR_DOWNLOAD}">${icon('download')}Download the connector</a></div>` : ''}</div></div>`
    : !c.extension || !c.connector ? `<div class="card md-setup"><div class="card-h"><h3>Set up once</h3><span class="chip c-queued">${!c.extension ? 'Extension missing' : 'Connector missing'}</span></div><div class="card-b"><div class="steps">${steps.map(([t, d, done], i) => `<div class="step"><span class="n ${done ? 'done' : ''}">${done ? icon('check') : i + 1}</span><div><b>${t}</b><span>${d}</span></div></div>`).join('')}</div></div></div>` : '';
  const picker = connectOpen && more.length ? `<div class="card md-pick"><div class="card-h"><h3>Connect a model</h3><button class="btn sm ghost" id="md-x" aria-label="Close">${icon('x')}</button></div><div class="card-b"><div class="md-opts">${more.map(p => `<button class="md-opt" data-add="${p}"><b>${esc(PROVIDERS[p].name)}</b><span>${esc(PROVIDERS[p].cli)} · ${esc(PROVIDERS[p].by)}</span>${tool(p).installed ? '<span class="chip c-offer">Found on this computer</span>' : c.connector ? '<span class="chip c-queued">Not installed</span>' : ''}</button>`).join('')}${soon.map(p => `<button class="md-opt" disabled data-soon="${p}"><b>${esc(PROVIDERS[p].name)}</b><span>${esc(PROVIDERS[p].cli)} · ${esc(PROVIDERS[p].by)}</span><span class="chip">Coming soon</span></button>`).join('')}</div>
    <p class="hint">Proxa runs the tool you already use, signed in with your own account and plan.</p></div></div>` : '';
  const shown = [prefs.default, prefs.backup, ...prefs.connected].filter((p, i, a) => p && a.indexOf(p) === i);
  pbody().innerHTML = `<div class="fade"><div class="head sub"><div><h2>Models</h2><p class="lead">Every resume, repair, master import, chat and draft answer goes to your default model. If a call to it fails, the same request goes once to your backup. Each runs on this computer with your own plan; Proxa has no server and no model of its own.</p></div>
    <div class="flex"><button class="btn" id="s-chk">${icon('refresh')}Check again</button>${more.length ? `<button class="btn pri" id="md-add" aria-expanded="${connectOpen}">${icon('plus')}Connect a model</button>` : ''}</div></div>
  ${auth.current()?.e2e ? `<div class="banner warn md-test">${icon('alert')}<div class="grow"><b>Test mode.</b> ${c.replay ? 'This local test account uses the Replay model. Switch to try the real models below.' : 'This local test account uses the real models below.'}</div><button class="btn sm" id="md-replay">${c.replay ? 'Use the real models' : 'Back to the Replay model'}</button></div>` : ''}
  ${picker}${setup}
  ${shown.length ? `<div class="grid-2 md-grid">${shown.map(card).join('')}</div>` : `<div class="card">${empty('plug', 'No model connected', 'Connect Claude or ChatGPT. Proxa needs one to write resumes.')}</div>`}
  </div>`;
  $('#s-chk').onclick = () => models();
  $('#md-replay') && ($('#md-replay').onclick = async () => { await db.kvSet('settings', { ...(await db.getSettings()), provider: c.replay ? 'local' : 'replay' }); syncExt(); await refreshConn(); renderTop(); models(); });
  $('#md-add') && ($('#md-add').onclick = () => { connectOpen = !connectOpen; models(); });
  $('#md-x') && ($('#md-x').onclick = () => { connectOpen = false; models(); });
  $$('[data-add]').forEach(b => b.onclick = async () => {
    const p = b.dataset.add;
    connectOpen = false;
    await saveModels({ connected: [...prefs.connected, p], default: prefs.default || p, backup: prefs.default && !prefs.backup ? p : prefs.backup });
    toast(`${label(p)} connected`);
    if (tool(p).installed && !tool(p).loggedIn) startSignin(p); else models();   // C16c: straight into its sign-in
  });
  $$('[data-signin]').forEach(b => b.onclick = () => startSignin(b.dataset.signin));
  $$('[data-signcancel]').forEach(b => b.onclick = async () => { await signCall({ action: 'cancel', provider: b.dataset.signcancel }).catch(() => {}); signState = null; models(); });
  watchSignin();
  $$('[data-def]').forEach(b => b.onclick = async () => { const p = b.dataset.def; await saveModels({ default: p, backup: prefs.backup === p ? prefs.default : prefs.backup }); toast(`${label(p)} is your default model`); models(); });
  $$('[data-backup]').forEach(b => b.onclick = async () => { await saveModels({ backup: b.dataset.backup }); toast(`${label(b.dataset.backup)} is your backup`); models(); });
  $$('[data-nobackup]').forEach(b => b.onclick = async () => { await saveModels({ backup: '' }); toast('No backup model'); models(); });
  $$('[data-rm]').forEach(b => b.onclick = async () => {
    const p = b.dataset.rm;
    await saveModels({ connected: prefs.connected.filter(x => x !== p), default: prefs.default === p ? prefs.backup : prefs.default, backup: prefs.backup === p ? '' : prefs.backup });
    toast(`${label(p)} removed`); models();
  });
  $$('[data-model]').forEach(el => el.onchange = async () => { await saveModels({ model: { ...prefs.model, [el.dataset.model]: el.value } }); toast('Saved'); });
}
async function settings() {
  const s = await db.getSettings(), u = auth.current(), dark = document.documentElement.dataset.theme === 'dark', crit = await getCriteria();
  pbody().innerHTML = `<div class="fade"><div class="head sub"><div><h2>Settings</h2><p class="lead">Your writing rules, how Proxa looks, and your data.</p></div></div>
  <div class="grid-2"><div style="display:flex;flex-direction:column;gap:16px">
    <div class="card"><div class="card-h"><h3>Writing rules</h3></div><div class="card-b" style="padding-top:0"><label class="f" for="s-ban">Words a resume must never use</label><textarea id="s-ban" rows="2">${esc(s.bannedWords)}</textarea><div class="hint">The truthfulness check also refuses dashes and anything not in your master resume.</div></div></div>
    <div class="card"><div class="card-h"><h3>Appearance</h3></div><div class="card-b"><button class="btn" id="s-theme">${icon(dark ? 'sun' : 'moon')}${dark ? 'Light' : 'Dark'} mode</button></div></div>
    <div class="card"><div class="card-h"><h3>Job search</h3><button type="button" class="linkish" id="c-reset">Reset to the defaults</button></div><form class="card-b" id="s-search" autocomplete="off" style="padding-top:0">
      <p class="t2" style="font-size:13px;margin-bottom:12px">Rules every search follows. The filters you change often are on the Jobs page.</p>
      <label class="f" for="c-exclude">Words that rule a job title out</label><textarea id="c-exclude" rows="3">${esc(crit.exclude)}</textarea>
      <label class="f" for="c-skip">Companies to skip</label><input id="c-skip" value="${esc(crit.skipCompanies)}"><div class="hint">Comma separated.</div>
      <details class="s-adv"><summary>Company career pages searched (${String(crit.boards).split(',').filter(x => x.trim()).length})</summary><textarea id="c-boards" rows="4" style="font:12px/1.5 var(--mono)">${esc(crit.boards)}</textarea><div class="hint">greenhouse:company, lever:company or ashby:company, from the address of the company's job page. Public job listings only.</div></details>
    </form></div>
  </div><div style="display:flex;flex-direction:column;gap:16px">

    <div class="card"><div class="card-h"><h3>Account and data</h3></div><div class="card-b">
      <p class="t2" style="font-size:13px">Signed in as <b>${esc(u.name)}</b>${u.e2e ? ' (local test account)' : ` with Google (${esc(u.email)})`}. Everything Proxa keeps is in this browser only: your master resume, jobs, sessions, decisions and the tracker. <a href="../privacy.html" target="_blank" rel="noopener">Privacy policy</a></p>
      <div class="flex wrapf" style="margin-top:12px"><button class="btn" id="s-clear">${icon('refresh')}Clear search results</button><button class="btn" id="s-out">${icon('logout')}Sign out</button></div>
      <button class="btn block" id="s-wipe" style="margin-top:12px;color:var(--bad)">${icon('trash')}Delete all my data</button>
    </div></div>
  </div></div></div>`;
  const save = async patch => { await db.kvSet('settings', { ...(await db.getSettings()), ...patch }); };
  $('#s-ban').onchange = e => save({ bannedWords: e.target.value }).then(() => { syncExt(); toast('Saved'); });
  $('#s-theme').onclick = () => { toggleTheme(); settings(); };
  $('#s-search').onchange = async () => { await saveCriteria({ exclude: $('#c-exclude').value, skipCompanies: $('#c-skip').value, boards: $('#c-boards').value }); toast('Saved. Find jobs again to use it.'); };
  $('#c-reset').onclick = async () => { await saveCriteria({ exclude: FIND.exclude, skipCompanies: FIND.skipCompanies, boards: FIND.boards }); toast('Job search reset to the defaults'); settings(); };
  $('#s-clear').onclick = async () => { feedCache = null; await db.kvSet('feed', null); toast('Search results cleared'); };
  $('#s-out').onclick = signOut;
  $('#s-wipe').onclick = async () => { if (!confirm('Delete your master resume, jobs, sessions, decisions and tracker from this browser? This cannot be undone.')) return; feedCache = null; await db.wipeAll(); await unstage({ all: true }); await forgetExt(); auth.signOut(); toast('All your data was deleted'); showAuth(); };
}
const PSEC = [['master', 'Master resume', 'file'], ['answers', 'Application answers', 'list'], ['models', 'Models', 'plug'], ['settings', 'Settings', 'sliders']];
async function profile(sec) {
  sec = PSEC.some(([k]) => k === sec) ? sec : 'master';
  const u = auth.current();
  view.innerHTML = `<div class="fade"><div class="head"><div><h1>Profile</h1><p class="lead">Your master resume, the answers application forms ask for, your models and your settings.</p></div></div>
  <nav class="seg ptabs" aria-label="Profile sections">${PSEC.map(([k, t, i]) => `<a href="#/profile/${k}" class="${k === sec ? 'on' : ''}" ${k === sec ? 'aria-current="page"' : ''}>${icon(i)}${t}</a>`).join('')}</nav>
  <div id="pbody"></div></div>`;
  $('.ptabs .on')?.scrollIntoView({ inline: 'center', block: 'nearest' });   // on a phone the strip scrolls; show the open tab
  await ({ master, answers, models, settings }[sec])();
}

/* ---------------- sign in ---------------- */
function loadGis() {
  return new Promise((res, rej) => {
    if (globalThis.google?.accounts?.id) return res();
    const s = document.createElement('script'); s.src = 'https://accounts.google.com/gsi/client'; s.async = true;
    s.onload = res; s.onerror = () => rej(new Error('Could not load Google sign-in. Check your connection and try again.'));
    document.head.append(s);
  });
}
function showAuth() {
  $('.menu')?.remove(); $('.app').hidden = true; const box = $('#auth'); box.hidden = false; document.title = 'Sign in · Proxa';
  box.innerHTML = `<div class="auth">
  <aside class="auth-art"><a class="brand" href="../" aria-label="Proxa home">${lockup()}</a>${symbol('big')}
    <h2>A resume for every job. Built only from yours.</h2>
    <ul><li>${icon('check')}Upload your resume once. It becomes your master</li><li>${icon('check')}Proxa finds jobs that match. You pick one, and it writes a resume for it</li><li>${icon('check')}Every line is checked against your master. You approve, apply and press Submit</li></ul>
    <div class="foot">${icon('lock')}There is no Proxa server. Your data stays in this browser.</div></aside>
  <div class="auth-main"><div class="auth-card fade">
    <a class="brand m-brand" href="../" aria-label="Proxa home">${lockup()}</a>
    <h1>Sign in to Proxa</h1><p class="sub">Use your Google account. Your resumes and applications stay in this browser.</p>
    <div id="g-btn" style="min-height:44px;display:flex;justify-content:center"></div>
    <div class="err" id="a-err" role="alert"></div>
    <p class="hint" style="margin-top:22px">Google tells Proxa your name, email and picture, and nothing else. Proxa keeps them in this browser to know whose data to open. <a href="../privacy.html">Privacy policy</a></p>
  </div></div></div>`;
  const err = m => { const e = $('#a-err'); e.textContent = m; e.classList.toggle('on', !!m); };
  if (!GOOGLE_CLIENT_ID) { $('#g-btn').innerHTML = `<div class="banner warn" style="margin:0;width:100%">${icon('alert')}<div class="grow">Google sign-in is not set up in this copy yet. Add a client ID in js/config.js (see README).</div></div>`; return; }
  loadGis().then(() => {
    google.accounts.id.initialize({ client_id: GOOGLE_CLIENT_ID, auto_select: false, callback: async r => {
      try { const u = auth.signInWithGoogle(r.credential, GOOGLE_CLIENT_ID); location.hash = '#/home'; await enterApp(); toast(`Signed in as ${u.name}`); }
      catch (e) { err(e.message); }
    } });
    google.accounts.id.renderButton($('#g-btn'), { theme: document.documentElement.dataset.theme === 'dark' ? 'filled_black' : 'outline', size: 'large', shape: 'pill', text: 'signin_with', width: 320 });
  }).catch(e => err(e.message));
}

/* ---------------- shell ---------------- */
function renderMe() {
  const u = auth.current(); if (!u) return;
  // A Google account shows its own photo; without one it shows a person icon, never initials.
  const av = $('#me-av'), pic = safeUrl(u.picture || '');
  av.innerHTML = pic ? `<img src="${esc(pic)}" alt="" referrerpolicy="no-referrer">` : icon('user');
  $('#me-name').textContent = u.name; $('#me-email').textContent = u.e2e ? 'Local test account' : u.email;
}
function openMenu() {
  if ($('.menu')) return $('.menu').remove();
  const u = auth.current(), r = $('#me').getBoundingClientRect(), dark = document.documentElement.dataset.theme === 'dark';
  const m = document.createElement('div'); m.className = 'menu';
  m.style.left = r.left + 'px'; m.style.bottom = (innerHeight - r.top + 6) + 'px'; m.style.width = Math.max(230, r.width) + 'px';
  m.innerHTML = `<div class="mh"><b>${esc(u.name)}</b><span>${esc(u.e2e ? 'Local test account' : u.email)}</span></div>
    <a href="#/profile/settings">${icon('sliders')}Settings</a><button data-a="theme">${icon(dark ? 'sun' : 'moon')}${dark ? 'Light' : 'Dark'} mode</button>
    <div class="sep" style="margin:4px 0"></div><button data-a="out" class="danger">${icon('logout')}Sign out</button>`;
  document.body.append(m);
  m.onclick = e => {
    const a = e.target.closest('[data-a]')?.dataset.a; if (e.target.closest('a')) return m.remove();
    if (a === 'theme') { toggleTheme(); m.remove(); }
    if (a === 'out') signOut();
  };
  setTimeout(() => document.addEventListener('mousedown', function h(e) { if (!m.contains(e.target) && !e.target.closest('#me')) { m.remove(); document.removeEventListener('mousedown', h); } }), 0);
}
hydrateIcons(document.querySelector('.side'));
$('#me').onclick = openMenu;
function renderTop() {
  $('#demobar').innerHTML = conn.replay ? `<div class="demo-bar">${icon('alert')}<div class="grow"><b>Test mode.</b> The Replay model is on: answers come from a seeded stand-in, not a real model.</div></div>` : '';
}
// C13d: coming back to this tab after filling a form elsewhere brings the side panel's events into their sessions at once.
const comeBack = async () => {
  if (document.hidden || !auth.current() || $('.app').hidden) return;
  if (await takeEvents()) route();
};
document.addEventListener('visibilitychange', comeBack);
addEventListener('focus', comeBack);
async function enterApp() {
  const u = auth.current(); if (!u) return showAuth();
  db.useUser(u.id);
  // The local test account starts on the Replay model; on localhost only, Profile, Models can switch it to the real models.
  if (u.e2e && !(await db.kvGet('settings'))?.provider) await db.kvSet('settings', { ...(await db.getSettings()), provider: 'replay' });
  if (!u.e2e && (await db.getSettings()).provider === 'replay') await db.kvSet('settings', { ...(await db.getSettings()), provider: 'local' });
  $('#auth').hidden = true; $('#auth').innerHTML = ''; $('.app').hidden = false; document.title = 'Proxa';
  // Draw first: finding out that no extension is installed takes up to a second.
  conn = { ...conn, replay: (await db.getSettings()).provider === 'replay' }; conn.ready ||= conn.replay;
  renderMe(); counts(); route();
  refreshConn().then(async () => { renderTop(); syncExt(); const taken = await takeEvents(); if (taken || /^#\/home|^#?$/.test(location.hash)) route(); }).catch(() => {});
}
// C12a: the old addresses keep working.
const MOVED = { feed: '#/jobs', run: '#/jobs', master: '#/profile/master', settings: '#/profile/settings' };
async function route() {
  const u = auth.current(); if (!u) return showAuth();
  if ($('.app').hidden) return enterApp();
  $('.menu')?.remove(); renderTop();
  const [, page, arg] = (location.hash.slice(1).split('?')[0] || '/home').split('/');
  if (MOVED[page]) return location.replace(MOVED[page]);
  if (page === 'job') return location.replace(`#/agent/${arg || ''}`);
  $$('.nav[data-n]').forEach(a => a.classList.toggle('on', a.dataset.n === (page || 'home')));
  window.scrollTo(0, 0);
  if (page === 'agent' && arg) return agentSession(decodeURIComponent(arg));
  ({ home, jobs: jobsPage, agent: agentPage, tracker, profile: () => profile(arg), inbox }[page] || home)();
}
window.addEventListener('hashchange', route);
// C12e test hook: on http://localhost only, #/...?e2e=1 signs in a local test user with the Replay model.
if (/[?&]e2e=1/.test(location.hash) && auth.isLocal() && !auth.current()?.e2e) { auth.signOut(); auth.testLogin(); }
auth.current() ? enterApp() : showAuth();
