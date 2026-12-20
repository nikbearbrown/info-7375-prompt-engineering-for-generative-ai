"""The blind labeling tool (EVALUATION-DESIGN.md sections 3.4 and 3.5). Local only: it listens on 127.0.0.1.

NEW, written by Claude Code on 2026-12-17. Claude Code did not label any case; the labels are Yash's.

    python3 -B evaluation/label.py --set dev          labels go to evaluation/dev/labels.csv (committed openly)
    python3 -B evaluation/label.py --set heldout      labels go to ~/info7375-final-sealed/heldout-labels.csv (SEALED)
    then open http://127.0.0.1:8766/ in a browser. Ctrl-C stops it.

It reads ONLY evaluation/<set>/blind_cases.json and writes ONLY the label file. It imports none of the project's
code (tests/test_evaluation_tools.py checks its imports), so it cannot show the agent's outcome, score, category,
reasons, evidence, stratum or posting key: the blind file does not contain them.

One case at a time, with a progress count. The reason box starts empty and nothing is suggested. Changing a saved
label replaces that case's row (the file is rewritten atomically); once the held-out file is sealed, any change
would break the seal, which is the point.
Label file columns (section 3.5): case_id, label (keep | drop | needs_advice), reason (required, stored exactly as
typed), main_factor (optional: role, location, experience, authorization, other), labeled_on (YYYY-MM-DD, today).
Requests: the Host header must be this server; a POST must also carry this session's token and this page's Origin.
Fixed on 2026-12-18 (Claude Code): the pages were sent with `Referrer-Policy: no-referrer`. Under that policy a browser
sends `Origin: null` with a form POST (Fetch standard, "serialize a request origin"), so every label submitted from
the page was refused ("This form did not come from this page"). The pages now send `Referrer-Policy: same-origin`:
the form's POST carries this page's Origin, and no referrer is ever sent to another site. The checks are unchanged.
"""
import argparse
import csv
import datetime
import hmac
import html
import io
import json
import os
import secrets
import sys
import tempfile
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEALED_DIR = Path("~/info7375-final-sealed").expanduser()
LABELS = ("keep", "drop", "needs_advice")
FACTORS = ("role", "location", "experience", "authorization", "other")
COLUMNS = ("case_id", "label", "reason", "main_factor", "labeled_on")
DEFAULT_PORT = 8766
FORM_TYPE = "application/x-www-form-urlencoded"
MAX_BODY = 64 * 1024
CSS = b"""body{font:15px/1.5 system-ui,sans-serif;max-width:60rem;margin:1.5rem auto;padding:0 1rem;color:#1d1d1f}
pre.text{white-space:pre-wrap;word-wrap:break-word;background:#f6f6f6;border:1px solid #ddd;padding:1rem;
max-height:32rem;overflow:auto}code{word-break:break-all}.saved{background:#eef6ee;padding:.5rem 1rem}
.error{background:#fbeaea;padding:.5rem 1rem}textarea{width:100%;min-height:6rem}ol.cases{columns:4}
fieldset{margin:1rem 0}button{font-size:1rem;padding:.4rem 1.2rem}"""


def paths_for(set_name, evaluation_dir=HERE, sealed_dir=SEALED_DIR):
    cases = Path(evaluation_dir) / set_name / "blind_cases.json"
    labels = (Path(sealed_dir) / "heldout-labels.csv") if set_name == "heldout" else \
        (Path(evaluation_dir) / set_name / "labels.csv")
    return cases, labels


