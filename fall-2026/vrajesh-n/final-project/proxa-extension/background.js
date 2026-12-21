// Proxa service worker: model calls through the Proxa Connector to the tools on this computer (C13a), the approved
// handoffs the side panel fills forms from (C6c, C7), the synced master, account and models and the pending job of the
// job page panel (C8, C13c), and the events the user makes with a handoff for its Agent session (C13d). It reads no
// pages and never submits, applies or sends.
import { PROVIDERS, cleanPrefs, signinLink, cleanSigninCode, CONNECTOR_MIN, olderThan } from './core/models.js';
const get = async k => (await chrome.storage.local.get(k))[k];

// Only the Proxa web app may call the page ops, and only these (security review S1, 2026-12-20).
// The extension trusts only the app sites its own manifest runs the bridge on (C15d): the unpacked build lists
// localhost:8080 too, for the README's local run and the stranger run; the Web Store build lists only proxafor.me.
// C18i (review V9): only the app itself, under /app/; the landing and privacy pages never reach the extension.
const KNOWN_APPS = [['http://localhost:8080', '/app/'], ['https://proxafor.me', '/app/']];
export const appOrigins = listed => KNOWN_APPS.filter(([o]) => !Array.isArray(listed) || listed.some(m => m.startsWith(`${o}/`)));
const listedApps = (() => { try { return chrome.runtime.getManifest().content_scripts.flatMap(c => c.matches); } catch { return null; } })();
export const APP_ORIGINS = appOrigins(listedApps);
export const PAGE_OPS = new Set(['ping', 'ask', 'handoff', 'unstage', 'sync', 'forget', 'inbox', 'events', 'signinPage']);
// Job sites the side panel may fill, as optional host permissions the user grants in Chrome's prompt (manifest.json).
export const ATS = ['https://boards.greenhouse.io/*', 'https://job-boards.greenhouse.io/*', 'https://jobs.lever.co/*', 'https://jobs.ashbyhq.com/*'];
export const MAX_PDF = 2 * 1024 * 1024;
const DAY = 24 * 3600e3;
export const fromApp = sender => { try { const u = new URL(sender.url); return APP_ORIGINS.some(([o, p]) => u.origin === o && u.pathname.startsWith(p)); } catch { return false; } };

chrome.action.onClicked.addListener(tab => chrome.sidePanel.open({ windowId: tab.windowId }));
chrome.sidePanel.setPanelBehavior?.({ openPanelOnActionClick: true }).catch(() => {});

// ---- Models (C13a, C13c) ----
// The user's own model tools (Claude Code, Codex CLI) through the local Proxa Connector, with their own plans.
const HOST = 'com.proxa.connector';
const DOWNLOAD = 'https://github.com/Vrajesh-works/agent-proxa/releases/latest/download/ProxaConnector.exe';
const NOT_INSTALLED = `Proxa Connector not installed. On Windows download it from ${DOWNLOAD} and open it; on a Mac run install.sh. Then restart Chrome.`;
const OUT_OF_DATE = `The Proxa Connector on this computer is out of date. On Windows download the new one from ${DOWNLOAD} and open it; on a Mac run install.sh again. Then restart Chrome.`;
const native = (op, payload = {}) => new Promise((res, rej) => {
  chrome.runtime.sendNativeMessage(HOST, { op, payload }, r => {
    if (chrome.runtime.lastError) return rej(new Error(NOT_INSTALLED));
    r?.ok ? res(r.data) : rej(new Error(r?.error || 'Connector error'));
  });
});
async function modelStatus() {
  const models = (await get('synced'))?.models || cleanPrefs(undefined);
  let tools = {}, connector = '', error = '';
  try { ({ connector, ...tools } = await native('status')); } catch (e) { error = e.message; }
  // A connector older than this Proxa needs (C15c) is out of date, so the app and side panel show the download.
  if (connector && olderThan(connector, CONNECTOR_MIN)) { connector = ''; tools = {}; error = OUT_OF_DATE; }
  const ready = models.connected.some(p => tools[p]?.installed && tools[p]?.loggedIn);
  return { connector, error, tools, models, ready };
}
let statusCache = null, statusAt = 0;
async function cachedStatus(force) {
  if (!force && statusCache && Date.now() - statusAt < 60000) return statusCache;
  statusCache = await modelStatus(); statusAt = Date.now(); return statusCache;
}

