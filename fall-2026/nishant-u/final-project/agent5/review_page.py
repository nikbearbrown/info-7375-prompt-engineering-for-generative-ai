"""A local review page for one proposal's reviewed batch (CONTRACT-FINAL.md item 3, task C, 2026-12-17).

    python -m agent5 review-page --proposal approved/proposals/<file>.json [--port 8765] [--budget 8]

Standard library only. Binds 127.0.0.1 only and loads nothing from the internet. For each batch entry it
shows the essentials up front (location, seniority/years, sponsorship text, skills evidence, each in the
posting's own words), then the full posting text from the run's saved raw body with the evidence
highlighted. Opening a posting is optional: the page reports which postings were opened and for how long,
and the decision stores that as information only; nothing requires it.

Approve calls gate.record_approval (the same as `approve`); Refuse and Defer call gate.record (the same as
`refuse` / `defer`). Every decision records the batch fingerprint the page showed ("page_fingerprint"); if
the proposal changed since the page was rendered, nothing is recorded. One decision per page session.
apply still runs separately, with its live re-check.

Requests must come from 127.0.0.1, carry a Host of 127.0.0.1:<port> or localhost:<port>, and POSTs must
carry the page's random token, so another web page cannot post a decision to it.
"""
import html
import json
import re
import secrets
import threading
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent3 import filter as flt
from agent5 import attention, gate, proposal as proposal_mod

FOLDER = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
MAX_BODY = 64 * 1024
YEARS = re.compile(r"\b\d{1,2}\s*(?:\+|(?:-|–|—|to)\s*\d{1,2})?\s*\+?\s*years?\b", re.I)
SENIOR_WORDS = re.compile(r"\b(Senior|Sr\.?|Staff|Principal|Lead|Manager|Director|Head|Junior|Jr\.?|Associate|"
                          r"Entry[- ]level|New Grad|Intern)\b", re.I)
SPONSOR = re.compile(r"sponsor|visa|authori[sz]ed to work|work authori[sz]ation|citizen|green card|"
                     r"permanent resident|work permit|clearance", re.I)


def _sentence_spans(text, pattern, limit=4):
    """(start, end) of up to `limit` sentences containing a match."""
    spans = []
    for m in pattern.finditer(text):
        start = max(text.rfind(". ", 0, m.start()) + 2, text.rfind("? ", 0, m.start()) + 2, 0)
        if start == 1:
            start = 0
        stops = [i for i in (text.find(". ", m.end()), text.find("? ", m.end())) if i != -1]
        end = (min(stops) + 1) if stops else len(text)
        if not spans or start >= spans[-1][1]:
            spans.append((start, end))
        if len(spans) >= limit:
            break
    return spans


def _skills():
    resume = json.loads((FOLDER / "data" / "resume.example.json").read_text(encoding="utf-8"))
    return flt.shipped_skills(resume)


def essentials(entry, text, skills):
    text = text or ""
    title = entry.get("title") or ""
    years = [text[a:b] for a, b in _sentence_spans(text, YEARS)]
    sponsorship = [text[a:b] for a, b in _sentence_spans(text, SPONSOR)]
    found = []
    for s in skills:
        span = flt.find_span(text, s)
        if span:
            found.append((s, span))
    return {
        "location": entry.get("location") or "(not stated in memory)",
        "seniority_title_words": sorted({m.group(0) for m in SENIOR_WORDS.finditer(title)}),
        "years": years,
        "sponsorship": sponsorship,
        "skills": [s for s, _ in found],
        "spans": [sp for sp in (_sentence_spans(text, YEARS) + _sentence_spans(text, SPONSOR))]
                 + [sp for _, sp in found]
                 + [m.span() for q in _quotes(entry) for m in [re.search(re.escape(q), text)] if m],
    }


def _quotes(entry):
    out = []
    for c in entry.get("claims") or []:
        q = (c.get("evidence") or {}).get("quote")
        if isinstance(q, str) and q.strip():
            out.append(q)
    return out


def highlighted(text, spans):
    """Escaped text with every span wrapped in <mark> (overlaps merged)."""
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    out, pos = [], 0
    for a, b in merged:
        out += [html.escape(text[pos:a]), "<mark>", html.escape(text[a:b]), "</mark>"]
        pos = b
    out.append(html.escape(text[pos:]))
    return "".join(out)


SCRIPT = """
const TOKEN = %s;
function send(key, at, seconds) {
  const body = JSON.stringify({token: TOKEN, key: key, opened_at: at, seconds: Math.round(seconds * 10) / 10});
  if (navigator.sendBeacon) { navigator.sendBeacon("/view", new Blob([body], {type: "application/json"})); }
  else { fetch("/view", {method: "POST", headers: {"Content-Type": "application/json"}, body: body, keepalive: true}); }
}
const openSince = new Map();
document.querySelectorAll("details[data-key]").forEach(function (d) {
  d.addEventListener("toggle", function () {
    if (d.open) { openSince.set(d, [performance.now(), new Date().toISOString()]); }
    else if (openSince.has(d)) { const s = openSince.get(d); openSince.delete(d); send(d.dataset.key, s[1], (performance.now() - s[0]) / 1000); }
  });
});
document.querySelectorAll("form").forEach(function (f) {
  f.addEventListener("submit", function () {
    openSince.forEach(function (s, d) { send(d.dataset.key, s[1], (performance.now() - s[0]) / 1000); });
    openSince.clear();
  });
});
"""

