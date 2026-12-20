"""The review page's HTML (CONTRACT.md C2.3, C3.3, C7.4, C8.2, C10.4, C11.2-C11.4). Reading only.

NEW, written by Claude Code on 2026-12-17. app.py routes requests here. Every function only READS files; the one
write a GET makes is the card snapshot, in app.py (AM2).

Rules every page follows, checked by tests/test_pages.py:
  * Everything that comes from a posting, a proposal or a record is HTML-escaped (C2.3, N9). Posting URLs are
    shown as text, never as links. The pages contain no script at all.
  * Nothing is loaded from outside 127.0.0.1: one local stylesheet (/style.css); CSP default-src 'none' (C11.3).
  * Every page shows the SIMULATED banner in offline mode (C10.4), the pause state (C11.4) and the deferred
    counts with their status, pending, decided or expired_unreviewed (C8.2).
  * Forms that change anything are POST, with this session's token (C11.2). The reason box starts empty, and
    nothing is suggested (C4.2). The approver's name is typed, not chosen from a list.
"""
import html
import json
import urllib.parse
from pathlib import Path

import gate as GATE
import pause as PAUSE
import review_card as CARD

CSS = b"""body{font:15px/1.5 system-ui,sans-serif;max-width:68rem;margin:0 auto;padding:0 1rem 3rem;color:#1d1d1f}
nav{border-bottom:1px solid #ccc;padding:.6rem 0;margin-bottom:1rem}nav a{margin-right:1rem}
.banner{padding:.5rem 1rem;margin:.6rem 0;font-weight:600}.sim{background:#fff3cd;border:1px solid #e0c060}
.paused{background:#fbeaea;border:1px solid #d08080}.running{background:#eef6ee;border:1px solid #9c9}
.deferred{background:#f1f1f7;padding:.3rem 1rem;font-size:.9rem}table{border-collapse:collapse;width:100%}
td,th{border-bottom:1px solid #e3e3e3;padding:.3rem .4rem;text-align:left;vertical-align:top}
pre.text{white-space:pre-wrap;word-wrap:break-word;background:#f6f6f6;border:1px solid #ddd;padding:1rem}
code{word-break:break-all}textarea{width:100%;min-height:6rem}fieldset{margin:1rem 0}
.result{padding:.6rem 1rem;border:1px solid #999}.muted{color:#666;font-size:.9rem}
button{font-size:1rem;padding:.35rem 1.1rem}"""


def e(x):
    return html.escape("" if x is None else str(x))


def q(**params):
    return urllib.parse.urlencode(params)


# ------------------------------------------------------------------ reading
def proposals(store):
    out = []
    for p in sorted((Path(store) / "proposals").glob("prop-*.json")):
        try:
            out.append(CARD.load_proposal(store, p.stem))
        except CARD.CardError:
            continue
    return sorted(out, key=lambda d: (d.get("observed_at") or "", d["proposal_id"]), reverse=True)


def latest_decisions(gate, pid):
    """{posting key: (decision record, its file)} for the newest decision on each card of one proposal."""
    out = {}
    for n, _, rec in gate._decisions(pid):
        out[rec["posting_key"]] = (rec, f"decisions/{pid}/{n}.json")
    return out


def gate_deferred_files(gate):
    """Decision files whose addition the gate deferred (liveness_unknown, C8.1), from the gate log."""
    log = gate.store / "logs" / "gate-log.jsonl"
    if not log.exists():
        return set()
    out = set()
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("event") == "deferred" and rec.get("decision_file"):
            out.add(rec["decision_file"])
    return out


def deferred_items(gate, prop, now, deferred_files=None):
    """C8.2: every deferred item of one proposal, with its status. Deferred means: beyond batch 1
    (attention_budget), or I deferred the card, or the gate deferred my approval (liveness_unknown).
      decided             a later decision on the card in this proposal, not `defer`, that the gate did not defer
      expired_unreviewed  no such decision, and the proposal has expired
      pending             otherwise"""
    deferred_files = gate_deferred_files(gate) if deferred_files is None else deferred_files
    pid = prop["proposal_id"]
    why = {d["key"]: "attention_budget" for d in (prop.get("deferred") or {}).get("items") or []}
    history = {}
    for n, _, rec in gate._decisions(pid):
        rel = f"decisions/{pid}/{n}.json"
        history.setdefault(rec["posting_key"], []).append((rec, rel))
        if rec["decision"] == "defer":
            why.setdefault(rec["posting_key"], "deferred by me")
        elif rel in deferred_files:
            why.setdefault(rec["posting_key"], "liveness_unknown")
    try:
        expired = now >= GATE.parse_iso(prop["expires_at"])
    except (KeyError, ValueError):
        expired = True
    out = []
    for key, reason in sorted(why.items()):
        last = (history.get(key) or [(None, None)])[-1]
        rec, rel = last
        if rec is not None and rec["decision"] != "defer" and rel not in deferred_files:
            status = "decided"
        else:
            status = "expired_unreviewed" if expired else "pending"
        out.append({"key": key, "why": reason, "status": status})
    return out