// ---- Sign in to a model tool from Proxa (C16b) ----
// One sign-in at a time, on a native messaging port: the connector keeps the tool's own sign-in running while the port
// is open (an open port also keeps this service worker alive), and closing the port stops it. The link and the code go
// only to the extension's own sign-in tab (op signin); a web page may only open that tab, read how the sign-in ended
// and cancel it (op signinPage), so no script on a page can finish a sign-in on its own account (security review,
// 2026-12-20).
const SIGNIN_ACTIONS = ['start', 'state', 'code', 'cancel'];
export function cleanSignin(r) {
  const action = r?.action;
  if (!SIGNIN_ACTIONS.includes(action)) throw new Error('Unknown action');
  if (action === 'state') return { action };
  const P = PROVIDERS[r.provider];
  if (!P) throw new Error('Unknown provider');
  if (P.soon) throw new Error(`${P.cli} is not supported by Proxa yet.`);
  if (action !== 'code') return { action, provider: r.provider };
  if (r.provider !== 'claude') throw new Error('Only Claude asks for a pasted code.');
  const code = cleanSigninCode(r.code);
  if (!code) throw new Error('That does not look like a sign-in code.');
  return { action, provider: r.provider, code };
}
const PAGE_ACTIONS = ['open', 'state', 'cancel'];
export function cleanSigninPage(r) {
  if (!PAGE_ACTIONS.includes(r?.action)) throw new Error('Unknown action');
  return r.action === 'state' ? { action: 'state' } : { action: r.action, provider: cleanSignin({ action: 'start', provider: r.provider }).provider };
}
export const pageView = v => (v.state === 'idle' ? { state: 'idle' } : { provider: v.provider, state: v.state, error: v.error });
let signin = null, portId = 0, signTab = null, appTab = null;
const closeSignTab = () => { if (signTab != null) chrome.tabs.remove(signTab).catch(() => {}); signTab = null; };
// Closing the sign-in tab cancels the sign-in.
chrome.tabs.onRemoved.addListener(id => { if (id === signTab) { signTab = null; if (active(signin)) endSignin(signin, 'cancelled'); } });
const signinView = () => (signin ? { provider: signin.provider, state: signin.state, url: signin.url, code: signin.code, error: signin.error } : { state: 'idle' });
const active = s => !!s && (s.state === 'starting' || s.state === 'waiting');
function endSignin(s, state, error = '') {
  if (signin !== s || !active(s)) return;
  Object.assign(s, { state, error: String(error).slice(0, 400) });
  statusCache = null;   // the app sees the new status at once
  try { s.port.disconnect(); } catch { /* closed */ }
  if (state === 'cancelled') closeSignTab();
  if (state === 'done') {   // the tab says so for a moment, then closes and the app tab comes back
    const tab = signTab, app = appTab;
    signTab = null;
    setTimeout(() => { if (tab != null) chrome.tabs.remove(tab).catch(() => {}); if (app != null) chrome.tabs.update(app, { active: true }).catch(() => {}); }, 1500);
  }
}
async function startSignin(provider) {
  if (active(signin)) endSignin(signin, 'cancelled');
  const port = chrome.runtime.connectNative(HOST), pending = new Map();
  const s = { provider, state: 'starting', url: '', code: '', error: '', port };
  const call = (op, payload) => new Promise((res, rej) => { const id = ++portId; pending.set(id, { res, rej }); port.postMessage({ id, op, payload }); });
  signin = s;
  port.onMessage.addListener(m => {
    if (m?.event === 'signin') { if (m.provider === provider) endSignin(s, m.ok ? 'done' : m.cancelled ? 'cancelled' : 'failed', m.ok ? '' : m.error || 'The sign-in failed.'); return; }
    const w = pending.get(m?.id);
    if (!w) return;
    pending.delete(m.id);
    m.ok ? w.res(m.data) : w.rej(new Error(m.error || 'Connector error'));
  });
  port.onDisconnect.addListener(() => {
    const msg = chrome.runtime.lastError ? NOT_INSTALLED : 'The Proxa Connector stopped before the sign-in finished. Start it again.';
    for (const w of pending.values()) w.rej(new Error(msg));
    pending.clear();
    endSignin(s, 'failed', msg);
  });
  try {
    const r = await call('signin', { provider });
    const url = signinLink(provider, r?.url), code = provider === 'codex' ? String(r?.code || '') : '';
    if (!url || (provider === 'codex' && !/^[A-Z0-9]{4,8}-[A-Z0-9]{4,8}$/.test(code))) throw new Error(`${PROVIDERS[provider].cli} did not show a sign-in link Proxa can trust.`);
    if (signin === s && s.state === 'starting') Object.assign(s, { state: 'waiting', url, code, sendCode: c => call('signinCode', { provider, code: c }) });
  } catch (e) { endSignin(s, 'failed', /Unknown op/.test(e.message) ? OUT_OF_DATE : e.message); }
  return signinView();
}
async function signinPageOp(payload, sender) {
  const r = cleanSigninPage(payload);
  if (r.action === 'open') {
    const started = startSignin(r.provider);   // takes the place of any sign-in still running, and closes its tab
    appTab = sender?.tab?.id ?? null;
    const tab = await chrome.tabs.create({ url: chrome.runtime.getURL(`signin.html?p=${r.provider}`), ...(sender?.tab ? { index: sender.tab.index + 1 } : {}) });
    signTab = tab.id;
    started.catch(() => {});
  } else if (r.action === 'cancel' && active(signin) && signin.provider === r.provider) endSignin(signin, 'cancelled');
  return pageView(signinView());
}
async function signinOp(payload) {
  const r = cleanSignin(payload);
  if (r.action === 'start') return startSignin(r.provider);
  if (r.action === 'cancel') { if (active(signin) && signin.provider === r.provider) endSignin(signin, 'cancelled'); return signinView(); }
  if (r.action === 'code') {
    if (!active(signin) || signin.provider !== r.provider || !signin.sendCode) throw new Error('No Claude sign-in is running. Start it again.');
    await signin.sendCode(r.code);
  }
  return signinView();
}