STYLE = """
body{font-family:system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;line-height:1.45}
.entry{border:1px solid #bbb;border-radius:6px;padding:1rem;margin:1rem 0}
table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.3rem .5rem;vertical-align:top;text-align:left}
.text{white-space:pre-wrap}mark{background:#ffe680}code{font-size:1.1em}
form{border:1px solid #ccc;padding:.8rem;margin:.8rem 0}label{display:block;margin:.3rem 0}
"""


class ReviewApp:
    def __init__(self, root, proposal_path, budget=attention.BUDGET, token=None):
        self.root = Path(root)
        self.proposal_path = Path(proposal_path)
        self.budget = budget
        self.token = token or secrets.token_urlsafe(24)
        self.views = []
        self.done = threading.Event()
        self.lock = threading.Lock()
        self.port = None

    def proposal(self):
        return json.loads(self.proposal_path.read_text(encoding="utf-8"))

    def batch(self):
        return attention.batch(self.proposal(), self.budget)

    def render(self):
        p = self.proposal()
        b = attention.batch(p, self.budget)
        fp = gate.fingerprint(b)
        texts = proposal_mod.texts_from_run(self.root / "runs" / p["run_id"])
        skills = _skills()
        e = html.escape
        parts = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Review {e(p['run_id'])}</title>",
                 f"<style>{STYLE}</style></head><body>",
                 f"<h1>Review: run {e(p['run_id'])}</h1>",
                 f"<p>Created {e(p['created_at'])}; expires {e(p['expires_at'])}. "
                 f"{len(b['entries'])} of {len(p['entries'])} entries in this batch (budget {self.budget}); "
                 "a decision covers this batch only.</p>",
                 f"<p>Batch fingerprint <code>{fp}</code><br>To approve, type these 12 characters: "
                 f"<code>{fp[:12]}</code></p>",
                 "<p>Opening a posting's full text is optional. The page notes which postings you open and for "
                 "how long; that is stored with your decision as information only.</p>"]
        skipped = (p.get("authorization") or {}).get("skipped") or []
        if skipped:
            parts.append("<h2>Skipped at propose time (work authorization)</h2><ul>")
            parts += [f"<li>{e(s['key'])}: {e(s['wording'])}. Escalation: {e(s['escalate']['question'])}</li>"
                      for s in skipped]
            parts.append("</ul>")
        for n, entry in enumerate(b["entries"], 1):
            text = texts.get(entry["key"])
            ess = essentials(entry, text, skills)
            years = "<br>".join(e(y) for y in ess["years"]) or "not stated in the posting text"
            sponsor = "<br>".join(e(s) for s in ess["sponsorship"]) or "not stated in the posting text"
            words = ", ".join(ess["seniority_title_words"]) or "none in the title"
            claims = "; ".join(f"{e(str(c.get('claim')))}={e(str(c.get('verdict')))}" for c in entry.get("claims") or [])
            parts += [f"<div class='entry' data-key=\"{e(entry['key'])}\">",
                      f"<h2>{n}. {e(entry.get('title') or '')}</h2><p><code>{e(entry['key'])}</code></p>",
                      "<h3>Essentials</h3><table>",
                      f"<tr><th>Location</th><td>{e(ess['location'])}</td></tr>",
                      f"<tr><th>Seniority / years</th><td>Title words: {e(words)}<br>{years}</td></tr>",
                      f"<tr><th>Sponsorship text</th><td>{sponsor}</td></tr>",
                      f"<tr><th>Skills evidence</th><td>{e(', '.join(ess['skills'])) or 'none of the résumé skills named'}</td></tr>",
                      f"<tr><th>Claims</th><td>{claims or 'none'}</td></tr></table>"]
            if text:
                parts.append(f"<details data-key=\"{e(entry['key'])}\"><summary>Full posting text</summary>"
                             f"<div class='text'>{highlighted(text, ess['spans'])}</div></details>")
            else:
                parts.append("<p>(No saved posting text for this entry.)</p>")
            parts.append("</div>")
        hidden = (f"<input type='hidden' name='token' value='{e(self.token)}'>"
                  f"<input type='hidden' name='shown_fingerprint' value='{fp}'>"
                  "<label>Decided by <input name='by' value='Nishant U'></label>")
        parts += ["<h2>Decision</h2>",
                  f"<form method='post' action='/decide'>{hidden}<input type='hidden' name='action' value='approve'>"
                  "<label>Decision id <input name='decision_id' required></label>"
                  "<label>Type the 12 characters <input name='typed_prefix' required></label>"
                  "<button>Approve this batch</button></form>",
                  f"<form method='post' action='/decide'>{hidden}<input type='hidden' name='action' value='refuse'>"
                  "<label>Reason <input name='reason' required></label><button>Refuse</button></form>",
                  f"<form method='post' action='/decide'>{hidden}<input type='hidden' name='action' value='defer'>"
                  "<label>Condition <input name='condition' required></label>"
                  "<label>Checker <input name='checker' required></label>"
                  "<label>By date <input name='by_date' required></label><button>Defer</button></form>",
                  f"<script>{SCRIPT % json.dumps(self.token)}</script></body></html>"]
        return "".join(parts)

    # --- requests ---
    def add_view(self, data):
        if not isinstance(data, dict) or data.get("token") != self.token:
            return 403, "bad token"
        key, seconds = data.get("key"), data.get("seconds")
        if key not in {x["key"] for x in self.batch()["entries"]}:
            return 400, "not a batch entry"
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or seconds < 0:
            return 400, "seconds must be a non-negative number"
        with self.lock:
            self.views.append({"key": key, "opened_at": str(data.get("opened_at") or ""), "seconds": seconds})
        return 200, "noted"

    def decide(self, form, now=None):
        now = now or datetime.now(timezone.utc)
        f = {k: v[0] for k, v in form.items()}
        if f.get("token") != self.token:
            return 403, "bad token"
        with self.lock:
            if self.done.is_set():
                return 409, "a decision was already recorded from this page; reload a new page session"
            p = self.proposal()
            fp = gate.fingerprint(attention.batch(p, self.budget))
            if f.get("shown_fingerprint") != fp:
                return 409, "the proposal changed since this page was shown; nothing recorded"
            by = f.get("by")
            if by != gate.APPROVER:
                return 400, f"only {gate.APPROVER!r} may decide"
            views = list(self.views)
            page = {"shown_on": "review-page", "page_fingerprint": f["shown_fingerprint"], "views": views,
                    "opened_keys": list(dict.fromkeys(v["key"] for v in views))}
            action = f.get("action")
            try:
                if action == "approve":
                    rec, _ = gate.record_approval(self.root, p, str(self.proposal_path), f.get("decision_id"), by,
                                                  f.get("typed_prefix", ""), self.budget, now, extra=page)
                    message = f"decision recorded: {rec.relative_to(self.root)} (nothing applied yet; run apply)"
                elif action == "refuse":
                    gate.record(self.root, "refuse", p, now, self.budget, decided_by=by, reason=f.get("reason", ""), **page)
                    message = "refusal recorded in approved/outcomes.jsonl"
                elif action == "defer":
                    gate.record(self.root, "defer", p, now, self.budget, decided_by=by, condition=f.get("condition", ""),
                                checker=f.get("checker", ""), by=f.get("by_date", ""), **page)
                    message = "deferral recorded in approved/outcomes.jsonl"
                else:
                    return 400, f"unknown action {action!r}"
            except FileExistsError:
                return 409, "a decision with that id is already recorded"
            except ValueError as exc:
                return 400, f"not recorded: {exc}"
            self.done.set()
            return 200, message


