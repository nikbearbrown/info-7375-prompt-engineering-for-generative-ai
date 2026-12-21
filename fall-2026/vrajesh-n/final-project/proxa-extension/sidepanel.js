// Proxa side panel: the job on this tab (C8), autofill (C6c, C7), and the account and models of the Proxa app (C13c). fill.js and job.js are
// loaded before this module, for their pure parts (proxaSameForm, proxaSameCompany, proxaQuestionKey, proxaReadJob);
// they are injected into the tab only on a click.
import { checkAnswer, flaggedLeft } from './core/trace.js';
import { fit } from './core/match.js';
import { PROVIDERS, cleanPrefs, askWith, label } from './core/models.js';

const $ = id => document.getElementById(id);
const send = (op, payload) => chrome.runtime.sendMessage({ op, payload }).then(r => { if (!r?.ok) throw new Error(r?.error || 'Error'); return r.data; });
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// ---- Account and models (C13c): the account signed in to Proxa and the models chosen there, with their status. ----
const ROLE = (m, p) => (p === m.default ? '<span class="role def">Default</span>' : p === m.backup ? '<span class="role">Backup</span>' : '<span class="role">Connected</span>');
async function render() {
  const [{ synced }, s] = await Promise.all([chrome.storage.local.get('synced'), send('status')]);
  const a = synced?.account, m = s.models;
  const who = a?.name
    ? `<div class="who"><span class="av" aria-hidden="true">${esc(a.name.trim().charAt(0).toUpperCase())}</span><div><b>${esc(a.name)}</b><span class="mut">${esc(a.email || 'Local test account')}</span></div></div>`
    : '<p>Open the Proxa app and sign in. The extension uses the same account and the same models; there is nothing to sign in to here.</p>';
  let tools;
  // C13e: in local test mode the app uses the Replay model, so that is what the side panel shows, not the real models.
  if (synced?.testMode) tools = '<p><span class="warn">Test mode.</span> Proxa uses the Replay model, a seeded stand-in, not a real model, so Draft answers is off here.</p>';
  else if (!s.connector) tools = /out of date/.test(s.error) ? `<p><span class="bad">Proxa Connector out of date.</span></p><p class="mut">On Windows: <a href="https://github.com/Vrajesh-works/agent-proxa/releases/latest/download/ProxaConnector.exe" target="_blank" rel="noopener">download the new Proxa Connector</a> and open it. On a Mac: run <code>install.sh</code> again. Then restart Chrome.</p>`
    : `<p><span class="bad">Proxa Connector not installed.</span></p><p class="mut">On Windows: <a href="https://github.com/Vrajesh-works/agent-proxa/releases/latest/download/ProxaConnector.exe" target="_blank" rel="noopener">download the Proxa Connector</a> and open it. On a Mac: run <code>install.sh</code>. Then restart Chrome.</p>`;
  else tools = `<ul class="mdl">${m.connected.map(p => {
    const t = s.tools[p] || {}, P = PROVIDERS[p];
    const st = !t.installed ? `<span class="bad">Not installed on this computer.</span> <a href="${P.install}" target="_blank" rel="noopener">Get ${esc(P.cli)}</a><br><button class="sec" data-re>Check again</button>`
      : !t.loggedIn ? `<span class="warn">Not signed in.</span><br><button data-login="${p}">Sign in with ${esc(P.name)}</button><button class="sec" data-re>Check again</button>`
      : `<span class="ok">Ready</span>${t.plan ? `<span class="mut">, ${esc(t.plan)} plan</span>` : ''}`;
    return `<li><span class="nm">${esc(P.name)}</span><span class="via">${esc(P.cli)}</span>${ROLE(m, p)}<span class="st">${st}</span></li>`;
  }).join('') || '<li class="mut">No model connected. Connect one in Proxa.</li>'}</ul>`;
  $('ac').innerHTML = who + tools + (a?.name ? '<p class="mut">Change models in Proxa, Profile, Models. Signing out of Proxa clears this.</p>' : '');
  document.querySelectorAll('[data-re]').forEach(b => b.onclick = render);
  // C16c: signing in happens on Profile, Models in the app, which shows the tool's own link and code.
  document.querySelectorAll('[data-login]').forEach(b => b.onclick = () => chrome.tabs.create({ url: `${synced?.app || 'https://proxafor.me'}/app/#/profile/models` }));
}
render().catch(e => ($('ac').innerHTML = `<p class="bad">${esc(e.message)}</p>`));
// The models the app chose, default first, backup on failure (C13b).
async function askModel(req) {
  const { synced } = await chrome.storage.local.get('synced');
  return askWith(synced?.models || cleanPrefs(undefined), (provider, model) => send('ask', { ...req, provider, model }).then(r => r.text));
}