// The page's request is rebuilt from known fields with a capped size, never forwarded as is (security review S7).
export function cleanAsk(r) {
  const p = PROVIDERS[r?.provider];
  if (!p) throw new Error('Unknown provider');
  return { provider: r.provider, model: p.models.includes(r.model) ? r.model : p.models[0], system: String(r.system ?? '').slice(0, 20000),
    user: String(r.user ?? '').slice(0, 200000), max_tokens: Math.min(Number(r.max_tokens) || 4000, 8000) };
}
// C13e: while the app is in local test mode (the seeded Replay model), no request reaches a real model from here.
export const testModeError = synced => (synced?.testMode === true
  ? 'Proxa is in test mode: it uses the Replay model, a seeded stand-in, so no real model is asked from here. To use your real models, open Proxa, Profile, Models, and click Use the real models.' : '');
// C18k (review V11): the caller's max_tokens is a real cap: a reply longer than 8 characters per token is refused.
export const replyError = (text, maxTokens) => (String(text).length > maxTokens * 8
  ? `The model's reply was longer than this request allows (${(maxTokens * 8).toLocaleString('en-US')} characters), so Proxa did not use it. Try again.` : '');
async function ask(req) {
  const stop = testModeError(await get('synced'));
  if (stop) throw new Error(stop);
  const { provider, model, system, user, max_tokens } = cleanAsk(req);
  const text = String((await native('ask', { provider, model, system, user })).text ?? '');
  const tooLong = replyError(text, max_tokens);
  if (tooLong) throw new Error(tooLong);
  return { text };
}