def make_server(app, host=HOST, port=0):
    if host != HOST:
        raise ValueError(f"the review page binds {HOST} only; got {host!r}")

    class Handler(BaseHTTPRequestHandler):
        def _allowed(self):
            if self.client_address[0] != HOST:
                return False
            return self.headers.get("Host") in (f"{HOST}:{app.port}", f"localhost:{app.port}")

        def _send(self, status, body, ctype="text/html; charset=utf-8"):
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                raise ValueError("body too large")
            return self.rfile.read(n).decode("utf-8")

        def do_GET(self):
            if not self._allowed():
                return self._send(403, "forbidden")
            if self.path not in ("/", "/index.html"):
                return self._send(404, "not found")
            self._send(200, app.render())

        def do_POST(self):
            if not self._allowed():
                return self._send(403, "forbidden")
            try:
                body = self._body()
            except ValueError as exc:
                return self._send(413, str(exc))
            if self.path == "/view":
                try:
                    data = json.loads(body)
                except ValueError:
                    return self._send(400, "not JSON")
                status, msg = app.add_view(data)
                return self._send(status, msg, "text/plain; charset=utf-8")
            if self.path == "/decide":
                status, msg = app.decide(urllib.parse.parse_qs(body, keep_blank_values=True))
                return self._send(status, f"<!DOCTYPE html><p>{html.escape(msg)}</p>")
            self._send(404, "not found")

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    app.port = server.server_address[1]
    return server


def serve(root, proposal_path, budget=attention.BUDGET, port=0):
    app = ReviewApp(root, proposal_path, budget)
    server = make_server(app, HOST, port)
    print(f"Review page: http://{HOST}:{app.port}/  (127.0.0.1 only; stops after one decision or Ctrl+C)", flush=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        while not app.done.wait(0.5):
            pass
    except KeyboardInterrupt:
        print("stopped without a decision")
    finally:
        server.shutdown()
        server.server_close()
    return app
