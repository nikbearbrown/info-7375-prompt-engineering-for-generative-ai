/* ProductLens AI web interface. Plain JavaScript, no build step, no external requests.
   Every value shown comes from the backend's own files through /api; nothing here decides a label,
   a gate outcome or a budget. Added 2026-12-20, after the evaluation (not covered by its results). */
"use strict";

const $app = document.getElementById("app");
const S = { config: null, scenarios: null, poll: null, runTab: "findings", draft: {}, lastErr: {} };
const REPO = "https://github.com/AdityaHasija37/ProductLensAI/blob/main/";

// ------------------------------------------------------------------ utilities
function esc(v) {
  return String(v === null || v === undefined ? "" : v)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
async function api(path, opts = {}) {
  const init = { method: opts.method || "GET", headers: {} };
  if (opts.body !== undefined) { init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(opts.body); }
  let res;
  try { res = await fetch("/api/" + path, init); }
  catch (e) { throw new Error("Cannot reach the ProductLens server. Is `python3 -m productlens_web` still running?"); }
  let data = null;
  try { data = await res.json(); } catch (e) { /* non-JSON */ }
  if (!res.ok) throw new Error((data && data.error) || ("HTTP " + res.status));
  return data;
}
function fmtTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? esc(iso) : d.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}
function clock(iso) {
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}
function money(x) { return "$" + Number(x || 0).toFixed(4); }
function modeBadge(mode) {
  return mode === "live" ? '<span class="badge b-live" title="Outputs came from Claude through the Claude Code CLI">LIVE · model output</span>'
    : '<span class="badge b-mock" title="Deterministic fixtures, not a model">MOCK · not a model output</span>';
}
const STATUS = {
  running: ["Running", "b-info"], paused_gate1: ["Awaiting Gate 1", "b-warn"], paused_gate2: ["Awaiting Gate 2", "b-warn"],
  succeeded: ["Succeeded", "b-ok"], refused_intake: ["Refused at intake", "b-bad"], refused_gate1: ["Refused at Gate 1", "b-bad"],
  refused_gate2: ["Refused at Gate 2", "b-bad"], partial: ["Partial · stopped", "b-bad"], stopped_policy: ["Stopped by policy", "b-bad"],
  failed: ["Failed", "b-bad"],
};
function statusBadge(s) { const [t, c] = STATUS[s] || [s || "unknown", "b-gray"]; return `<span class="badge ${c}">${esc(t)}</span>`; }
function label(status) { return `<span class="badge lab l-${esc(status)}">${esc(status)}</span>`; }
function setTitle(t, right = "") { document.getElementById("page-title").textContent = t; document.getElementById("top-right").innerHTML = right; document.title = t + " · ProductLens AI"; }
function stopPoll() { if (S.poll) { clearTimeout(S.poll); S.poll = null; } }
function errorCard(msg, retry = true) {
  return `<div class="alert a-bad"><b>Something went wrong</b>${esc(msg)}${retry ? ' <a href="">Reload</a>' : ""}</div>`;
}