// ---- Autofill handoffs (C6c) ----
// The app sends one record per approved job (core/handoff.js). Rebuilt from known fields with caps, like claude() (S7).
export function handoffError(r, now = Date.now()) {
  if (!r || typeof r !== 'object' || typeof r.jobId !== 'string' || !r.jobId) return 'no job';
  if (!Number.isFinite(r.validUntil) || r.validUntil <= now) return 'expired';
  if (r.validUntil > now + DAY) return 'too long';
  const b = r.pdf?.base64;
  if (typeof b !== 'string' || !b.startsWith('JVBERi0')) return 'not a PDF';   // "%PDF-" in base64
  if (b.length * 3 / 4 > MAX_PDF) return 'too large';
  return '';
}
// The PDF must match the SHA-256 it came with, recomputed here, not taken from the page (security review of de0df06).
export async function pdfIntact(pdf) {
  try {
    const bytes = Uint8Array.from(atob(pdf.base64), c => c.charCodeAt(0));
    const hex = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(b => b.toString(16).padStart(2, '0')).join('');
    return typeof pdf.sha256 === 'string' && hex === pdf.sha256;
  } catch { return false; }
}
const cap = (v, n = 300) => String(v ?? '').slice(0, n);
const FIELDS = ['firstName', 'lastName', 'fullName', 'email', 'phone', 'location', 'linkedin', 'github', 'website'];
const onAts = u => { try { const x = new URL(u); return x.protocol === 'https:' && ATS.some(p => x.origin === new URL(p.replace('*', '')).origin); } catch { return false; } };
// C7c: the profile autofill uses, and the facts Draft answers checks against (core/profile.js, core/handoff.js).
const ANSWER_KEYS = ['authorized', 'sponsorship', 'relocate', 'availableDate', 'salary', 'gender', 'race', 'hispanic', 'veteran', 'disability'];
const list = (v, n) => Array.isArray(v) ? v.slice(0, n) : [];
const int = (v, lo, hi) => Number.isInteger(v) && v >= lo && v <= hi ? v : undefined;
const ym = s => Object.fromEntries([['month', int(s?.month, 1, 12)], ['year', int(s?.year, 1900, 2100)]].filter(([, v]) => v !== undefined));
const span = e => ({ dates: cap(e?.dates, 60), start: ym(e?.start), end: ym(e?.end), current: e?.current === true });
export function cleanProfile(p) {
  const out = Object.fromEntries(FIELDS.map(k => [k, cap(p?.[k])]));
  out.experience = list(p?.experience, 30).map(e => ({ company: cap(e?.company, 120), title: cap(e?.title, 200), location: cap(e?.location, 120), ...span(e) }));
  out.education = list(p?.education, 10).map(e => ({ school: cap(e?.school, 160), degree: cap(e?.degree, 160), ...span(e) }));
  out.skills = list(p?.skills, 200).map(x => cap(x, 80));
  for (const k of ['company', 'title', 'school', 'degree', ...ANSWER_KEYS]) if (p?.[k]) out[k] = cap(p[k], 200);
  return out;
}
// Only the string fields a master has (core/master.js), so the extension's check reads the same text the app's does.
const pick = (o, keys, n) => Object.fromEntries(keys.filter(k => typeof o?.[k] === 'string').map(k => [k, o[k].slice(0, n)]));
const bullets = b => list(b, 40).map(x => pick(x, ['id', 'text'], 1000));
export function cleanFacts(f) {
  const m = f?.master;
  return {
    master: {
      ...pick(m, ['name', 'email', 'phone', 'location', 'links'], 300), ...pick(m, ['summary'], 2000),
      skills: list(m?.skills, 200).map(x => cap(x, 80)),
      experience: list(m?.experience, 30).map(e => ({ ...pick(e, ['id', 'company', 'title', 'dates', 'location'], 200), bullets: bullets(e?.bullets) })),
      projects: list(m?.projects, 30).map(e => ({ ...pick(e, ['id', 'name', 'stack'], 200), bullets: bullets(e?.bullets) })),
      education: list(m?.education, 10).map(e => pick(e, ['school', 'degree', 'dates'], 200)),
    },
    job: { title: cap(f?.job?.title, 200), company: cap(f?.job?.company, 120), description: cap(f?.job?.description, 20000) },
  };
}
const live = (fills, now = Date.now()) => Object.fromEntries(Object.entries(fills || {}).filter(([, r]) => r?.validUntil > now));
async function handoff(r) {
  const err = handoffError(r);
  if (err) throw new Error(`Handoff refused: ${err}`);
  if (!(await pdfIntact(r.pdf))) throw new Error('Handoff refused: the PDF does not match its SHA-256');
  const rec = {
    jobId: cap(r.jobId, 200), company: cap(r.company, 120), title: cap(r.title, 200), formUrl: onAts(r.formUrl) ? cap(r.formUrl, 500) : '',
    fields: Object.fromEntries(FIELDS.map(k => [k, cap(r.fields?.[k])])), resumeHash: cap(r.resumeHash, 64), validUntil: r.validUntil,
    pdf: { name: cap(r.pdf.name, 120).replace(/[^\w .()-]/g, '') || 'resume.pdf', base64: r.pdf.base64, sha256: cap(r.pdf.sha256, 64) }, at: Date.now(), sessionId: cap(r.sessionId, 100),
    profile: cleanProfile(r.profile), facts: cleanFacts(r.facts), bannedWords: cap(r.bannedWords, 2000),
  };
  const fills = live(await get('fills'));
  rec.answers = fills[rec.jobId]?.answers || {};   // answers the user kept for this job survive a new approval
  fills[rec.jobId] = rec;
  await chrome.storage.local.set({ fills });
  return { staged: Object.keys(fills).length };
}
async function unstage({ jobId, all }) {
  const fills = all ? {} : live(await get('fills'));
  delete fills[String(jobId)];
  await chrome.storage.local.set({ fills });
  return true;
}