// ---- Autofill (C6c, C7). Handoffs come from the Proxa app through background.js. ----
const SITES = chrome.runtime.getManifest().optional_host_permissions;   // ['https://*/*'] (C7b)
const until = t => new Date(t).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
const say = html => { $('fill-st').innerHTML = html; };
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const live = all => Object.values(all || {}).filter(r => r?.validUntil > Date.now()).sort((a, b) => b.at - a.at);
const signature = list => list.map(r => `${r.jobId}:${r.at}`).join('|');
async function fills() { return live((await chrome.storage.local.get('fills')).fills); }
let shown = '';

async function renderFills() {
  const list = await fills();
  shown = signature(list);
  if (!list.length) { $('fl').innerHTML = 'No approved resumes waiting. In the Proxa app, approve a resume, then click <b>Autofill</b>.'; return; }
  // What Fill will put in the form is shown before the click: the contact values, the history, the kept answers, and
  // the exact PDF behind View resume.
  const values = r => ['fullName', 'email', 'phone', 'location', 'linkedin', 'github', 'website'].map(k => r.fields?.[k]).filter(Boolean).join(' · ');
  // C18d (review V4): every Profile answer Fill may pick or type is shown here too, not only the contact details.
  const said = v => ({ yes: 'Yes', no: 'No', decline: 'Prefer not to say' })[String(v).toLowerCase()] || v;
  const answers = r => PROFILE_SHOWN.filter(([k]) => r.profile?.[k]).map(([k, t]) => `${t}: ${said(r.profile[k])}`).join(' · ');
  const history = r => [plural(r.profile?.experience?.length || 0, 'role'), plural(r.profile?.education?.length || 0, 'school')].join(', ');
  $('fl').innerHTML = list.map((r, i) => `<div class="job"><b>${esc(r.title)}</b><span class="mut">${esc(r.company)} · Approval valid until ${esc(until(r.validUntil))}</span>
    <span class="mut">Will fill: ${esc(values(r))} · ${esc(history(r))} · <span data-kept="${i}">${esc(plural(Object.keys(r.answers || {}).length, 'kept answer'))}</span></span>
    ${answers(r) ? `<span class="mut">Profile answers it may pick: ${esc(answers(r))}</span>` : ''}
    <div class="row"><button data-fill="${i}">Fill this tab</button><button class="sec" data-draft="${i}">Draft answers</button>${r.formUrl ? `<button class="sec" data-open="${i}">Open form</button>` : ''}<button class="sec" data-view="${i}">View resume</button></div>
    <div class="drafts" id="dr-${i}" aria-live="polite"></div></div>`).join('')
    + '<p class="mut">Fill sets your contact details, work history, education and Profile answers, picks the matching option in questions it recognizes, and attaches the approved resume. It fills only empty fields you can see and never ticks a checkbox; questions that ask about work authorization and sponsorship together are left for you. The site can see a field as soon as it is filled, before you press Submit. Draft answers writes the open questions on the page from your master resume; you read and keep each one. Proxa never submits: check every field, then submit the form yourself.</p>'
    + '<button class="sec" id="fill-clear">Clear all</button>';
  document.querySelectorAll('[data-open]').forEach(b => b.onclick = () => chrome.tabs.create({ url: list[b.dataset.open].formUrl }));
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => {
    const bytes = Uint8Array.from(atob(list[b.dataset.view].pdf.base64), c => c.charCodeAt(0));
    chrome.tabs.create({ url: URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' })) });
  });
  const act = run => run().catch(e => e.confirm ? askOrigin(e.rec, e.confirm, () => act(run)) : say(`<span class="bad">${esc(e.message)}</span>`));
  const withRec = r => e => { e.rec = r; throw e; };
  document.querySelectorAll('[data-fill]').forEach(b => b.onclick = () => { const r = list[b.dataset.fill]; act(() => fillTab(r).catch(withRec(r))); });
  document.querySelectorAll('[data-draft]').forEach(b => b.onclick = () => { const r = list[b.dataset.draft]; act(() => draft(r, $(`dr-${b.dataset.draft}`), b).catch(withRec(r))); });
  $('fill-clear').onclick = async () => { await chrome.storage.local.set({ fills: {} }); say(''); renderFills(); };
}

// The tab Proxa may read or fill for this approval: permission first (Chrome's prompt needs the click), then the form
// check: sameForm when the job has a known form address, else the page must name the company (C7b).
async function target(r) {
  if (!(await chrome.permissions.request({ origins: SITES }))) throw new Error('Proxa needs Chrome\'s permission for https sites before it can read or fill a form. It uses it only when you click Fill or Draft answers.');
  const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  const rec = (await fills()).find(x => x.jobId === r.jobId);
  if (!rec) { renderFills(); throw new Error('That approval expired or was withdrawn. Approve the resume again in Proxa.'); }
  if (!tab?.url?.startsWith('https://')) throw new Error('Open the application form in this window, then try again.');
  const run = async (func, args = []) => (await chrome.scripting.executeScript({ target: { tabId: tab.id }, func, args }))[0]?.result;
  await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['fill.js'] });
  if (rec.formUrl) {
    if (!globalThis.proxaSameForm(tab.url, rec.formUrl)) throw new Error(`This tab is not the application form for ${rec.title} at ${rec.company}. Click Open form, then try again.`);
  } else {
    if (!globalThis.proxaSameCompany(await run(() => globalThis.proxaPage()), rec.company)) {
      throw new Error(`This page does not name ${rec.company}, so Proxa will not put this resume on it. Open ${rec.company}'s application form, then try again.`);
    }
    // A page controls its own title and heading, so the user confirms the site itself, once per approval (C7b).
    const origin = new URL(tab.url).origin;
    if (rec.origin !== origin) throw Object.assign(new Error('Confirm the site first.'), { confirm: origin });
  }
  return { rec, run, host: new URL(tab.url).host, origin: new URL(tab.url).origin };
}
function askOrigin(r, origin, retry) {
  const host = new URL(origin).host;
  say(`<p>Proxa does not know ${esc(r.company)}'s form address. This tab is on <b>${esc(host)}</b>.</p>
    <p>Use it only if this is ${esc(r.company)}'s own application site. Proxa will fill for <b>${esc(r.title)}</b> on this site only.</p>
    <div class="row"><button id="origin-ok">Yes, use ${esc(host)}</button><button class="sec" id="origin-no">Cancel</button></div>`);
  $('origin-ok').onclick = async () => {
    const { fills: all = {} } = await chrome.storage.local.get('fills');
    if (all[r.jobId]) { all[r.jobId].origin = origin; await chrome.storage.local.set({ fills: all }); }
    say(''); retry();
  };
  $('origin-no').onclick = () => say('');
}