def deferred_summary(gate, now):
    files = gate_deferred_files(gate)
    counts = {"pending": 0, "decided": 0, "expired_unreviewed": 0}
    for prop in proposals(gate.store):
        for d in deferred_items(gate, prop, now, files):
            counts[d["status"]] += 1
    return counts


def runs(store):
    out = []
    for d in sorted((Path(store) / "runs").glob("*"), reverse=True):
        if not d.is_dir():
            continue
        def read(name):
            try:
                return json.loads((d / name).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return {}
        out.append({"run_id": d.name, "start": read("run-start.json"), "end": read("run-end.json"), "dir": d})
    return out


# ------------------------------------------------------------------ layout
def layout(gate, token, title, body, now):
    state, why = PAUSE.state(gate.root)
    banner = ""
    if gate.simulated:
        banner += ("<div class='banner sim'>SIMULATED: offline mode. Liveness comes from saved listings and is never "
                   "verified live availability; nothing here is in the real shortlist (CONTRACT C10.4).</div>")
    if state == "running":
        banner += "<div class='banner running'>Running. Decisions are accepted.</div>"
    else:
        banner += f"<div class='banner paused'>PAUSED: every decision is refused ({e(why)}).</div>"
    d = deferred_summary(gate, now)
    deferred = (f"<div class=deferred>Deferred items (C8.2): {d['pending']} pending, {d['decided']} decided, "
                f"{d['expired_unreviewed']} expired_unreviewed.</div>")
    pause_form = ""
    if state == "running":
        pause_form = (f"<form method=post action=/pause><input type=hidden name=token value='{e(token)}'>"
                      f"Pause: my name <input name=by required> reason <input name=reason> "
                      f"<button type=submit>Pause</button></form>")
    doc = (f"<!doctype html><html lang=en><head><meta charset=utf-8><title>{e(title)}</title>"
           f"<link rel=stylesheet href=/style.css></head><body><nav><a href=/>Dashboard</a><a href=/shortlist>Shortlist</a>"
           f"<a href=/timeline>Run timeline</a><a href=/evaluation>Evaluation</a></nav>{banner}{deferred}"
           f"<h1>{e(title)}</h1>{body}<hr>{pause_form}<p class=muted>Resuming is command-line only, with a logged reason "
           f"(python3 -B pause.py resume ...). A yes adds one entry to my local shortlist and nothing else (C1.3).</p>"
           f"</body></html>")
    return doc.encode("utf-8")


# ------------------------------------------------------------------ pages
def dashboard(gate, token, now):
    rows = []
    for prop in proposals(gate.store):
        c = prop.get("counts") or {}
        decided = len(latest_decisions(gate, prop["proposal_id"]))
        expired = now >= GATE.parse_iso(prop["expires_at"])
        rows.append(f"<tr><td><a href='/proposal?{q(id=prop['proposal_id'])}'>{e(prop['proposal_id'])}</a></td>"
                    f"<td>{e(prop.get('data_label'))}</td><td>{e(prop.get('observed_at'))}</td>"
                    f"<td>{e(prop.get('expires_at'))}{' (expired)' if expired else ''}</td><td>{e(c.get('proposed'))}</td>"
                    f"<td>{e(c.get('in_batch_1'))}</td><td>{e(c.get('deferred'))}</td><td>{e(c.get('skipped'))}</td>"
                    f"<td>{e(c.get('escalated'))}</td><td>{decided}</td></tr>")
    view = gate.shortlist_view()
    body = (f"<h2>Proposals</h2>" + ("<table><tr><th>Proposal</th><th>Data</th><th>Observed</th><th>Expires</th>"
            "<th>Proposed</th><th>Batch 1</th><th>Deferred</th><th>Skipped</th><th>Escalated</th><th>Cards decided</th></tr>"
            + "".join(rows) + "</table>" if rows else "<p>No proposal yet. Run <code>python3 -B agent.py --offline</code>.</p>")
            + f"<h2>Shortlist</h2><p>{len(view['currently_approved'])} currently approved, {len(view['stale'])} stale, "
            f"{len(view['needs_re_review'])} needs re-review, {len(view['removed'])} removed. "
            f"<a href=/shortlist>Open the shortlist</a></p>")
    return layout(gate, token, "Dashboard", body, now)


def proposal_page(gate, token, prop, now):
    pid = prop["proposal_id"]
    latest = latest_decisions(gate, pid)

    def link(key):
        return f"<a href='/card?{q(proposal_id=pid, key=key)}'>{e(key)}</a>"

    def decided(key):
        return e(latest[key][0]["decision"]) if key in latest else "none"
    items = "".join(f"<tr><td>{e(i['batch'])}</td><td>{link(i['key'])}</td><td>{e(i['quoted_untrusted'].get('title'))}</td>"
                    f"<td>{e(i['category'])}</td><td>{e(i['score'])}</td><td>{decided(i['key'])}</td></tr>"
                    for i in prop.get("items") or [])
    deferred = "".join(f"<tr><td>{link(d['key'])}</td><td>{e(d['why'])}</td><td>{e(d['status'])}</td></tr>"
                       for d in deferred_items(gate, prop, now))
    pre = "".join(f"<tr><td>{link(i['key'])}</td><td>{e(i['outcome'])}</td><td>{e(i['reason'])}</td></tr>"
                  for i in prop.get("pre_review") or [])
    c = prop.get("counts") or {}
    body = (f"<p>Data: <b>{e(prop.get('data_label'))}</b>. Observed {e(prop.get('observed_at'))}; expires "
            f"{e(prop.get('expires_at'))}. Evaluated {e(c.get('evaluated'))}: proposed {e(c.get('proposed'))} "
            f"(batch 1: {e(c.get('in_batch_1'))}, deferred {e(c.get('deferred'))}), skipped {e(c.get('skipped'))}, "
            f"escalated {e(c.get('escalated'))}.</p><h2>Proposed items</h2>"
            f"<table><tr><th>Batch</th><th>Posting</th><th>Title (untrusted text)</th><th>Category</th><th>Score</th>"
            f"<th>My latest decision</th></tr>{items}</table>"
            f"<h2>Deferred items (C8.2)</h2><table><tr><th>Posting</th><th>Why deferred</th><th>Status</th></tr>{deferred}</table>"
            f"<h2>Skipped and escalated by the agent</h2><p class=muted>These cannot be approved (A7, N7).</p>"
            f"<table><tr><th>Posting</th><th>Outcome</th><th>Agent's reason</th></tr>{pre}</table>")
    return layout(gate, token, f"Proposal {pid}", body, now)


def card_page(gate, token, card, now):
    reasons = "".join(f"<li>{e(r)}</li>" for r in card.get("agent_reasons") or [])
    notes = card.get("authorization_notes") or []
    notes = "".join(f"<li>{e(n)}</li>" for n in ([notes] if isinstance(notes, str) else notes))   # one string = one note
    claims = "".join(f"<li>{e(k)}: {e((v or {}).get('status'))}, {e((v or {}).get('value'))}</li>"
                     for k, v in sorted((card.get("evidence_excerpts") or {}).items()))
    offered = [d for d in GATE.DECISIONS if card.get("text_available") or d != "approve"]      # C2.2, AM16
    radios = "".join(f"<label><input type=radio name=decision value={d} required> {d}</label> " for d in offered)
    text = card.get("text") or ""
    body = (f"<p><b>Card hash:</b> <code>{e(card['card_hash_short'])}</code> (first 12 of the SHA-256 of the card's "
            f"canonical JSON, C3.3). Data: <b>{e(card.get('data_label'))}</b>{' / SIMULATED' if card.get('simulated') else ''}."
            f"</p><table><tr><th>Title</th><td>{e(card.get('title'))}</td></tr><tr><th>Company</th><td>{e(card.get('company'))}</td></tr>"
            f"<tr><th>Locations</th><td>{e('; '.join(card.get('locations') or [])) or '(none given)'}</td></tr>"
            f"<tr><th>URL (text, not a link)</th><td><code>{e(card.get('url'))}</code></td></tr>"
            f"<tr><th>Agent's outcome</th><td>{e(card.get('agent_outcome'))} ({e(card.get('category'))}, score "
            f"{e(card.get('score'))}, batch {e(card.get('batch'))})</td></tr>"
            f"<tr><th>Agent's reasons</th><td><ul>{reasons}</ul></td></tr>"
            f"<tr><th>Authorization (agent)</th><td>{e(card.get('agent_authorization'))}</td></tr>"
            f"<tr><th>Authorization wording found</th><td><ul>{notes}</ul></td></tr>"
            f"<tr><th>Claims with evidence</th><td><ul>{claims}</ul></td></tr>"
            f"<tr><th>Observed / expires</th><td>{e(card.get('observed_at'))} / {e(card.get('expires_at'))}</td></tr>"
            f"<tr><th>Evidence</th><td><code>{e(card.get('raw_file'))}</code> {e(card.get('json_path'))}, raw SHA-256 "
            f"<code>{e((card.get('raw_sha256') or '')[:12])}</code></td></tr></table>"
            f"<h2>Full posting text</h2><p class=muted>{e(card.get('text_length'))} characters, never shortened. Untrusted: "
            f"shown as text, and nothing in it is followed (C2.3, N9).</p>"
            + (f"<pre class=text>{e(text)}</pre>" if card.get("text_available") else
               "<p class='banner paused'>text_unavailable: the full text could not be produced; this card cannot be approved (C2.2). "
               "A refusal, a deferral or needs_advice can still be recorded, with my reason; none of them adds it (AM16).</p>")
            + f"<h2>My decision</h2><form method=post action=/decide>"
            f"<input type=hidden name=token value='{e(token)}'><input type=hidden name=proposal_id value='{e(card['proposal_id'])}'>"
            f"<input type=hidden name=posting_key value='{e(card['posting_key'])}'>"
            f"<input type=hidden name=card_hash value='{e(card['card_hash'])}'>"
            f"<input type=hidden name=proposal_fingerprint value='{e(card['proposal_fingerprint'])}'>"
            f"<fieldset><legend>Decision</legend>{radios}</fieldset>"
            f"<p><label>My reason, in my own words (at least 20 characters; required for every decision):<br>"
            f"<textarea name=reason required></textarea></label></p>"
            f"<p><label>My name (the approver): <input name=approver required></label></p>"
            f"<button type=submit>Submit my decision</button></form>"
            f"<p class=muted>The decision is bound to this card's hash. If anything on the card changed after it was shown, "
            f"the gate refuses it (card_changed).</p>")
    return layout(gate, token, f"Card {card['posting_key']}", body, now)


def shortlist_page(gate, token, now):
    doc = gate.current_shortlist()
    groups = {"approved": [], "stale": [], "needs_re_review": []}
    for entry in doc["entries"]:
        groups.setdefault(entry["status"], []).append(entry)

    def rows(entries):
        out = []
        for x in entries:
            content = x.get("content") or {}
            revoke = (f"<form method=post action=/revoke><input type=hidden name=token value='{e(token)}'>"
                      f"<input type=hidden name=posting_key value='{e(x['key'])}'>reason <input name=reason required> "
                      f"name <input name=approver required size=10> <button type=submit>Revoke</button></form>")
            out.append(f"<tr><td><a href='/card?{q(proposal_id=x['proposal_id'], key=x['key'])}'>{e(x['key'])}</a></td>"
                       f"<td>{e(content.get('title'))}</td><td><code>{e(x['card_hash'][:12])}</code></td>"
                       f"<td>{e(x.get('added_at'))}</td><td>{e(x.get('last_live_check_at') or 'never (SIMULATED)' if x.get('simulated') else x.get('last_live_check_at'))}</td>"
                       f"<td>{e(x.get('status_reason') or '')}</td><td>{revoke}</td></tr>")
        return ("<table><tr><th>Posting</th><th>Title</th><th>Card</th><th>Added</th><th>Last live check</th>"
                "<th>Reason</th><th></th></tr>" + "".join(out) + "</table>") if out else "<p>None.</p>"
    removed = "".join(f"<tr><td>{e(r['key'])}</td><td>{e(r['removed_at'])}</td><td>{e(r['by'])}</td>"
                      f"<td>{e(r.get('reason_code') or '')}</td></tr>" for r in doc["removed"])
    body = (f"<p>Version {e(doc['version'])}. Only <b>currently approved</b> entries count as approved (C7.4).</p>"
            f"<h2>Currently approved</h2>{rows(groups['approved'])}<h2>Stale (last live check more than 7 days ago)</h2>"
            f"{rows(groups['stale'])}<h2>Needs re-review</h2>{rows(groups['needs_re_review'])}"
            f"<h2>Removed</h2><table><tr><th>Posting</th><th>When</th><th>By</th><th>Code</th></tr>{removed}</table>")
    return layout(gate, token, "Shortlist" + (" (SIMULATED)" if gate.simulated else ""), body, now)


def timeline_page(gate, token, now, run_id=None):
    all_runs = runs(gate.store)
    if run_id:
        run = next((r for r in all_runs if r["run_id"] == run_id), None)
        if run is None:
            return None
        events = []
        path = run["dir"] / "timeline.jsonl"
        for line in (path.read_text(encoding="utf-8").splitlines() if path.exists() else []):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            rest = {k: v for k, v in ev.items() if k not in ("at", "step", "event")}
            events.append(f"<tr><td>{e(ev.get('at'))}</td><td>{e(ev.get('step'))}</td><td>{e(ev.get('event'))}</td>"
                          f"<td><code>{e(json.dumps(rest, sort_keys=True, ensure_ascii=False))}</code></td></tr>")
        body = (f"<p>Mode {e(run['start'].get('mode'))}; status <b>{e(run['end'].get('status', 'unfinished'))}</b>"
                f"{': ' + e(run['end'].get('reason')) if run['end'].get('reason') else ''}; requests "
                f"{e(run['end'].get('requests_used'))} of {e(run['start'].get('max_requests'))}.</p>"
                f"<table><tr><th>At</th><th>Step</th><th>Event</th><th>Details</th></tr>{''.join(events)}</table>")
        return layout(gate, token, f"Run {run_id}", body, now)
    rows = "".join(f"<tr><td><a href='/timeline?{q(run=r['run_id'])}'>{e(r['run_id'])}</a></td><td>{e(r['start'].get('mode'))}</td>"
                   f"<td>{e(r['start'].get('started_at'))}</td><td>{e(r['end'].get('status', 'unfinished'))}</td>"
                   f"<td>{e(r['end'].get('reason') or '')}</td><td>{e(r['end'].get('requests_used'))}</td>"
                   f"<td>{e((r['end'].get('proposal') or {}).get('file') or '')}</td></tr>" for r in all_runs)
    body = ("<table><tr><th>Run</th><th>Mode</th><th>Started</th><th>Status</th><th>Stop reason</th><th>Requests</th>"
            f"<th>Proposal</th></tr>{rows}</table>" if rows else "<p>No run yet.</p>")
    return layout(gate, token, "Run timeline", body, now)


def evaluation_page(gate, token, now):
    """Status only. Never reads the sealed folder and never shows a held-out case or label (EVALUATION-DESIGN 3.3)."""
    ev = gate.root / "evaluation"

    def count_cases(name):
        try:
            return len(json.loads((ev / name / "blind_cases.json").read_text(encoding="utf-8"))["cases"])
        except (OSError, ValueError, KeyError):
            return None

    def count_rows(path):
        try:
            return max(0, len([x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]) - 1)
        except OSError:
            return None
    held, dev = count_cases("heldout"), count_cases("dev")
    sealed = (ev / "heldout" / "labels.sha256").exists()
    unsealed = (ev / "heldout" / "labels.csv").exists()
    dev_labels = count_rows(ev / "dev" / "labels.csv")
    results = sorted(p.name for p in (ev / "results").glob("*")) if (ev / "results").is_dir() else []
    items = [
        ("The draw", f"done: {held} held-out and {dev} development cases" if held is not None else "not drawn yet"),
        ("Development labels (open)", f"{dev_labels} labeled" if dev_labels is not None else "none yet"),
        ("Held-out labels", "unsealed (committed)" if unsealed else "sealed: only their SHA-256 is committed" if sealed
         else "not sealed yet"),
        ("Results", ", ".join(results) if results else "none yet: held-out results exist only after unsealing"),
    ]
    body = ("<p>The held-out sample is ENRICHED by the JS5 agent's earlier outcomes and does not represent the natural "
            "distribution of jobs (EVALUATION-DESIGN.md 3.2). This page shows status only.</p><table>"
            + "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in items) + "</table>")
    return layout(gate, token, "Evaluation", body, now)


def result_page(gate, token, outcome, back, now):
    failing = "".join(f"<li>{e(c)}</li>" for c in outcome.get("failing") or [])
    body = (f"<div class=result><p><b>Result:</b> {e(outcome.get('result'))}<br><b>Reason code:</b> "
            f"{e(outcome.get('reason_code') or 'none')}<br>{e(outcome.get('detail'))}</p>"
            + (f"<p>Every failing condition (C6.4 order):</p><ul>{failing}</ul>" if failing else "") + "</div>"
            + f"<p><a href='{e(back)}'>Back</a> · <a href=/shortlist>Shortlist</a> · <a href=/>Dashboard</a></p>")
    return layout(gate, token, "Result", body, now)


def error_page(gate, token, title, message, now):
    return layout(gate, token, title, f"<p>{e(message)}</p>", now)