// ---- Job page panel (C8c, C8d) ----
// The app sends the master, its criteria and banned words so the side panel can score the job on any tab without a
// model call. Rebuilt from known fields with caps; the app's origin is taken from the sender, never from the page.
const TEXT_KEYS = ['roles', 'exclude', 'skipCompanies'], NUM_KEYS = ['hours', 'maxYears', 'minSkills'], BOOL_KEYS = ['usOnly', 'skipDefense'];
export function cleanSync(p, app) {
  if (!p?.master || typeof p.master !== 'object') return null;
  const c = p.criteria || {};
  const criteria = {
    ...Object.fromEntries(TEXT_KEYS.filter(k => typeof c[k] === 'string').map(k => [k, c[k].slice(0, 2000)])),
    ...Object.fromEntries(NUM_KEYS.filter(k => typeof c[k] === 'number' && Number.isFinite(c[k])).map(k => [k, c[k]])),
    ...Object.fromEntries(BOOL_KEYS.filter(k => typeof c[k] === 'boolean').map(k => [k, c[k]])),
  };
  const account = { name: cap(p.account?.name, 200), email: cap(p.account?.email, 200) };
  return { master: cleanFacts({ master: p.master }).master, criteria, bannedWords: cap(p.bannedWords, 2000), account, models: cleanPrefs(p.models), testMode: p.testMode === true, app: cap(app, 200), at: Date.now() };
}
// One pending job at a time, gone after an hour: the side panel stages it, the app takes it at #/inbox.
export const INBOX_MS = 3600e3;
export function cleanInbox(j, now = Date.now()) {
  let url;
  try { url = new URL(j?.url); } catch { return null; }
  if (url.protocol !== 'https:') return null;
  const out = { title: cap(j.title, 200).trim(), company: cap(j.company, 200), location: cap(j.location, 200), description: cap(j.description, 30000), url: cap(url.href, 2000) };
  if (!out.title || out.description.length < 200) return null;
  if (Number.isFinite(j.posted)) out.posted = j.posted;
  out.from = j.from === 'jsonld' ? 'jsonld' : 'page';
  out.until = now + INBOX_MS;
  return out;
}
const appOrigin = sender => new URL(sender.url).origin;
async function sync(p, sender) {
  const s = cleanSync(p, appOrigin(sender));
  if (!s) throw new Error('Sync refused: no master');
  await chrome.storage.local.set({ synced: s });
  return true;
}
async function forget() { statusCache = null; await chrome.storage.local.remove(['synced', 'inbox', 'events']); return true; }
async function inbox() {
  const j = await get('inbox');
  await chrome.storage.local.remove('inbox');
  return j?.until > Date.now() ? j : null;
}
async function stageJob({ job }) {
  const s = await get('synced');
  if (!s?.app) throw new Error('Open Proxa once so the extension knows your master resume.');
  const j = cleanInbox(job);
  if (!j) throw new Error('This page does not look like a job posting.');
  await chrome.storage.local.set({ inbox: j });
  return { app: s.app };
}