// C7e: what was filled, what was left (by label), click-only pickers, and the required fields still empty.
const items = (xs, max = 25) => `<ul class="rep">${xs.slice(0, max).map(x => `<li>${esc(x)}</li>`).join('')}${xs.length > max ? `<li class="mut">and ${xs.length - max} more</li>` : ''}</ul>`;
async function fillTab(r) {
  const { rec, run, host, origin } = await target(r);
  // C18m (review V13): Fill gets the origin that was checked and fills nothing if the tab has moved since.
  const out = (await run((x, o) => globalThis.proxaFill(x, o), [rec, origin])) || { filled: [], left: [], widgets: [], required: 0 };
  if (out.moved) throw new Error('The tab moved to another site before Fill ran, so nothing was filled. Open the form again, then click Fill.');
  const fields = out.filled.filter(f => f.key !== 'resume'), attached = out.filled.some(f => f.key === 'resume');
  say(`<p><b>${fields.length ? `Filled ${plural(fields.length, 'field')}` : 'Filled no fields'}</b>${attached ? ` and attached <b>${esc(rec.pdf.name)}</b>` : '. No empty resume upload was found'}.</p>`
    + (fields.length ? `<details><summary>What Proxa filled</summary>${items(fields.map(f => f.label))}</details>` : '')
    + (out.left.length ? `<p class="sub">Left for you</p>${items(out.left)}` : '')
    + (out.widgets.length ? `<p class="sub">Pickers that need your click</p>${items(out.widgets)}` : '')
    + `<p>${out.required ? `<b>${plural(out.required, 'required field')} still empty.</b> ` : ''}Filled fields are outlined in orange. Check the form, then submit it yourself. On a form with several pages, press Next and click Fill again.</p>`
    + '<p class="sub">After you submit</p><div class="row" id="mark-row"><button class="sec" id="mark-applied">I submitted it: mark as applied</button></div>');
  // C13d: the same Agent session records what was filled.
  const left = [out.required ? `${plural(out.required, 'required field')} still empty` : '', out.left.length ? `${plural(out.left.length, 'field')} left for you` : ''].filter(Boolean).join(', ');
  send('logEvent', { jobId: rec.jobId, sessionId: rec.sessionId, kind: 'fill', text: `Autofill on ${host}: ${fields.length ? `filled ${plural(fields.length, 'field')}` : 'filled no fields'}${attached ? ', attached the approved resume' : ''}${left ? `; ${left}` : ''}` }).catch(() => {});
  // C9c: the user's own statement for the tracker; Proxa never infers it from the page.
  $('mark-applied').onclick = async () => {
    try {
      await send('logEvent', { jobId: rec.jobId, sessionId: rec.sessionId, kind: 'applied', text: 'You marked it as submitted in the extension: Applied' });
      $('mark-row').innerHTML = `<span class="ok">Marked as applied.</span>&nbsp;When you go back to Proxa, ${esc(rec.title)} moves to Applied and its Agent session records the fill and this.`;
    } catch (e) { $('mark-row').innerHTML = `<span class="bad">${esc(e.message)}</span>`; }
  };
}