// ------------------------------------------------------------------ router
async function boot() {
  document.getElementById("menu-btn").onclick = () => {
    const sb = document.getElementById("sidebar"); sb.classList.toggle("open");
    document.getElementById("menu-btn").setAttribute("aria-expanded", sb.classList.contains("open") ? "true" : "false");
  };
  document.querySelectorAll("[data-scroll]").forEach(a => a.onclick = (e) => {
    e.preventDefault(); const t = document.querySelector(a.getAttribute("href")); if (t) t.scrollIntoView({ behavior: "smooth" });
  });
  window.addEventListener("hashchange", route);
  try { S.config = await api("config"); }
  catch (e) { showShell(); $app.innerHTML = errorCard(e.message); return; }
  const m = document.getElementById("server-mode");
  m.textContent = S.config.public ? "PUBLIC DEMO · MOCK ONLY" : (S.config.allow_live ? "LOCAL · MOCK + LIVE" : "LOCAL · MOCK ONLY");
  route();
}
function showShell() { document.getElementById("landing").hidden = true; document.getElementById("shell").hidden = false; }
function showLanding() { document.getElementById("shell").hidden = true; document.getElementById("landing").hidden = false; }
function route() {
  stopPoll();
  const sb = document.getElementById("sidebar"); sb.classList.remove("open");
  const h = location.hash.replace(/^#\/?/, "");
  const parts = h.split("/");
  if (!parts[0]) { showLanding(); document.title = "ProductLens AI · Evidence-checked product research"; window.scrollTo(0, 0); return viewLanding(); }
  showShell();
  const nav = parts[0] === "run" ? "runs" : parts[0];
  document.querySelectorAll("[data-nav]").forEach(a => { const on = a.dataset.nav === nav; a.classList.toggle("active", on); if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  window.scrollTo(0, 0);
  if (parts[0] === "app") return viewDashboard();
  if (parts[0] === "new") return viewNew(parts[1]);
  if (parts[0] === "runs") return viewRuns();
  if (parts[0] === "run" && parts[1]) return viewRun(parts[1], true);
  if (parts[0] === "about") return viewAbout();
  setTitle("Not found");
  $app.innerHTML = `<div class="card empty"><h2>Page not found</h2><p>That address does not match a page in ProductLens.</p><a class="btn primary" href="#/app">Go to the workspace</a></div>`;
}
async function scenarios() { if (!S.scenarios) S.scenarios = await api("scenarios"); return S.scenarios; }

// ------------------------------------------------------------------ landing
async function viewLanding() {
  const box = document.getElementById("l-cases");
  if (box.dataset.loaded) return;
  try {
    const scen = await scenarios();
    box.innerHTML = scen.map(s => `<a class="case" href="#/new/${esc(s.id)}"><span class="sid">${esc(s.id)}</span><b>${esc(s.name)}</b>
      <span>${esc(s.feature)}</span><span class="go">Open in mock mode →</span></a>`).join("");
    box.dataset.loaded = "1";
  } catch (e) { box.innerHTML = `<p class="muted">Scenarios could not be loaded (${esc(e.message)}).</p>`; }
}

// ------------------------------------------------------------------ one-click example
async function startExample(btn) {
  btn.disabled = true; btn.textContent = "Preparing the plan…";
  try {
    const r = await api("runs", { method: "POST", body: { scenario: "S01", mode: "mock", plant: null } });
    if (S.config.public) rememberRun(r.run_id);
    location.hash = "#/run/" + r.run_id;
  } catch (e) {
    btn.disabled = false; btn.textContent = "Try the checkout example";
    btn.insertAdjacentHTML("afterend", `<div class="alert a-bad" style="margin-top:10px"><b>Could not start the example</b>${esc(e.message)}</div>`);
  }
}

// ------------------------------------------------------------------ workspace
async function viewDashboard() {
  setTitle("Workspace", '<a class="btn primary" href="#/new">+ New research</a>');
  $app.innerHTML = '<div class="loading">Loading runs…</div>';
  let runs, scen;
  try { [runs, scen] = await Promise.all([api("runs"), scenarios()]); } catch (e) { $app.innerHTML = errorCard(e.message); return; }
  const waiting = runs.filter(r => r.status === "paused_gate1" || r.status === "paused_gate2");
  const n = s => runs.filter(r => s.includes(r.status)).length;
  const kpi = (lbl, val, sub) => `<div class="card kpi"><div class="label">${lbl}</div><div class="value">${val}</div><div class="sub">${sub}</div></div>`;
  const onboarding = `<div class="card">
      <div class="onboard">
        <div>
          <h2 style="font-size:19px">Start with a guided example</h2>
          <p class="muted">The checkout example asks whether a one-page checkout would raise completed purchases. It runs in mock mode, so it is instant, offline and free. You will:</p>
          <ol><li>review the research plan and its 4 sources, then approve <b>Gate 1</b>;</li>
          <li>watch three agents draft findings and code check each quote;</li>
          <li>review the brief, then approve <b>Gate 2</b> to export it.</li></ol>
        </div>
        <div style="text-align:center">
          <button class="btn primary lg" id="try-example">Try the checkout example</button>
          <p class="small muted" style="margin-top:8px">or <a href="#/new">choose any of the ${scen.length} scenarios</a></p>
        </div>
      </div></div>`;
  $app.innerHTML = `
    ${S.config.public ? '<div class="alert a-mock"><b>Public demo · mock only</b>Runs use deterministic fixtures, never a model. Runs are not listed here; keep the link of any run you start.</div>' : ""}
    ${waiting.length ? `<div class="guide"><span class="gi">!</span><div style="flex:1"><b>${waiting.length} run${waiting.length > 1 ? "s are" : " is"} waiting for your decision</b>
      ${waiting.slice(0, 3).map(r => `<a href="#/run/${esc(r.run_id)}">${esc(r.scenario_id)}${r.name ? " · " + esc(r.name) : ""} · ${r.status === "paused_gate1" ? "Gate 1 (plan)" : "Gate 2 (brief)"}</a>`).join(" &nbsp;·&nbsp; ")}</div></div>` : ""}
    ${runs.length ? "" : onboarding}
    <div class="grid g4">
      ${kpi("Runs", runs.length, S.config.public ? "not listed in the public demo" : "on this machine, web and terminal")}
      ${kpi("Succeeded", n(["succeeded"]), "both gates approved and exported")}
      ${kpi("Waiting for you", waiting.length, "paused at Gate 1 or Gate 2")}
      ${kpi("Stopped or refused", n(["partial", "stopped_policy", "failed", "refused_gate1", "refused_gate2", "refused_intake"]), "nothing exported")}
    </div>
    <div class="grid g2" style="grid-template-columns: 2fr 1fr">
      <div class="card flush">
        <div class="card-head" style="padding:16px 20px 0"><h2>Recent runs</h2>${runs.length ? '<a href="#/runs" class="small">View all</a>' : ""}</div>
        ${runsTable(runs.slice(0, 6))}
      </div>
      <div class="card">
        <h2>Scenarios</h2>
        <p class="muted small">${scen.length} reviewed scenarios with ${scen.reduce((a, s) => a + s.sources.length, 0)} licensed source excerpts.</p>
        ${scen.map(s => `<div class="row" style="padding:7px 0;border-bottom:1px solid var(--border)"><span class="mono" style="color:var(--primary);font-weight:700">${esc(s.id)}</span><span style="flex:1">${esc(s.name)}</span><a class="small" href="#/new/${esc(s.id)}" aria-label="Start ${esc(s.name)}">Start</a></div>`).join("")}
      </div>
    </div>
    ${runs.length ? onboarding : ""}`;
  const t = document.getElementById("try-example"); if (t) t.onclick = () => startExample(t);
  bindRunRows();
}
function runsTable(runs) {
  if (!runs.length) return `<div class="empty">No runs yet. Your research runs will appear here.</div>`;
  return `<table><thead><tr><th>Run</th><th>Scenario</th><th>Mode</th><th>Status</th><th class="hide-sm">Calls</th><th class="hide-sm">Created</th></tr></thead><tbody>
    ${runs.map(r => `<tr class="clickable" data-run="${esc(r.run_id)}"><td class="mono">${esc(r.run_id)}</td>
      <td>${esc(r.scenario_id)}${r.name ? " · " + esc(r.name) : ""} ${r.seeded ? '<span class="badge b-seeded">SEEDED</span>' : ""}</td>
      <td>${r.mode === "live" ? '<span class="badge b-live">LIVE</span>' : '<span class="badge b-mock">MOCK</span>'}</td>
      <td>${statusBadge(r.status)}</td><td class="hide-sm">${esc(r.calls)}</td><td class="hide-sm">${fmtTime(r.created)}</td></tr>`).join("")}
    </tbody></table>`;
}
function bindRunRows() {
  document.querySelectorAll("tr[data-run]").forEach(tr => {
    tr.tabIndex = 0; tr.setAttribute("role", "link");
    tr.onclick = () => { location.hash = "#/run/" + tr.dataset.run; };
    tr.onkeydown = (e) => { if (e.key === "Enter") location.hash = "#/run/" + tr.dataset.run; };
  });
}

async function viewRuns() {
  setTitle("Runs", '<a class="btn primary" href="#/new">+ New research</a>');
  $app.innerHTML = '<div class="loading">Loading runs…</div>';
  let runs;
  try { runs = await api("runs"); } catch (e) { $app.innerHTML = errorCard(e.message); return; }
  $app.innerHTML = `${S.config.public ? '<div class="alert a-mock"><b>Public demo</b>Runs are not listed here. Open a run through the link you were given when you started it.</div>' : ""}
    <div class="card flush">${runsTable(runs)}</div>
    <p class="muted small">Runs started from the terminal appear here too: both use the same <code>runs/</code> folder.</p>`;
  bindRunRows();
}

// ------------------------------------------------------------------ new research
async function viewNew(preselect) {
  setTitle("New research");
  $app.innerHTML = '<div class="loading">Loading scenarios…</div>';
  let scen;
  try { scen = await scenarios(); } catch (e) { $app.innerHTML = errorCard(e.message); return; }
  const d = S.draft;
  if (preselect && scen.find(s => s.id === preselect)) d.sid = preselect;
  d.sid = d.sid || scen[0].id; d.mode = d.mode || "mock"; d.plant = d.plant || "";
  const c = S.config;
  const render = () => {
    const s = scen.find(x => x.id === d.sid);
    $app.innerHTML = `
      <div class="card">
        <div class="card-head"><h2>1 · Choose a research scenario</h2><span class="muted small">${scen.length} reviewed scenarios</span></div>
        <div class="scen-grid">${scen.map(x => `<button class="scen ${x.id === d.sid ? "sel" : ""}" data-sid="${esc(x.id)}">
          <div class="sid">${esc(x.id)}</div><div class="nm">${esc(x.name)}</div><div class="ft">${esc(x.feature)}</div></button>`).join("")}</div>
      </div>
      <div class="card">
        <div class="card-head"><h2>2 · Product, feature and research objective</h2><span class="badge b-gray">Fixed by the scenario</span></div>
        <div class="grid g2">
          <div class="field"><label>Product</label><input type="text" readonly value="${esc(s.name)}"></div>
          <div class="field"><label>Scenario</label><input type="text" readonly value="${esc(s.id)}"></div>
        </div>
        <div class="field"><label>Proposed feature</label><textarea readonly>${esc(s.feature)}</textarea></div>
        <div class="field"><label>Research objective</label><textarea readonly>${esc(s.objective)}</textarea></div>
        <p class="hint muted small">These fields are read-only. The backend researches only the 10 reviewed scenarios, because every source must be
        approved and licence-checked before a run may use it. Custom products need that intake step first; it is on the post-submission roadmap.</p>
      </div>
      <div class="card">
        <div class="card-head"><h2>3 · Research plan preview</h2><span class="muted small">You approve this at Gate 1</span></div>
        <h3>Research questions</h3>
        <ul class="summary-list">${Object.entries(c.questions).map(([k, q]) => `<li><b style="text-transform:capitalize">${esc(k)}:</b> ${esc(q)}</li>`).join("")}</ul>
        <h3 style="margin-top:14px">Approved sources (${s.sources.length}) · research may use only these</h3>
        ${sourcesList(s.sources, null)}
        <p class="muted small" style="margin-top:12px">Out of scope: ${esc(c.exclusions.join("; "))}.<br>
        Budget per run: ${esc(c.limits.max_calls)} model calls · ${esc(c.limits.max_active_seconds)} s active time · $${esc(c.limits.max_cost_usd)} reported cost · ${esc(c.limits.max_revisions_per_section)} revision per section.</p>
      </div>
      <div class="card">
        <h2>4 · Run options</h2>
        <h3>Model</h3>
        <div class="opts">
          <label class="opt ${d.mode === "mock" ? "sel" : ""}"><input type="radio" name="mode" value="mock" ${d.mode === "mock" ? "checked" : ""}><div><b>Mock <span class="badge b-mock">MOCK</span></b><span>Offline deterministic fixtures. No account, no API key, no cost. Not a model output.</span></div></label>
          <label class="opt ${d.mode === "live" ? "sel" : ""} ${c.allow_live ? "" : "disabled"}"><input type="radio" name="mode" value="live" ${d.mode === "live" ? "checked" : ""} ${c.allow_live ? "" : "disabled"}><div><b>Live <span class="badge b-live">LIVE</span></b><span>${c.allow_live ? "Claude through the Claude Code CLI on this machine. Sends data to Anthropic and costs money." : (c.public ? "Not available in the public demo." : "Off. Start the server with --allow-live to enable it locally.")}</span></div></label>
        </div>
        <h3 style="margin-top:16px">Seeded test run</h3>
        <div class="opts">
          ${[["", "Normal run", "No planted error."], ["F3", "Plant F3", "A claim whose number is not in its quote. The code check should downgrade it."], ["F9", "Plant F9", "A real quote and number with a misrepresented meaning. Code checks cannot catch this."]]
            .map(([v, t, h]) => `<label class="opt ${d.plant === v ? "sel" : ""}"><input type="radio" name="plant" value="${v}" ${d.plant === v ? "checked" : ""}><div><b>${t}${v ? ' <span class="badge b-seeded">SEEDED</span>' : ""}</b><span>${h}</span></div></label>`).join("")}
        </div>
        ${d.mode === "live" ? `<div class="alert a-live" style="margin-top:16px"><b>Live mode confirmation (same as the terminal)</b>
          Data sent to Anthropic: ${esc(c.live_data)}.<br>Budget: ${esc(c.limits.max_calls)} calls, ${esc(c.limits.max_active_seconds)} s, $${esc(c.limits.max_cost_usd)} per run.
          <div class="grid g2" style="margin-top:10px"><div class="field"><label>Type yes to confirm</label><input type="text" id="lc-yes" autocomplete="off"></div>
          <div class="field"><label>Your name (recorded)</label><input type="text" id="lc-name" autocomplete="off"></div></div></div>` : ""}
        <div id="start-err"></div>
      </div>
      <div class="sticky-bar">
        <div style="flex:1;min-width:0"><b>${esc(s.id)} · ${esc(s.name)}</b> ${d.mode === "live" ? '<span class="badge b-live">LIVE</span>' : '<span class="badge b-mock">MOCK</span>'}${d.plant ? ` <span class="badge b-seeded">SEEDED ${esc(d.plant)}</span>` : ""}
          <div class="muted small">Next: you review this plan at Gate 1. No model is called before you approve it.</div></div>
        <button class="btn primary lg" id="start">Prepare research plan →</button>
      </div>`;
    $app.querySelectorAll(".scen").forEach(b => b.onclick = () => { d.sid = b.dataset.sid; render(); });
    $app.querySelectorAll("input[name=mode]").forEach(r => r.onchange = () => { d.mode = r.value; render(); });
    $app.querySelectorAll("input[name=plant]").forEach(r => r.onchange = () => { d.plant = r.value; render(); });
    document.getElementById("start").onclick = startRun;
  };
  async function startRun() {
    const btn = document.getElementById("start");
    btn.disabled = true; btn.textContent = "Preparing…";
    const body = { scenario: d.sid, mode: d.mode, plant: d.plant || null };
    if (d.mode === "live") body.live_confirm = { confirm: document.getElementById("lc-yes").value, operator: document.getElementById("lc-name").value };
    try {
      const r = await api("runs", { method: "POST", body });
      if (S.config.public) rememberRun(r.run_id);
      location.hash = "#/run/" + r.run_id;
    } catch (e) {
      document.getElementById("start-err").innerHTML = `<div class="alert a-bad" style="margin-top:14px"><b>Run not started</b>${esc(e.message)}</div>`;
      btn.disabled = false; btn.textContent = "Prepare research plan →";
    }
  }
  render();
}
function rememberRun(id) { try { const k = "pl-runs"; const a = JSON.parse(sessionStorage.getItem(k) || "[]"); a.unshift(id); sessionStorage.setItem(k, JSON.stringify(a.slice(0, 20))); } catch (e) { /* ignore */ } }

function sourcesList(sources, readBy) {
  if (!sources || !sources.length) return '<p class="muted">No sources.</p>';
  return sources.map(s => {
    const rb = readBy ? (readBy[s.id] || []) : null;
    const readTag = rb === null ? "" : (rb.length ? `<span class="badge b-ok">read by ${esc(rb.join(", "))}</span>` : '<span class="badge b-warn" title="Approved but no agent requested it">not read</span>');
    return `<details><summary><span class="mono" style="font-weight:700;color:var(--primary)">${esc(s.id)}</span>
      <span style="flex:1">${esc(s.publisher)}: ${esc(s.title)}</span>${s.type ? `<span class="badge b-gray hide-sm">${esc(s.type)}</span>` : ""}${readTag}</summary>
      <div class="body">
        <blockquote>“${esc(s.excerpt)}”</blockquote>
        <dl class="kv small">
          <dt>Link</dt><dd><a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.url)}</a></dd>
          <dt>Accessed</dt><dd>${esc(s.accessed)}${s.published ? " · published " + esc(s.published) : ""}</dd>
          ${s.caveat ? `<dt>Caveat</dt><dd>${esc(s.caveat)}</dd>` : ""}
          ${s.license ? `<dt>Licence</dt><dd>${esc(s.license)}</dd>` : ""}
          ${s.attribution ? `<dt>Credit</dt><dd>${esc(s.attribution)}</dd>` : ""}
        </dl>
      </div></details>`;
  }).join("");
}

// ------------------------------------------------------------------ run page
async function viewRun(id, first) {
  if (first) { setTitle("Run " + id); $app.innerHTML = '<div class="loading">Loading run…</div>'; }
  let v;
  try { v = await api("runs/" + encodeURIComponent(id)); }
  catch (e) { if (first) $app.innerHTML = errorCard(e.message); else schedule(id, 2000); return; }
  if (location.hash !== "#/run/" + id) return;
  const st = v.state;
  const scen = (await scenarios()).find(s => s.id === st.scenario_id) || { name: "?", sources: [] };
  v.scen = scen;
  const lastTs = v.events.length ? new Date(v.events[v.events.length - 1].ts).getTime() : 0;
  v.stale = st.status === "running" && !(v.job && v.job.running) && (Date.now() - lastTs > 10 * 60 * 1000);
  const working = (v.job && v.job.running) || (st.status === "running" && !v.stale);
  const keep = captureForm();
  setTitle(`${st.scenario_id} · ${scen.name}`, modeBadge(st.mode) + (st.plant ? ` <span class="badge b-seeded">SEEDED ${esc(st.plant)}</span>` : ""));
  $app.innerHTML = `
    ${st.mode === "mock" ? '<div class="alert a-mock"><b>MOCK run · not a model output</b>Findings come from deterministic fixtures that demonstrate the workflow. They are not research.</div>'
      : '<div class="alert a-live"><b>LIVE run · model output</b>Findings were drafted by Claude (' + esc(st.model) + ') through the Claude Code CLI, then checked by code.</div>'}
    ${st.plant ? `<div class="alert a-seeded"><b>SEEDED run · contains a deliberately planted error (${esc(st.plant)})</b>${st.planted ? "Planted claim: " + esc(st.planted.claim_id) + "." : "The error is inserted into the risk section."} Never use this brief as research.</div>` : ""}
    <div class="card">
      <div class="run-head">
        <div style="flex:1;min-width:240px">
          <h2>${esc(scen.name)}</h2>
          <div class="muted small">Run <span class="mono">${esc(v.run_id)}</span> · created ${fmtTime(st.created)} · model <span class="mono">${esc(st.model)}</span></div>
        </div>
        <div>${statusBadge(st.status)}</div>
      </div>
      <div style="margin-top:16px">${stepper(v, working)}</div>
      ${nextStep(v, working)}
    </div>
    <div id="action">${actionArea(v, working)}</div>
    ${tabsArea(v)}`;
  restoreForm(keep);
  bindRun(v);
  if (working) schedule(id, 700);
}
function nextStep(v, working) {
  const st = v.state;
  if (v.stale) return "";
  const t = working ? ["Working", "The agents are reading the approved sources and drafting findings; code checks each draft as it arrives. Nothing is needed from you, and this page updates itself."]
    : (st.status.startsWith("paused") && st.mode === "live" && !S.config.allow_live) ? ["Read-only", "This live run is waiting at a gate. This mock-only server shows it but cannot record a decision on it."]
    : st.status === "paused_gate1" ? ["Your decision", "Review the plan below: the questions, the sources the agents may read, and the budget. No model has been called yet."]
    : st.status === "paused_gate2" ? ["Your decision", "Review the brief below. Code has verified quotes and numbers; only you can judge whether each claim reads its quote fairly and whether the brief is good enough to share."]
    : st.status === "succeeded" ? ["Done", "The approved brief is exported. Use it as input to your build decision; the decision itself stays with you."]
    : st.status.startsWith("refused") ? ["Stopped", "This run was refused, so nothing was exported. Start a new run to try again."]
    : ["Stopped early", "The run could not produce a complete brief within its limits. Partial findings are kept for review but are not approved."];
  return `<div class="guide ${working || st.status === "succeeded" ? "info" : ""}" style="margin:16px 0 0"><span class="gi">${working ? "…" : st.status.startsWith("paused") ? "!" : st.status === "succeeded" ? "✓" : "i"}</span><div><b>${t[0]}</b>${t[1]}</div></div>`;
}
function schedule(id, ms) { stopPoll(); S.poll = setTimeout(() => viewRun(id, false), ms); }

function stepper(v, working) {
  const st = v.state, done = new Set(st.steps_done || []);
  const g2ok = st.steps_done.includes("export") || (v.gates.gate2 && v.gates.gate2.decision === "approve");
  const items = [
    ["intake", "Plan & sources"], ["gate1", "Gate 1", true], ["agent:market", "Market agent"], ["agent:customer", "Customer agent"],
    ["agent:risk", "Risk agent"], ["evaluate", "Evaluator"], ["revise", "Revision"], ["assemble", "Checks & brief"], ["gate2", "Gate 2", true], ["export", "Export"],
  ];
  const stopped = v.stale || ["refused_gate1", "refused_gate2", "refused_intake", "partial", "stopped_policy", "failed"].includes(st.status);
  let currentSet = false;
  return '<div class="stepper">' + items.map(([k, lbl, gate], i) => {
    let cls = "";
    const isDone = k === "gate2" ? g2ok : done.has(k);
    if (isDone) cls = "done";
    else if (!currentSet) {
      currentSet = true;
      if (stopped) cls = "stopped";
      else if (working) cls = "current working";
      else cls = "current";
    }
    return `<div class="step ${cls} ${gate ? "is-gate" : ""}"><div class="dot">${isDone ? "✓" : (cls === "stopped" ? "!" : i + 1)}</div><div class="lbl">${esc(lbl)}</div></div>`;
  }).join("") + "</div>";
}

function actionArea(v, working) {
  const st = v.state;
  let out = "";
  const res = v.job && !v.job.running && v.job.result;
  if (res && res.rc !== 0 && st.status.startsWith("paused") && S.lastErr[v.run_id] !== false) {
    out += `<div class="alert a-bad" role="alert"><b>The backend did not accept that decision</b>${esc((res.stderr || res.stdout || "").replace(/^error:\s*/, ""))}</div>`;
  }
  if (working) {
    const last = v.events.slice(-1)[0];
    const calls = st.budget.usage.calls, lim = st.budget.limits.max_calls;
    return out + `<div class="card"><div class="progress-card"><div class="spinner"></div><div style="flex:1">
      <b>Working${v.job ? " · " + esc(v.job.action) : ""}</b>
      <div class="muted small">${last ? esc(describeEvent(last)) : "starting…"} · ${calls}/${lim} model calls used</div>
      ${!v.job ? '<div class="muted small">This run is being driven by another process (for example a terminal). The page refreshes as it changes.</div>' : ""}
      </div></div></div>`;
  }
  if (v.stale) {
    return out + `<div class="card" style="border-color:#fedf89"><div class="row"><span class="ic warn" style="width:28px;height:28px">!</span><div style="flex:1"><h2 style="margin:0">Interrupted run</h2>
      <div class="muted">Marked running, but nothing has happened since ${fmtTime(v.events.length ? v.events[v.events.length - 1].ts : st.created)}. It was probably stopped mid-run (for example with Ctrl+C). The backend does not resume such runs; this is a documented limitation.</div></div></div></div>`;
  }
  if ((st.status === "paused_gate1" || st.status === "paused_gate2") && st.mode === "live" && !S.config.allow_live) {
    return out + `<div class="alert a-live"><b>Live run · decisions disabled on this server</b>This run was started in live mode. This server is mock-only, so its gates are shown read-only and nothing here can change it. To decide, use the terminal, or start the web server locally with --allow-live.</div>` + gatePanel(v, true);
  }
  if (st.status === "paused_gate1" || st.status === "paused_gate2") return out + gatePanel(v);
  if (st.status === "succeeded") {
    const vr = v.verify;
    return out + `<div class="card" style="border-color:#abefc6">
      <div class="row"><span class="ic ok" style="width:28px;height:28px;font-size:14px">✓</span><div style="flex:1"><h2 style="margin:0">Brief approved and exported</h2>
      <div class="muted small">${esc(st.stop_reason || "Both gates approved.")}</div></div>
      ${v.exports.includes("brief.html") ? `<a class="btn primary" href="/api/runs/${esc(v.run_id)}/export/brief.html" target="_blank" rel="noopener">Open HTML brief</a>` : ""}
      ${v.exports.includes("brief.md") ? `<a class="btn" href="/api/runs/${esc(v.run_id)}/export/brief.md">Download Markdown</a>` : ""}</div>
      ${vr ? `<div class="alert ${vr.ok ? "a-ok" : "a-bad"}" style="margin:14px 0 0"><b>Export verification (python3 -m productlens verify)</b>${esc(vr.output)}</div>` : ""}
    </div>`;
  }
  if (st.status.startsWith("refused")) {
    return out + `<div class="card" style="border-color:#fecdca"><div class="row"><span class="ic bad" style="width:28px;height:28px">✕</span><div><h2 style="margin:0">Run refused</h2>
      <div class="muted">${esc(st.stop_reason)}</div></div></div><p class="muted small" style="margin-top:10px">Nothing was exported. A refused run cannot be resumed; start a new run to try again.</p></div>`;
  }
  if (["partial", "stopped_policy", "failed"].includes(st.status)) {
    return out + `<div class="card" style="border-color:#fecdca"><div class="row"><span class="ic bad" style="width:28px;height:28px">!</span><div style="flex:1"><h2 style="margin:0">${esc(STATUS[st.status][0])}</h2>
      <div class="muted">${esc(st.stop_reason)}</div></div></div>
      ${v.partial ? `<h3 style="margin-top:14px">Partial findings · NOT APPROVED</h3><p class="muted small">Kept in runs/ only. Never exported, never a final brief.</p><div class="md-pre">${esc(v.partial)}</div>` : ""}</div>`;
  }
  return out;
}

function gatePanel(v, readOnly) {
  const st = v.state, gs = v.gate_screen;
  if (!gs) return errorCard("The gate screen file is missing for this run, so no decision can be bound to it.", false);
  const g = gs.gate;
  const content = g === 1 ? gate1Readable(v) : gate2Readable(v);
  const openIssues = (st.issues || []).filter(i => ["critical", "major", "minor"].includes(i.severity));
  const blocked = g === 2 && ((st.issues || []).some(i => i.severity === "critical") || (st.incomplete || []).length > 0);
  const live = st.mode === "live";
  const u = st.budget.usage, l = st.budget.limits;
  return `<div class="gate ${g === 2 ? "g2" : ""}">
    <div class="gate-band"><div><div class="gnum">GATE ${g} OF 2 · HUMAN DECISION</div><h2>${g === 1 ? "Approve the research plan" : "Approve the final brief"}</h2></div>
      <span class="req">${readOnly ? "Read-only" : "Waiting for you"}</span></div>
    <div class="gate-body">
      <p class="muted">${g === 1 ? "Approving lets the three agents read only the sources listed here, within the budget shown."
        : "Approving writes this brief to the out/ folder on this machine. It does not publish, share or act on it."}</p>
      <div class="guide info" style="margin:0 0 16px"><span class="gi">✓</span><div style="flex:1"><b>Before you decide, ask yourself</b><ul class="checklist">${(g === 1 ? [
          "Do these sources fit the question you need answered? Open each one and read its caveat.",
          "Is anything important missing? Agents cannot look beyond this list.",
          "Is the budget acceptable?" + (st.mode === "mock" ? " Mock runs cost nothing." : ""),
        ] : [
          "Open a few \"supported\" claims and read the quote. Does the claim say what the quote says? Code cannot check meaning.",
          "Are the top risks the ones you would actually worry about?",
          "Is the first experiment specific enough to run: a clear metric, threshold and decision rule?",
          "Are you accepting any downgraded claim or open finding? If so, say why in the reason.",
        ]).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div></div>
      ${content}
      <details style="margin-top:14px"><summary><b>Exact gate text</b><span class="muted small">the text the hash covers, identical to the terminal gate screen</span></summary>
        <div class="body" style="padding-left:14px"><pre class="gate-text">${esc(gs.text)}</pre></div></details>
      <div style="margin-top:14px"><div class="small muted" style="margin-bottom:4px">sha256 of what you are reviewing</div><div class="hash" id="seen-hash">${esc(gs.sha256)}</div>
      <div class="small muted" style="margin-top:4px">Your decision is recorded against this hash. If the plan or brief changed since this page loaded, the backend refuses the decision and asks you to review again.</div></div>
    </div>
    ${readOnly ? "" : `<form class="decide" id="gate-form" data-gate="${g}" autocomplete="off">
      <div class="dec-opts">
        <label class="dec approve ${blocked ? "disabled" : ""}"><input type="radio" name="decision" value="approve" ${blocked ? "disabled" : ""}><b>Approve</b><span>${g === 1 ? "Start research with these sources" : "Export this brief"}</span></label>
        <label class="dec refuse"><input type="radio" name="decision" value="refuse"><b>Refuse</b><span>Stop the run. A reason is required.</span></label>
        <label class="dec defer"><input type="radio" name="decision" value="defer"><b>Defer</b><span>Pause the run and decide later.</span></label>
      </div>
      ${blocked ? '<div class="alert a-bad"><b>Approval is not available</b>There is an unresolved critical issue or an incomplete section.</div>' : ""}
      <div class="grid g2">
        <div class="field"><label for="g-op">Your name (recorded with this decision)</label><input type="text" id="g-op" name="operator" required>
          ${S.config.public ? '<span class="hint">Public demo: any name will do, and anyone with this run\'s link can see it. Do not enter personal information.</span>' : ""}</div>
        <div class="field"><label for="g-reason">Reason <span class="muted" id="reason-need">(optional)</span></label><textarea id="g-reason" name="reason" rows="2"></textarea>
          <span class="hint">${g === 2 && openIssues.length ? "Required to refuse, or to approve with the open evaluator findings listed above." : "Required to refuse."}</span></div>
      </div>
      ${live ? `<div class="alert a-live" id="live-box" style="display:none"><b>Live mode: confirm the remaining budget (same as the terminal)</b>
        Data sent to Anthropic: ${esc(S.config.live_data || "")}.<br>Remaining: ${l.max_calls - u.calls} calls, ${Math.round(l.max_active_seconds - u.active_seconds)} s, ${money(l.max_cost_usd - u.cost_usd)}.
        <div class="grid g2" style="margin-top:10px"><div class="field"><label>Type yes to confirm</label><input type="text" id="g-lc-yes"></div>
        <div class="field"><label>Your name (recorded)</label><input type="text" id="g-lc-name"></div></div></div>` : ""}
      <div class="row"><button class="btn primary" type="submit" id="g-submit" disabled>Choose a decision</button><span class="muted small">The typed name is local accountability, not authentication.</span></div>
    </form>`}
  </div>`;
}

function gate1Readable(v) {
  const s = v.scen, c = S.config, l = v.state.budget.limits;
  return `<div class="grid g2">
      <dl class="kv"><dt>Scenario</dt><dd>${esc(v.state.scenario_id)} · ${esc(s.name)}</dd><dt>Feature</dt><dd>${esc(s.feature)}</dd><dt>Objective</dt><dd>${esc(s.objective)}</dd>
      <dt>Mode</dt><dd>${modeBadge(v.state.mode)}</dd></dl>
      <div><h3>Research questions</h3><ul class="summary-list">${Object.entries(c.questions).map(([k, q]) => `<li><b style="text-transform:capitalize">${esc(k)}:</b> ${esc(q)}</li>`).join("")}</ul></div>
    </div>
    <h3 style="margin-top:14px">Sources (${s.sources.length}) · research may use only these</h3>${sourcesList(s.sources, null)}
    <div class="grid g3" style="margin-top:14px">
      <div class="card kpi" style="margin:0"><div class="label">Model calls</div><div class="value">${esc(l.max_calls)}</div><div class="sub">maximum for this run</div></div>
      <div class="card kpi" style="margin:0"><div class="label">Active time</div><div class="value">${esc(l.max_active_seconds)} s</div><div class="sub">maximum</div></div>
      <div class="card kpi" style="margin:0"><div class="label">Reported cost</div><div class="value">$${esc(l.max_cost_usd)}</div><div class="sub">${v.state.mode === "mock" ? "mock runs cost $0" : "maximum"}</div></div>
    </div>
    <p class="muted small" style="margin-top:10px">Out of scope: ${esc(c.exclusions.join("; "))}.</p>`;
}

function gate2Readable(v) {
  const st = v.state;
  const dg = Object.values(st.downgrades || {}).flat();
  const open = (st.issues || []).filter(i => ["critical", "major", "minor"].includes(i.severity));
  return `${briefBlock(st, v, true)}
    <div class="grid g3" style="margin-top:14px">
      <div class="card" style="margin:0"><h3>Downgraded by code checks</h3>${dg.length ? dg.map(d => `<div class="check-row"><span class="ic bad">↓</span><div><b class="mono">${esc(d.claim_id)}</b><div class="small">${esc(d.flags.join(", "))}</div></div></div>`).join("") : '<p class="muted small">None</p>'}</div>
      <div class="card" style="margin:0"><h3>Unresolved evaluator findings</h3>${open.length ? open.map(issueRow).join("") : '<p class="muted small">None</p>'}</div>
      <div class="card" style="margin:0"><h3>Incomplete sections</h3><p class="${(st.incomplete || []).length ? "" : "muted"} small">${esc((st.incomplete || []).join(", ") || "None")}</p>
        <h3 style="margin-top:10px">Budget used</h3><p class="small">${st.budget.usage.calls} calls · ${Math.round(st.budget.usage.active_seconds)} s · ${money(st.budget.usage.cost_usd)}</p></div>
    </div>`;
}
function issueRow(i) {
  const cls = i.severity === "critical" ? "bad" : (i.severity === "major" ? "warn" : "gray");
  return `<div class="check-row"><span class="ic ${cls}">${i.severity === "critical" ? "!" : "•"}</span><div><span class="badge ${cls === "bad" ? "b-bad" : cls === "warn" ? "b-warn" : "b-gray"}">${esc(i.severity)}</span>
    <b class="mono">${esc(i.target_id)}</b> <span class="muted small">${esc(i.kind || "")}${i.source ? " · " + esc(i.source) : ""}</span><div class="small">${esc(i.reason)}</div>
    ${i.correction ? `<div class="small muted">Suggested: ${esc(i.correction)}</div>` : ""}</div></div>`;
}

function bindRun(v) {
  document.querySelectorAll(".tab").forEach(t => t.onclick = () => { S.runTab = t.dataset.tab; document.querySelectorAll(".tab").forEach(x => x.classList.toggle("active", x === t)); document.querySelectorAll(".tabpane").forEach(p => p.hidden = p.dataset.tab !== S.runTab); });
  const f = document.getElementById("gate-form");
  if (!f) return;
  const g = Number(f.dataset.gate), st = v.state;
  const openIssues = (st.issues || []).filter(i => ["critical", "major", "minor"].includes(i.severity));
  const submit = document.getElementById("g-submit");
  const sync = () => {
    const dec = (f.querySelector("input[name=decision]:checked") || {}).value;
    f.querySelectorAll(".dec").forEach(l => l.classList.toggle("sel", l.querySelector("input").checked));
    const needReason = dec === "refuse" || (dec === "approve" && g === 2 && openIssues.length > 0);
    document.getElementById("reason-need").textContent = needReason ? "(required)" : "(optional)";
    const lb = document.getElementById("live-box"); if (lb) lb.style.display = dec === "approve" ? "" : "none";
    submit.disabled = !dec;
    submit.className = "btn " + (dec === "refuse" ? "danger" : "primary");
    submit.textContent = !dec ? "Choose a decision" : dec === "approve" ? (g === 1 ? "Approve plan and start research" : "Approve and export brief")
      : dec === "refuse" ? "Refuse and stop the run" : "Defer and pause";
  };
  f.querySelectorAll("input[name=decision]").forEach(r => r.onchange = sync);
  sync();
  f.onsubmit = async (e) => {
    e.preventDefault();
    const dec = (f.querySelector("input[name=decision]:checked") || {}).value;
    f.querySelectorAll(".form-hint").forEach(x => x.remove());
    const hint = (el, msg) => { el.insertAdjacentHTML("afterend", `<span class="form-hint" role="alert">${esc(msg)}</span>`); el.focus(); };
    if (!document.getElementById("g-op").value.trim()) return hint(document.getElementById("g-op"), "Type your name. It is recorded with the decision.");
    const needReason = dec === "refuse" || (dec === "approve" && g === 2 && openIssues.length > 0);
    if (needReason && !document.getElementById("g-reason").value.trim())
      return hint(document.getElementById("g-reason"), dec === "refuse" ? "Say why you are refusing." : "Say why you accept the open findings.");
    const body = { gate: g, decision: dec, operator: document.getElementById("g-op").value, reason: document.getElementById("g-reason").value,
                   seen: document.getElementById("seen-hash").textContent.trim() };
    if (st.mode === "live" && dec === "approve") body.live_confirm = { confirm: (document.getElementById("g-lc-yes") || {}).value, operator: (document.getElementById("g-lc-name") || {}).value };
    submit.disabled = true; submit.textContent = "Recording…";
    try {
      await api(`runs/${encodeURIComponent(v.run_id)}/gate`, { method: "POST", body });
      S.lastErr[v.run_id] = true;
      if (dec === "approve") S.runTab = g === 1 ? "activity" : "findings";
      schedule(v.run_id, 300);
    } catch (err) {
      const box = document.createElement("div");
      box.className = "alert a-bad"; box.innerHTML = `<b>Decision not recorded</b>${esc(err.message)}`;
      f.prepend(box); sync();
    }
  };
}
function captureForm() {
  const f = document.getElementById("gate-form");
  if (!f) return null;
  return { op: (document.getElementById("g-op") || {}).value, reason: (document.getElementById("g-reason") || {}).value };
}
function restoreForm(k) {
  if (!k) return;
  const op = document.getElementById("g-op"), r = document.getElementById("g-reason");
  if (op && k.op) op.value = k.op; if (r && k.reason) r.value = k.reason;
}

// ------------------------------------------------------------------ tabs
function tabsArea(v) {
  const st = v.state;
  const nClaims = Object.values(st.sections || {}).reduce((a, s) => a + (s.claims || []).length, 0);
  const issuesAll = st.issues_history || [];
  const tabs = [["findings", "Findings", nClaims], ["sources", "Sources", v.scen.sources.length], ["checks", "Checks & review", issuesAll.length + Object.values(st.downgrades || {}).flat().length],
                ["metrics", "Metrics", (st.calls || []).length], ["activity", "Activity", v.events.length], ["gates", "Approvals", (v.gate_history || []).length]];
  if (!tabs.find(t => t[0] === S.runTab)) S.runTab = "findings";
  return `<div class="card">
    <div class="tabs">${tabs.map(([k, t, n]) => `<button class="tab ${S.runTab === k ? "active" : ""}" data-tab="${k}">${t}<span class="count">${n}</span></button>`).join("")}</div>
    <div class="tabpane" data-tab="findings" ${S.runTab === "findings" ? "" : "hidden"}>${findingsTab(v)}</div>
    <div class="tabpane" data-tab="sources" ${S.runTab === "sources" ? "" : "hidden"}>${sourcesTab(v)}</div>
    <div class="tabpane" data-tab="checks" ${S.runTab === "checks" ? "" : "hidden"}>${checksTab(v)}</div>
    <div class="tabpane" data-tab="metrics" ${S.runTab === "metrics" ? "" : "hidden"}>${metricsTab(v)}</div>
    <div class="tabpane" data-tab="activity" ${S.runTab === "activity" ? "" : "hidden"}>${activityTab(v)}</div>
    <div class="tabpane" data-tab="gates" ${S.runTab === "gates" ? "" : "hidden"}>${gatesTab(v)}</div>
  </div>`;
}

function findingsTab(v) {
  const st = v.state;
  if (!st.sections || !Object.keys(st.sections).length) {
    return `<div class="empty">${st.status === "paused_gate1" ? "Findings appear after you approve Gate 1 and the agents run." : "No findings were drafted in this run."}</div>`;
  }
  return briefBlock(st, v, false);
}

function briefBlock(st, v, compact) {
  const b = st.brief;
  const sections = (b && b.sections) || st.sections || {};
  const srcById = {}; ((b && b.sources) || v.scen.sources).forEach(s => { srcById[s.id] = s; });
  const dgFlags = {}; Object.values(st.downgrades || {}).flat().forEach(d => { dgFlags[d.claim_id] = d.flags; });
  let html = "";
  if (!b) html += '<div class="alert a-info"><b>Draft sections</b>The brief has not been assembled yet, so these are the checked drafts so far.</div>';
  html += `<div class="legend" aria-label="Evidence labels"><span>${label("supported")} quote found in an approved source; its numbers match (checked by code)</span>
    <span>${label("hypothesis")} inference or assumption, not verified</span><span>${label("disputed")} sources disagree</span><span>${label("insufficient")} not enough evidence</span>
    <span><span class="badge lab l-unknown">unknown</span> a gap the agent named</span></div>`;
  if (b) html += snapshot(sections);
  if (b && b.summary) {
    html += `<div class="card" style="background:var(--surface-2);box-shadow:none"><h3>Summary</h3><ul class="summary-list">${b.summary.map(s => `<li>${esc(s)}</li>`).join("")}</ul>
      ${typeof b.grounding === "number" ? `<p class="small muted" style="margin-top:6px">Grounding score (share of supported claims with a verified quote): <b>${Math.round(b.grounding * 100)}%</b></p>` : ""}</div>`;
  }
  for (const name of ["market", "customer", "risk"]) {
    const sec = sections[name];
    html += `<div class="sec-title"><h3>${name} findings</h3>${sec ? `<span class="badge b-gray">${(sec.claims || []).length} claims</span>` : '<span class="badge b-bad">missing</span>'}
      ${(st.revisions || {})[name] ? `<span class="badge b-info">revised ${st.revisions[name]}×</span>` : ""}</div>`;
    if (!sec) continue;
    for (const c of sec.claims || []) html += claimCard(c, srcById, dgFlags[c.id], compact);
    for (const u of sec.unknowns || []) html += `<div class="claim"><div class="claim-top"><span class="badge lab l-unknown">unknown</span><div class="txt">${esc(u)}</div></div></div>`;
  }
  const risk = sections.risk || {};
  const risks = (risk.risks || []).slice().sort((a, b2) => (b2.likelihood * b2.impact - a.likelihood * a.impact) || (b2.impact - a.impact) || a.id.localeCompare(b2.id));
  if (risks.length) {
    html += `<div class="sec-title"><h3>Risk assessment</h3><span class="muted small">score = likelihood × impact (1–5 each); a judgement, not a probability</span></div>
      <div class="card flush" style="box-shadow:none"><table><thead><tr><th>Score</th><th>Risk</th><th class="hide-sm">Early signal</th><th class="hide-sm">Mitigation</th></tr></thead><tbody>
      ${risks.map(r => { const sc = r.likelihood * r.impact; return `<tr><td><span class="score ${sc >= 12 ? "s-hi" : sc >= 6 ? "s-md" : "s-lo"}">${sc}</span><div class="small muted">L${esc(r.likelihood)} × I${esc(r.impact)}</div></td>
        <td><b class="mono">${esc(r.id)}</b> ${esc(r.scenario)}${r.rationale ? `<div class="small muted">${esc(r.rationale)}</div>` : ""}${(r.claim_ids || []).length ? `<div class="small muted">claims: ${esc(r.claim_ids.join(", "))}</div>` : ""}</td>
        <td class="hide-sm small">${esc(r.early_signal)}</td><td class="hide-sm small">${esc(r.mitigation)}</td></tr>`; }).join("")}</tbody></table></div>`;
  }
  if ((risk.experiments || []).length) {
    html += `<div class="sec-title"><h3>Experiment recommendations</h3></div>` + risk.experiments.map(e => `<div class="exp"><b class="mono">${esc(e.id)}</b> <b>${esc(e.hypothesis)}</b>
      <dl class="kv" style="margin-top:8px"><dt>Method</dt><dd>${esc(e.method)}</dd><dt>Cohort</dt><dd>${esc(e.cohort)}</dd><dt>Metric</dt><dd>${esc(e.metric)}</dd>
      <dt>Threshold</dt><dd>${esc(e.threshold)}</dd><dt>Decision rule</dt><dd>${esc(e.decision_rule)}</dd>${(e.risk_ids || []).length ? `<dt>Tests risks</dt><dd>${esc(e.risk_ids.join(", "))}</dd>` : ""}</dl></div>`).join("");
  }
  html += '<p class="muted small" style="margin-top:12px">This brief supports a decision; it does not make one. The build/no-build decision stays with the PM.</p>';
  return html;
}

function snapshot(sections) {
  const claims = Object.values(sections).flatMap(x => x.claims || []);
  const ver = claims.filter(c => c.status === "supported" && c.verified).length;
  const risk = sections.risk || {};
  const top = (risk.risks || []).slice().sort((a, b) => (b.likelihood * b.impact - a.likelihood * a.impact) || (b.impact - a.impact))[0];
  const exp = (risk.experiments || [])[0];
  return `<div class="snap">
    <div><div class="k">Evidence strength</div><div class="v">${ver} of ${claims.length} findings backed by a verified quote</div><div class="small muted">the rest are hypotheses, disputed, insufficient or unknown</div></div>
    <div><div class="k">Top risk</div><div class="v">${top ? esc(top.scenario) : "None listed"}</div>${top ? `<div class="small muted">${esc(top.id)} · score ${top.likelihood * top.impact} of 25</div>` : ""}</div>
    <div><div class="k">Test first</div><div class="v">${exp ? esc(exp.hypothesis) : "No experiment"}</div>${exp ? `<div class="small muted">${esc(exp.metric)} · ${esc(exp.threshold)}</div>` : ""}</div>
  </div>`;
}
function claimCard(c, srcById, dgFlags, compact) {
  const s = srcById[c.source_id] || {};
  const flags = c.flags || dgFlags || [];
  const changed = c.proposed_status && c.proposed_status !== c.status;
  return `<div class="claim"><div class="claim-top">${label(c.status)}<span class="cid">${esc(c.id)}</span><div class="txt">${esc(c.text)}</div></div>
    ${(flags.length || changed) ? `<div class="flags">${changed ? `<span class="badge b-bad" title="The agent proposed one label; code assigned another">code changed label: ${esc(c.proposed_status)} → ${esc(c.status)}</span>` : ""}
      ${flags.map(f => `<span class="badge b-warn">${esc(f)}</span>`).join("")}</div>` : ""}
    ${c.source_id && c.quote ? `<details style="margin-top:8px"><summary><span class="small"><b>${esc(c.source_id)}</b> · ${esc(s.publisher || "source")}</span>
      ${c.verified ? '<span class="badge b-ok">quote verified by code</span>' : '<span class="badge b-gray">not verified</span>'}</summary>
      <div class="body"><blockquote>“${esc(c.quote)}”</blockquote>${s.url ? `<a class="small" href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.title || s.url)}</a>` : ""}
      ${s.caveat ? `<div class="small muted">Caveat: ${esc(s.caveat)}</div>` : ""}</div></details>` : ""}
  </div>`;
}

function readByMap(v) {
  const m = {};
  for (const e of v.events) {
    if (e.event === "tool_call" && e.result === "ok" && e.request && e.request.tool === "read_source") {
      (m[e.request.source_id] = m[e.request.source_id] || []);
      if (!m[e.request.source_id].includes(e.section)) m[e.request.source_id].push(e.section);
    }
  }
  return m;
}
function sourcesTab(v) {
  const ran = (v.state.steps_done || []).some(s => s.startsWith("agent:"));
  const srcs = (v.state.brief && v.state.brief.sources) || v.scen.sources;
  const refused = v.events.filter(e => e.event === "tool_call" && e.result === "refused");
  return `<p class="muted small">Approved at Gate 1. Agents may read only these excerpts; the permission policy in code refuses anything else.${ran ? " Tags show which agents requested each source." : ""}</p>
    ${refused.length ? `<div class="alert a-bad"><b>${refused.length} tool request(s) refused by the permission policy</b>${refused.map(e => esc(e.section + ": " + JSON.stringify(e.request))).join("<br>")}</div>` : ""}
    ${sourcesList(srcs, ran ? readByMap(v) : null)}`;
}

function checksTab(v) {
  const st = v.state;
  const claims = Object.entries(st.sections || {}).flatMap(([n, s]) => (s.claims || []).map(c => ({ ...c, section: n })));
  const dg = Object.values(st.downgrades || {}).flat();
  const errs = Object.entries(st.section_errors || {});
  const hist = st.issues_history || [];
  const cur = st.issues || [];
  const revs = Object.entries(st.revisions || {});
  const evalCalls = (st.calls || []).filter(c => c.role === "evaluator").length;
  if (!claims.length && !errs.length) return '<div class="empty">Checks run after the agents draft their sections.</div>';
  const nSup = claims.filter(c => c.status === "supported").length, nVer = claims.filter(c => c.status === "supported" && c.verified).length;
  return `<div class="grid g2">
    <div>
      <h3>Deterministic checks (code, not the model)</h3>
      <div class="check-row"><span class="ic ${nSup === nVer ? "ok" : "bad"}">${nSup === nVer ? "✓" : "!"}</span><div><b>${nVer} of ${nSup} supported claims</b> have a quote that is an exact substring of an approved source and every number in the claim appears in that quote.</div></div>
      <div class="check-row"><span class="ic ${dg.length ? "warn" : "ok"}">${dg.length ? "↓" : "✓"}</span><div><b>${dg.length} claim(s) downgraded</b> by the checks${dg.length ? ": " + dg.map(d => `<span class="mono">${esc(d.claim_id)}</span> (${esc(d.flags.join(", "))})`).join("; ") : "."}</div></div>
      <div class="check-row"><span class="ic ${errs.length ? "bad" : "ok"}">${errs.length ? "!" : "✓"}</span><div><b>${errs.length ? errs.length + " section(s) rejected" : "All sections matched the schema"}</b>${errs.map(([n, e]) => `<div class="small">${esc(n)}: ${esc(e.join("; "))}</div>`).join("")}</div></div>
      <div class="check-row"><span class="ic ${(st.incomplete || []).length ? "bad" : st.brief ? "ok" : "gray"}">${(st.incomplete || []).length ? "!" : st.brief ? "✓" : "…"}</span><div><b>Required sections</b> ${st.brief ? ((st.incomplete || []).length ? "incomplete: " + esc(st.incomplete.join(", ")) : "complete") : "checked when the brief is assembled"}</div></div>
      ${v.verify ? `<div class="check-row"><span class="ic ${v.verify.ok ? "ok" : "bad"}">${v.verify.ok ? "✓" : "!"}</span><div><b>Export verification</b> ${esc(v.verify.output)}</div></div>` : ""}
      <p class="muted small" style="margin-top:8px">Known limit: these checks confirm that a quote exists and its numbers match. They cannot tell whether the claim represents the quote fairly (planted error F9 passes them).</p>
    </div>
    <div>
      <h3>Semantic evaluator (model) · ${evalCalls} call(s)</h3>
      ${hist.length ? hist.map(issueRow).join("") : `<p class="muted small">${evalCalls ? "The evaluator raised no findings." : "The evaluator has not run yet."}</p>`}
      <h3 style="margin-top:14px">Revisions (at most one per section)</h3>
      ${revs.length ? revs.map(([n, k]) => `<div class="check-row"><span class="ic warn">↻</span><div><b style="text-transform:capitalize">${esc(n)}</b> revised ${esc(k)}×</div></div>`).join("") : '<p class="muted small">No section needed a revision.</p>'}
      <h3 style="margin-top:14px">Still open after revision</h3>
      ${cur.length ? cur.map(issueRow).join("") : '<p class="muted small">None</p>'}
      ${st.mode === "mock" ? '<p class="muted small">Mock run: the evaluator is a fixture too, so its findings demonstrate the workflow rather than judge quality.</p>' : ""}
    </div></div>`;
}

function metricsTab(v) {
  const st = v.state, u = st.budget.usage, l = st.budget.limits;
  const meter = (used, lim) => { const p = Math.min(100, (used / lim) * 100); return `<div class="meter ${p > 90 ? "bad" : p > 70 ? "warn" : ""}"><span style="width:${p}%"></span></div>`; };
  const calls = st.calls || [];
  const lat = calls.reduce((a, c) => a + (c.latency_s || 0), 0);
  return `<div class="grid g4">
      <div class="card kpi" style="margin:0"><div class="label">Model calls</div><div class="value">${u.calls} <span class="muted small">/ ${l.max_calls}</span></div>${meter(u.calls, l.max_calls)}</div>
      <div class="card kpi" style="margin:0"><div class="label">Active time</div><div class="value">${u.active_seconds.toFixed(1)} s <span class="muted small">/ ${l.max_active_seconds}</span></div>${meter(u.active_seconds, l.max_active_seconds)}</div>
      <div class="card kpi" style="margin:0"><div class="label">Reported cost</div><div class="value">${money(u.cost_usd)}</div>${meter(u.cost_usd, l.max_cost_usd)}<div class="sub">limit $${l.max_cost_usd}</div></div>
      <div class="card kpi" style="margin:0"><div class="label">Total model latency</div><div class="value">${lat.toFixed(1)} s</div><div class="sub">sum over calls</div></div>
    </div>
    ${u.overrun ? `<div class="alert a-bad" style="margin-top:14px"><b>Budget overrun recorded</b>${esc(JSON.stringify(u.overrun))}</div>` : ""}
    <div class="card flush" style="margin-top:16px;box-shadow:none">${calls.length ? `<table><thead><tr><th>#</th><th>Role</th><th>Mode</th><th>Model</th><th>Latency</th><th>Cost</th><th class="hide-sm">Time</th></tr></thead><tbody>
      ${calls.map((c, i) => `<tr><td>${i + 1}</td><td>${esc(c.role)}</td><td>${c.mode === "live" ? '<span class="badge b-live">LIVE</span>' : '<span class="badge b-mock">MOCK</span>'}</td><td class="mono">${esc(c.model)}</td><td>${Number(c.latency_s || 0).toFixed(2)} s</td><td>${money(c.cost_usd)}</td><td class="hide-sm">${clock(c.ts)}</td></tr>`).join("")}</tbody></table>`
      : '<div class="empty">No model calls yet. None are made before Gate 1 is approved.</div>'}</div>
    <p class="muted small">Cost is the cost the Claude Code CLI reported for each call (mock calls report $0). Prompts: ${Object.entries(st.prompts || {}).map(([k, p]) => `${esc(k)} <span class="mono">${esc(p.file)}</span>`).join(", ")} · backend ${esc(st.productlens_version)}.</p>`;
}

function describeEvent(e) {
  switch (e.event) {
    case "run_started": return `run started (${e.mode}${e.plant ? ", seeded " + e.plant : ""})`;
    case "gate_waiting": return `waiting at Gate ${e.gate}`;
    case "gate_decision": return `Gate ${e.gate}: ${e.decision}`;
    case "run_resumed": return "run continued";
    case "model_call": return `model call · ${e.role} (${Number(e.latency_s || 0).toFixed(2)} s, ${money(e.cost_usd)})`;
    case "tool_call": return `${e.section} agent ${e.request && e.request.tool === "read_source" ? "read " + e.request.source_id : JSON.stringify(e.request)} · ${e.result}`;
    case "section_checked": return `${e.section} section checked · ${e.claims} claims, ${(e.downgrades || []).length} downgraded`;
    case "section_rejected": return `${e.section} section rejected · ${(e.errors || []).join("; ")}`;
    case "planted_error": return `planted error ${e.kind} inserted as ${e.claim_id} (seeded run)`;
    case "evaluation": return `evaluator · ${(e.issues || []).length} finding(s)`;
    case "revising": return `revising ${e.section}`;
    case "brief_assembled": return `brief assembled · ${e.claims} claims, ${e.supported} supported`;
    case "run_stopped": return `stopped · ${e.status}${e.reason ? " · " + e.reason : ""}`;
    case "injection_detected": return `possible prompt injection in ${e.source_id} · treated as data`;
    case "budget_exhausted": return `budget exhausted · ${e.reason}`;
    case "approval_invalidated": return `approval invalidated at Gate ${e.gate} · ${e.reason}`;
    case "export_refused": return `export refused · ${e.reason}`;
    default: return e.event.replace(/_/g, " ");
  }
}
function activityTab(v) {
  if (!v.events.length) return '<div class="empty">No events.</div>';
  return `<div class="card flush feed" style="box-shadow:none">${v.events.slice().reverse().map(e => `<div class="ev"><span class="t">${clock(e.ts)}</span><span class="n">${esc(e.event.replace(/_/g, " "))}</span><span class="d">${esc(describeEvent(e))}</span></div>`).join("")}</div>
    <p class="muted small">From <code>runs/${esc(v.run_id)}/events.jsonl</code>, newest first. Gate decisions made here are recorded through the CLI's <code>gate</code> command, so they show <code>via: cli</code> in the raw log.</p>`;
}
function gatesTab(v) {
  const h = v.gate_history || [];
  if (!h.length) return '<div class="empty">No gate decisions yet.</div>';
  return `<div class="card flush" style="box-shadow:none"><table><thead><tr><th>Gate</th><th>Decision</th><th>Operator</th><th>Reason</th><th class="hide-sm">When</th><th class="hide-sm">Expires</th><th class="hide-sm">Seen sha256</th></tr></thead><tbody>
    ${h.map(r => `<tr><td><span class="badge ${r.gate === 1 ? "b-g1" : "b-g2"}">Gate ${esc(r.gate)}</span></td><td>${r.decision === "approve" ? '<span class="badge b-ok">approve</span>' : r.decision === "refuse" ? '<span class="badge b-bad">refuse</span>' : '<span class="badge b-warn">defer</span>'}</td>
      <td>${esc(r.operator)}</td><td class="small">${esc(r.reason) || '<span class="muted">—</span>'}</td><td class="hide-sm small">${fmtTime(r.ts)}</td><td class="hide-sm small">${fmtTime(r.expires)}</td><td class="hide-sm mono" title="${esc(r.seen_hash)}">${esc((r.seen_hash || "").slice(0, 12))}…</td></tr>`).join("")}</tbody></table></div>
    <p class="muted small">An approval is valid only while the content still hashes to the value seen, and for 24 hours. The typed name is local accountability, not authentication.</p>`;
}

// ------------------------------------------------------------------ about
function viewAbout() {
  setTitle("How it works");
  const c = S.config;
  $app.innerHTML = `
    <div class="card"><h2>What ProductLens AI does</h2>
      <p>ProductLens turns a product question into an evidence-checked decision brief. You approve a research plan (Gate 1); three agents draft market, customer and risk findings from approved sources only; code checks every quoted claim; a model evaluator reviews the drafts and each failing section gets at most one revision; you approve the final brief (Gate 2); only then is it exported.</p></div>
    <div class="grid g2">
      <div class="card"><h2>Controls enforced in code</h2>
        <div class="check-row"><span class="ic ok">✓</span><div><b>Permission policy.</b> Agents have two tools, list and read approved sources. Anything else is refused and logged.</div></div>
        <div class="check-row"><span class="ic ok">✓</span><div><b>Labels by code.</b> A claim is "supported" only if its quote is an exact substring of an approved source and its numbers appear in the quote.</div></div>
        <div class="check-row"><span class="ic ok">✓</span><div><b>Gates bound to what you saw.</b> Each decision carries the sha256 of the gate text; a change invalidates it; approvals expire after 24 hours.</div></div>
        <div class="check-row"><span class="ic ok">✓</span><div><b>Budget.</b> ${esc(c.limits.max_calls)} calls, ${esc(c.limits.max_active_seconds)} s, $${esc(c.limits.max_cost_usd)} per run; ${esc(c.limits.max_revisions_per_section)} revision per section.</div></div>
        <div class="check-row"><span class="ic ok">✓</span><div><b>Stop conditions.</b> Success needs both gates and every check. Otherwise the run stops as refused, paused, partial, stopped by policy or failed.</div></div>
      </div>
      <div class="card"><h2>About this web interface</h2>
        <p>Added on 2026-12-20, <b>after</b> the evaluation. It is a presentation layer: every run, gate decision and verification goes through the unchanged command-line backend (<code>python3 -m productlens run | gate | verify</code>), and the page reads the files that backend writes.</p>
        <p><b>The evaluation results do not cover it.</b> They were measured on the CLI before this interface existed.</p>
        <p>Mock runs use deterministic fixtures and are labelled MOCK everywhere. Live runs are ${c.public ? "impossible in this public demo" : (c.allow_live ? "enabled on this local server" : "off on this server")}.</p>
        <p class="muted small">Backend ${esc(c.backend_version)} · <a href="${REPO}README.md" target="_blank" rel="noopener">README</a> · <a href="${REPO}ROADMAP.md" target="_blank" rel="noopener">Roadmap</a> · <a href="${REPO}evidence/evaluation-results-2026-12-20.md" target="_blank" rel="noopener">Evaluation results</a></p>
      </div>
    </div>
    <div class="card"><h2>Known limits (documented, not fixed here)</h2>
      <ul class="summary-list small">
        <li>Code checks confirm a quote and its numbers, not whether a claim represents the quote fairly (planted error F9 passes them).</li>
        <li>The typed operator name is not authentication. Anyone who can open this page can record a decision under any name.</li>
        <li>The gate hash covers the exact gate text (shown under "Exact gate text"), not the HTML layout of the readable view.</li>
        <li>Product, feature and objective are fixed by the 10 reviewed scenarios; custom intake is not supported.</li>
        <li>Audit findings in the roadmap are <b>not fixed</b> here. For example: a claim containing a line break can show a fake "[supported]" line in the gate text and brief.md (R1); the Gate 2 hash does not cover exported sources or caveats (R3); malformed model output can leave a run stuck as running (R4); agents may leave approved sources unread (R11).</li>
        <li>This interface only <b>displays</b> some of those facts more clearly: claims render as escaped cards, caveats appear under each claim, and the Sources tab tags approved sources that no agent read. The backend's behaviour and the hash are unchanged.</li>
        <li>Stopping the web server during a run stops the CLI child process too, and the run stays marked running (same as Ctrl+C in the terminal).</li>
        <li>The interface has its own integration tests, but no user study, accessibility audit or load test.</li>
      </ul></div>`;
}

boot();