class Labeler:
    def __init__(self, cases_file, labels_file, port=DEFAULT_PORT, token=None, today=datetime.date.today):
        doc = json.loads(Path(cases_file).read_text(encoding="utf-8"))
        if doc.get("record") != "blind_cases":
            raise ValueError(f"{cases_file} is not a blind case file")
        self.set_name = doc["set"]
        self.cases = {c["case_id"]: c for c in doc["cases"]}
        self.order = sorted(self.cases)
        self.data_label = doc.get("data_label", "")
        self.labels_file = Path(labels_file)
        self.port = int(port)
        self.token = token or secrets.token_urlsafe(32)
        self.today = today

    # ------------------------------------------------------------------ the label file
    def read_labels(self):
        if not self.labels_file.exists():
            return {}
        with open(self.labels_file, newline="", encoding="utf-8") as f:
            return {r["case_id"]: r for r in csv.DictReader(f)}

    def write_labels(self, rows):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        for cid in sorted(rows):
            w.writerow({c: rows[cid].get(c, "") for c in COLUMNS})
        self.labels_file.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.labels_file.parent, prefix=".labels.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(buf.getvalue())
        os.replace(tmp, self.labels_file)

    # ------------------------------------------------------------------ requests
    def host_ok(self, headers):
        return headers.get("host") in {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}

    def origin_ok(self, headers):
        return headers.get("origin") in {f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}"}

    def handle(self, method, target, headers, body=b""):
        headers = {str(k).lower(): v for k, v in (headers or {}).items()}
        parts = urllib.parse.urlsplit(target)
        if not self.host_ok(headers):
            return self._page(403, "Refused", "<p class=error>This page answers only at 127.0.0.1 or localhost.</p>")
        if method == "GET":
            if parts.path == "/style.css":
                return 200, self._headers("text/css; charset=utf-8"), CSS
            if parts.path == "/":
                labels = self.read_labels()
                todo = [c for c in self.order if c not in labels]
                return self._case_page(todo[0]) if todo else self._done_page()
            if parts.path == "/case":
                cid = (urllib.parse.parse_qs(parts.query).get("id") or [""])[0]
                if cid not in self.cases:
                    return self._page(404, "Not found", "<p class=error>No such case.</p>")
                return self._case_page(cid)
            return self._page(404, "Not found", "<p class=error>Not found.</p>")
        if method != "POST" or parts.path != "/label":
            return self._page(405, "Not allowed", "<p class=error>Only GET pages and POST /label.</p>")
        if (headers.get("content-type") or "").split(";")[0].strip().lower() != FORM_TYPE or len(body) > MAX_BODY:
            return self._page(415, "Refused", "<p class=error>The form was not sent as a form.</p>")
        try:
            form = {k: v[0] for k, v in urllib.parse.parse_qs(body.decode("utf-8"), keep_blank_values=True,
                                                                 max_num_fields=10).items()}
        except (UnicodeDecodeError, ValueError):
            return self._page(400, "Refused", "<p class=error>The form does not parse.</p>")
        token = form.get("token", "")
        if not self.origin_ok(headers) or not hmac.compare_digest(token.encode("utf-8"), self.token.encode("utf-8")):
            return self._page(403, "Refused", "<p class=error>This form did not come from this page.</p>")
        cid, label = form.get("case_id", ""), form.get("label", "")
        reason, factor = form.get("reason", ""), form.get("main_factor", "")
        problems = []
        if cid not in self.cases:
            problems.append("no such case")
        if label not in LABELS:
            problems.append("choose keep, drop or needs_advice")
        if not reason.strip():
            problems.append("a reason in your own words is required")
        if factor and factor not in FACTORS:
            problems.append("unknown main factor")
        if problems:
            return self._page(400, "Not saved", f"<p class=error>Not saved: {html.escape('; '.join(problems))}.</p>"
                                                f"<p><a href=\"/case?id={urllib.parse.quote(cid)}\">Back to the case</a></p>")
        rows = self.read_labels()
        rows[cid] = {"case_id": cid, "label": label, "reason": reason, "main_factor": factor,
                     "labeled_on": self.today().isoformat()}
        self.write_labels(rows)
        return 303, dict(self._headers("text/plain; charset=utf-8"), Location="/"), b"saved\n"

    # ------------------------------------------------------------------ pages
    @staticmethod
    def _headers(content_type):
        return {"Content-Type": content_type, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "same-origin",     # not no-referrer: that makes a browser send Origin: null
                "Content-Security-Policy": "default-src 'none'; style-src 'self'; form-action 'self'; "
                                           "base-uri 'none'; frame-ancestors 'none'"}

    def _page(self, status, title, body):
        labels = self.read_labels()
        doc = (f"<!doctype html><html lang=en><head><meta charset=utf-8><title>{html.escape(title)}</title>"
               f"<link rel=stylesheet href=/style.css></head><body>"
               f"<p><b>Blind labeling: the {html.escape(self.set_name)} set.</b> Labeled {len(labels)} of "
               f"{len(self.order)}. <a href=\"/\">Next unlabeled</a></p>{body}</body></html>")
        return status, self._headers("text/html; charset=utf-8"), doc.encode("utf-8")

    def _case_page(self, cid):
        c, e = self.cases[cid], html.escape
        saved = self.read_labels().get(cid)
        saved_html = (f"<p class=saved>Saved: <b>{e(saved['label'])}</b> on {e(saved['labeled_on'])}"
                      f"{' (' + e(saved['main_factor']) + ')' if saved.get('main_factor') else ''}: "
                      f"{e(saved['reason'])}<br>Submitting again replaces it.</p>") if saved else ""
        radios = "".join(f"<label><input type=radio name=label value={v} required> {v}</label> " for v in LABELS)
        factors = "".join(f"<option value={v}>{v}</option>" for v in FACTORS)
        text = c.get("text") or ""
        body = (f"<h1>Case {e(cid)}</h1>{saved_html}"
                f"<p><b>Title:</b> {e(c.get('title', ''))}<br><b>Company:</b> {e(c.get('company', ''))}<br>"
                f"<b>Locations:</b> {e('; '.join(c.get('locations') or [])) or '(none given)'}<br>"
                f"<b>URL (text, not a link):</b> <code>{e(c.get('url', ''))}</code></p>"
                f"<p><b>Full posting text</b> ({len(text)} characters):</p>"
                f"<pre class=text>{e(text) if text else '(no text could be produced for this posting)'}</pre>"
                f"<form method=post action=/label><input type=hidden name=token value=\"{e(self.token)}\">"
                f"<input type=hidden name=case_id value=\"{e(cid)}\">"
                f"<fieldset><legend>My label</legend>{radios}</fieldset>"
                f"<p><label>My reason, in my own words (required):<br><textarea name=reason required></textarea>"
                f"</label></p><p><label>Main factor (optional): <select name=main_factor><option value=\"\">"
                f"(none)</option>{factors}</select></label></p><button type=submit>Save label</button></form>"
                f"<h2>All cases</h2><ol class=cases>{self._case_list()}</ol>"
                f"<p><small>{e(self.data_label)}</small></p>")
        return self._page(200, f"Case {cid}", body)

    def _case_list(self):
        labels = self.read_labels()
        return "".join(f"<li><a href=\"/case?id={urllib.parse.quote(c)}\">{html.escape(c)}</a>"
                       f"{' &#10003;' if c in labels else ''}</li>" for c in self.order)

    def _done_page(self):
        nxt = ("Seal them: <code>python3 -B evaluation/seal.py labels</code>, then commit only "
               "<code>evaluation/heldout/labels.sha256</code>." if self.set_name == "heldout"
               else "Commit <code>evaluation/dev/labels.csv</code> before any tuning (section 3.3, step 2).")
        return self._page(200, "All labeled", f"<h1>All {len(self.order)} cases are labeled.</h1><p>{nxt}</p>"
                                              f"<h2>All cases</h2><ol class=cases>{self._case_list()}</ol>")