// ---- Draft answers (C7c): the default model (C13b) drafts from the master, the profile and the job only; each draft is checked. ----
const PROBLEM = { 'new-number': d => `a number not in your master (${d})`, 'new-term': d => `a name or tool not in your master (${d})`, dash: () => 'a dash', 'banned-word': d => `a banned word (${d})`, malformed: () => 'not text' };
const problems = c => c.problems.map(p => (PROBLEM[p.rule] || (() => p.rule))(p.detail)).join('; ');
const SYSTEM = banned => `You draft answers to job application questions for the applicant, in their own voice (first person).
Use only facts in the MASTER RESUME and PROFILE. Never invent employers, titles, tools, skills, numbers, dates or achievements; any number you write must appear in the master exactly.
You may name the company and the job title from JOB. Use the job description only to choose which of the applicant's real facts are relevant; never claim a tool or skill that appears only in the job description.
No dashes of any kind: use commas or periods.${banned ? ` Never use these words: ${banned}.` : ''}
Each answer is 2 to 4 plain sentences, under 110 words. If a question cannot be answered truthfully from these facts, give an empty string for it.
Reply with JSON only, no prose: {"answers": ["...", "..."]}, one string per question, in the order given.`;
const PROFILE_FOR_DRAFT = ['authorized', 'sponsorship', 'relocate', 'availableDate', 'salary'];
const PROFILE_SHOWN = [['authorized', 'Work authorization'], ['sponsorship', 'Sponsorship'], ['relocate', 'Relocation'], ['availableDate', 'Start date'],
  ['salary', 'Salary'], ['degree', 'Degree'], ['gender', 'Gender'], ['hispanic', 'Hispanic or Latino'], ['race', 'Race'], ['veteran', 'Veteran'], ['disability', 'Disability']];