// ---- Events for the Agent session (C13d) ----
// What the user did with a handoff in the side panel: fill, draft, and the user's own "I submitted it" (applied, C9c),
// never inferred from a page. Kept until the app takes them: at most 200, none older than 30 days, one applied per job.
export const EVENTS_MS = 30 * DAY, MAX_EVENTS = 200, EVENT_KINDS = ['fill', 'draft', 'applied'];
const cleanEvent = e => ({ jobId: e.jobId.slice(0, 200), sessionId: cap(e.sessionId, 100), kind: e.kind, text: cap(e.text, 500), at: e.at });
export const takeEvents = (events, now = Date.now()) => (Array.isArray(events) ? events : [])
  .filter(e => typeof e?.jobId === 'string' && e.jobId && EVENT_KINDS.includes(e.kind) && Number.isFinite(e.at) && now - e.at <= EVENTS_MS).map(cleanEvent);
export function addEvent(events, e, now = Date.now()) {
  if (typeof e?.jobId !== 'string' || !e.jobId) throw new Error('no job');
  if (!EVENT_KINDS.includes(e.kind)) throw new Error('unknown kind');
  const ev = cleanEvent({ ...e, at: now });
  const kept = takeEvents(events, now).filter(x => !(ev.kind === 'applied' && x.kind === 'applied' && x.jobId === ev.jobId));
  return [...kept, ev].slice(-MAX_EVENTS);
}
async function logEvent(e) { await chrome.storage.local.set({ events: addEvent(await get('events'), e) }); return true; }
async function events() { const e = takeEvents(await get('events')); await chrome.storage.local.remove('events'); return e; }

const ops = {
  ping: async () => {
    const s = await cachedStatus();
    return { version: chrome.runtime.getManifest().version, connector: s.connector, error: s.error, tools: s.tools };
  },
  ask,
  handoff,
  unstage,
  sync,
  forget,
  inbox,
  events,
  signinPage: signinPageOp,
  // The extension's own pages only (the side panel, the sign-in tab):
  signin: signinOp,
  stageJob,
  logEvent,
  status: () => cachedStatus(true),

};
// The extension's own pages (the side panel, also when opened as a tab) may use every op; Chrome sets sender.url and a
// web page cannot make it an extension address. Anything else: only the Proxa app's content script, only page ops.
export const allowed = (sender, op, self = { id: chrome.runtime.id, base: chrome.runtime.getURL('') }) =>
  sender?.id === self.id && String(sender.url || '').startsWith(self.base) ? true : !!sender?.tab && fromApp(sender) && PAGE_OPS.has(op);
chrome.runtime.onMessage.addListener((m, sender, send) => {
  if (!ops[m?.op]) return false;
  if (!allowed(sender, m.op)) { send({ ok: false, error: 'Not allowed' }); return false; }
  ops[m.op](m.payload || {}, sender).then(data => send({ ok: true, data })).catch(e => send({ ok: false, error: String(e.message || e) }));
  return true;
});