def make_server(labeler, host="127.0.0.1"):
    if host != "127.0.0.1":
        raise ValueError("the labeling tool listens on 127.0.0.1 only")

    class Handler(BaseHTTPRequestHandler):
        def _answer(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, MAX_BODY + 1)) if method == "POST" else b""
            status, headers, data = labeler.handle(method, self.path, dict(self.headers.items()), body)
            self.send_response(status)
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._answer("GET")

        def do_POST(self):
            self._answer("POST")

        def log_message(self, fmt, *args):          # no request log: the labels are in the file only
            pass

    return HTTPServer((host, labeler.port), Handler)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Blind labeling (EVALUATION-DESIGN.md section 3.4)")
    ap.add_argument("--set", required=True, choices=["dev", "heldout"])
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    a = ap.parse_args(argv)
    cases, labels = paths_for(a.set)
    if not cases.exists():
        print(f"REFUSED: {cases.relative_to(HERE.parent)} does not exist; run evaluation/draw_sample.py first.",
              file=sys.stderr)
        return 1
    labeler = Labeler(cases, labels, port=a.port)
    server = make_server(labeler)
    where = "the sealed folder" if a.set == "heldout" else str(labels.relative_to(HERE.parent))
    print(f"Labeling the {a.set} set ({len(labeler.order)} cases); labels are written to {where}.")
    print(f"Open http://127.0.0.1:{a.port}/ in a browser. Ctrl-C stops the tool.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