async function draft(r, box, button) {
  button.disabled = true;
  try {
    const { rec, run } = await target(r);
    const questions = ((await run(() => globalThis.proxaQuestions())) || []).slice(0, 12);
    if (!questions.length) { box.innerHTML = '<p class="mut">No open questions on this page. Fill handles the rest.</p>'; return; }
    const key = q => globalThis.proxaQuestionKey(q), kept = rec.answers || {};
    const todo = questions.filter(q => !kept[key(q)]);
    const answers = {};
    if (todo.length) {
      box.innerHTML = `<p class="mut">Drafting ${plural(todo.length, 'answer')}...</p>`;
      const profile = Object.fromEntries(PROFILE_FOR_DRAFT.filter(k => rec.profile?.[k]).map(k => [k, rec.profile[k]]));
      // The model never gets the contact details: no name, email, phone, location or links (as for tailoring, C11a).
      const { name, email, phone, location, links, ...facts } = rec.facts.master;
      const user = `MASTER RESUME:\n${JSON.stringify(facts)}\n\nPROFILE:\n${JSON.stringify(profile)}\n\nJOB:\n${rec.facts.job.title} at ${rec.facts.job.company}\n${rec.facts.job.description.slice(0, 6000)}\n\nQUESTIONS:\n${todo.map((q, i) => `${i + 1}. ${q}`).join('\n')}`;
      const r = await askModel({ system: SYSTEM(rec.bannedWords), user, max_tokens: 3000 });
      let list;
      try { list = JSON.parse(r.text.slice(r.text.indexOf('{'), r.text.lastIndexOf('}') + 1)).answers; } catch { throw new Error(`${label(r.provider)}'s reply could not be read. Click Draft answers again.`); }
      todo.forEach((q, i) => { answers[key(q)] = typeof list?.[i] === 'string' ? list[i].trim() : ''; });
      const n = todo.filter(q => answers[key(q)]).length;
      send('logEvent', { jobId: rec.jobId, sessionId: rec.sessionId, kind: 'draft', text: `${label(r.provider)} drafted ${plural(n, 'answer')} for ${plural(todo.length, 'open question')}${r.fellBack ? ` (backup: ${r.errors.map(e => `${label(e.provider)} failed`).join(', ')})` : ''}. You keep or edit each one.` }).catch(() => {});
    }
    showDrafts(rec, questions, answers, box);
  } finally { button.disabled = false; }
}

function showDrafts(rec, questions, drafted, box) {
  const key = q => globalThis.proxaQuestionKey(q), kept = rec.answers || {};
  // C18c (review V3): the answer may name the job's company and title, but their words are not facts it may claim.
  const check = t => checkAnswer(t, rec.facts.master, { names: [rec.facts.job.company, rec.facts.job.title], bannedWords: rec.bannedWords });
  box.innerHTML = questions.map((q, i) => `<div class="draft"><label for="da-${rec.jobId}-${i}">${esc(q)}</label>
    <textarea id="da-${rec.jobId}-${i}" rows="4" spellcheck="true"></textarea><p class="chk" role="status"></p>
    <label class="keep"><input type="checkbox"> Keep this answer</label></div>`).join('')
    + '<p class="mut">Kept answers are filled when you click Fill. Edit any draft first; text you rewrite is your own.</p>';
  box.querySelectorAll('.draft').forEach((el, i) => {
    const q = questions[i], k = key(q), ta = el.querySelector('textarea'), status = el.querySelector('.chk'), keep = el.querySelector('input');
    const wasKept = typeof kept[k] === 'string';
    const original = wasKept ? kept[k] : drafted[k] || '';
    const flagged = !wasKept && original ? check(original).problems : [];
    const failed = flagged.length > 0;   // a model draft that fails cannot be kept as written
    ta.value = original; keep.checked = wasKept;
    const update = () => {
      // C18n (review V14): a flagged draft stays blocked while it still holds any term or number that was flagged.
      const v = ta.value.trim(), left = failed ? flaggedLeft(flagged, v) : [], edited = v !== original.trim() && !left.length, c = v ? check(v) : null;
      if (!v) status.innerHTML = original ? '<span class="mut">Nothing to fill. Write an answer, or leave this question for the form.</span>'
        : '<span class="mut">The model found nothing in your master that answers this truthfully. Write your own answer, or leave it.</span>';
      else if (c.ok) status.innerHTML = `<span class="ok">${edited || wasKept ? 'Your text passes' : 'Passes'} the truthfulness check</span>`;
      else if (!edited && failed) status.innerHTML = `<span class="bad">Flagged: ${esc(problems(c))}. ${left.length && v !== original.trim() ? `Still holds ${esc(left.join(', '))}: remove ${left.length > 1 ? 'them' : 'it'} before you keep it.` : 'Edit it before you keep it.'}</span>`;
      else status.innerHTML = `<span class="warn">Your text has ${esc(problems(c))}. You may keep it; it is your own.</span>`;
      keep.disabled = !v || (!edited && failed);
      if (keep.disabled && keep.checked) { keep.checked = false; save(); }
    };
    const save = () => keepAnswer(rec.jobId, k, keep.checked ? ta.value.trim() : '');
    ta.oninput = update;
    ta.onchange = () => { if (keep.checked) save(); };
    keep.onchange = save;
    update();
  });
}

async function keepAnswer(jobId, k, text) {
  const { fills: all = {} } = await chrome.storage.local.get('fills');
  const r = all[jobId];
  if (!r) return;
  r.answers = { ...(r.answers || {}) };
  if (text) r.answers[k] = text.slice(0, 4000); else delete r.answers[k];
  await chrome.storage.local.set({ fills: all });
  const i = live(all).findIndex(x => x.jobId === jobId), span = document.querySelector(`[data-kept="${i}"]`);
  if (span) span.textContent = plural(Object.keys(r.answers).length, 'kept answer');
}

// ---- This job (C8): read the posting on this tab, score it against the synced master, send it to Proxa. ----
// Nothing read is stored until Tailor in Proxa (C8a); the score needs no model call (C8b).
let current = null;   // the job last read, in memory only
const WHY = { role: 'its title is not one of your roles', 'excluded word': 'its title has a word you exclude', 'skipped company': 'you skip this company', 'defense employer': 'you skip defense employers', 'outside US': 'it is outside the US' };
const chips = (xs, cls) => `<ul class="chips">${xs.map(x => `<li class="${cls}">${esc(x)}</li>`).join('')}</ul>`;
const syncedSig = s => (s ? JSON.stringify([s.master, s.criteria, s.bannedWords]) : '');
const jobSay = html => { const el = $('job-st'); if (el) el.innerHTML = html; };

async function renderJob() {
  const { synced } = await chrome.storage.local.get('synced');
  const box = $('jb');
  if (!synced?.master) {
    box.innerHTML = '<p>Open the Proxa app and confirm your master resume. The extension can then score any job posting against it, on this computer.</p>';
    return;
  }
  if (!current) {
    box.innerHTML = '<p>Open a job posting in this window, then read it here. Proxa compares it with your master resume: the skills you have, and the ones it asks for that you do not. No model call.</p>'
      + '<div class="row"><button id="job-read">Read this job</button></div><div id="job-st" role="status"></div>';
    $('job-read').onclick = () => readTab($('job-read'));
    return;
  }
  const j = current, f = fit(j, synced.master, synced.criteria || {});
  const where = [j.company, j.location, new URL(j.url).host].filter(Boolean);
  const listed = f.matched.length + f.missing.length;
  box.innerHTML = `<p class="jt">${esc(j.title)}</p><p class="mut">${esc([...new Set(where)].join(' · '))}</p>`
    + (j.from === 'page' ? '<p class="mut guess">This site has no structured job data, so Proxa read the page text. Check the title and company.</p>' : '')
    + (f.score === null
      ? '<div class="fit"><p class="mut">This posting names none of the skills Proxa knows, so there is no overlap score.</p></div>'
      : `<div class="fit"><p class="fit-num"><b>${f.score}%</b><span>skill overlap</span></p>
        <div class="meter" aria-hidden="true"><span style="width:${f.score}%"></span></div>
        <p class="mut">${f.matched.length} of the ${listed} skills this posting names ${f.matched.length === 1 ? 'is' : 'are'} in your master. Not a chance of getting the job.</p></div>`)
    + (f.reason ? `<p class="screen"><span class="warn">Your criteria would skip it: ${esc(WHY[f.reason] || f.reason)}.</span> Proxa saves it as skipped; you can still tailor it there.</p>` : '')
    + (f.flags.length ? `<p class="sub">Notes</p>${chips(f.flags, 'flag')}` : '')
    + (f.matched.length ? `<p class="sub">In your master (${f.matched.length})</p>${chips(f.matched, 'have')}` : '')
    + (f.missing.length ? `<p class="sub">Asked for, not in your master (${f.missing.length})</p>${chips(f.missing, 'gap')}<p class="mut">Gaps are for you to judge. Proxa never adds them to a resume.</p>` : '')
    + '<div class="row"><button id="job-tailor">Tailor in Proxa</button><button class="sec" id="job-read">Read again</button></div><div id="job-st" role="status"></div>';
  $('job-read').onclick = () => readTab($('job-read'));
  $('job-tailor').onclick = () => tailorInProxa($('job-tailor'));
}

async function readTab(button) {
  button.disabled = true;
  try {
    if (!(await chrome.permissions.request({ origins: SITES }))) throw new Error('Proxa needs Chrome\'s permission for https sites to read a posting. It reads a page only when you click Read this job.');
    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    if (!tab?.url?.startsWith('https://')) throw new Error('Open a job posting on an https site in this window, then click Read this job.');
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['job.js'] });
    const snap = (await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => globalThis.proxaSnapshot() }))[0]?.result;
    const job = snap && globalThis.proxaReadJob({ ...snap, url: tab.url });   // the address from Chrome, not from the page
    if (!job) throw new Error('This page does not look like a job posting: it has no title or less than a paragraph of description. Open the posting itself, then try again.');
    current = job;
    await renderJob();
  } catch (e) {
    button.disabled = false;
    jobSay(`<span class="bad">${esc(e.message)}</span>`);
  }
}

async function tailorInProxa(button) {
  button.disabled = true;
  try {
    const { app } = await send('stageJob', { job: current });
    await chrome.tabs.create({ url: `${app}/app/#/inbox` });
    jobSay('<span class="ok">Sent to Proxa.</span> It tailors the resume there and opens the job for your approval.');
  } catch (e) { jobSay(`<span class="bad">${esc(e.message)}</span>`); }
  finally { button.disabled = false; }
}

// Re-render only when the approvals themselves change, not when an answer is kept (that would close the drafts).
chrome.storage.onChanged.addListener((c, area) => {
  if (area !== 'local') return;
  if (c.fills && signature(live(c.fills.newValue)) !== shown) renderFills();
  // The app syncs on every start: re-render (and lose the last status line) only when what scores the job changed.
  if (c.synced && syncedSig(c.synced.newValue) !== syncedSig(c.synced.oldValue)) renderJob();
});
renderFills();
renderJob();
