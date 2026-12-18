"""The local review page: request handling (CONTRACT.md A10, C2.4, C11.1-C11.4).

NEW, written by Claude Code on 2026-12-16 (the request core, JSON) and 2026-12-17 (the HTML pages, in pages.py;
JSON moved to /api/). server.py runs it on 127.0.0.1.

  ReviewApp.handle(method, target, headers, body) -> (status, headers, body)
      GET  /                               dashboard: proposals, shortlist counts, deferred counts (C8.2)
      GET  /proposal?id=..                 one proposal: batches, deferred items with status, skipped and escalated
      GET  /card?proposal_id=..&key=..     the review card and the decision form. The card shown is saved once,
                                           create-only (C3.5); that snapshot is the only thing a GET writes (AM2)
      GET  /shortlist                      the shortlist by status (C7.4), with a revoke form per entry
      GET  /timeline[?run=..]              the agent's runs and each run's timeline
      GET  /evaluation                     evaluation status only (never a held-out case or label)
      GET  /api/card?.., /api/shortlist    the same card and shortlist as JSON (the test harness uses these)
      POST /decide                         one decision: approve, refuse, defer or needs_advice (C4.1)
      POST /revoke                         revoke a shortlist entry (C9.1)
      POST /pause                          pause from the page (C11.4; resuming is command-line only)
  Every request must carry an allowed Host (C11.1). Every POST must also carry an allowed Origin and this
  session's random token (C11.2). For decisions and revocations, the gate reports these failures in the C6.4
  order (after `paused`) and logs them. A POST answers with an HTML result page when the browser asks for HTML
  (Accept: text/html), and with JSON otherwise.

Fixed 2026-12-18 (Claude Code, at Yash's request): the HTML pages were sent with Referrer-Policy: no-referrer.
Under that policy a real browser sends `Origin: null` with a form POST, so the gate refused every form
on the page as bad_origin. The pages now send Referrer-Policy: same-origin, so the browser sends this page's
origin. The Host, Origin and token checks did not change, and `Origin: null` is still refused.
"""
import hmac
import json
import secrets
import urllib.parse

import gate as GATE
import pages as PAGES
import pause as PAUSE
import review_card as CARD

DEFAULT_PORT = 8765
MAX_BODY_BYTES = 64 * 1024
POST_ROUTES = ("/decide", "/revoke", "/pause")
HTML_CSP = ("default-src 'none'; style-src 'self'; form-action 'self'; base-uri 'none'; "
            "frame-ancestors 'none'")
FORM_TYPE = "application/x-www-form-urlencoded"


class ReviewApp:
    def __init__(self, gate, port=DEFAULT_PORT, session_token=None):
        self.gate = gate
        self.port = int(port)
        self.session_token = session_token or secrets.token_urlsafe(32)

    def allowed_hosts(self):
        return {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}

    def allowed_origins(self):
        return {f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}"}

    def request_check(self, headers, form):
        token = form.get("token")
        token_ok = isinstance(token, str) and hmac.compare_digest(token.encode("utf-8"), self.session_token.encode("utf-8"))
        return GATE.RequestCheck(headers.get("host") in self.allowed_hosts(),
                                 headers.get("origin") in self.allowed_origins(), token_ok)

    # ------------------------------------------------------------------ responses
    @staticmethod
    def _json(status, obj, extra=None):
        headers = {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
                   "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "default-src 'none'"}
        headers.update(extra or {})
        return status, headers, (json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")

    @staticmethod
    def _html(status, data, extra=None):
        headers = {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                   "Referrer-Policy": "same-origin",     # not no-referrer: that makes a browser send Origin: null
                   "Content-Security-Policy": HTML_CSP}
        headers.update(extra or {})
        return status, headers, data

    # ------------------------------------------------------------------ views
    def open_card(self, proposal_id, key):
        """C2.4: the card every page shows, from the same data the gate rebuilds. The token goes in the form,
        outside the card and its hash (C3.2)."""
        view = CARD.show_card(self.gate.store, proposal_id, key, self.gate.simulated)
        return view

    # ------------------------------------------------------------------ the one entry point
    def handle(self, method, target, headers, body=b""):
        headers = {str(k).lower(): v for k, v in (headers or {}).items()}
        parts = urllib.parse.urlsplit(target)
        path = parts.path
        q = {k: v[0] for k, v in urllib.parse.parse_qs(parts.query).items()}
        if method == "GET":
            if headers.get("host") not in self.allowed_hosts():
                return self._json(403, {"result": "refused", "reason_code": "bad_host"})
            if path == "/api/card":
                try:
                    view = self.open_card(q.get("proposal_id", ""), q.get("key", ""))
                except CARD.CardError as e:
                    return self._json(404, {"error": str(e)})
                return self._json(200, view)
            if path == "/api/shortlist":
                return self._json(200, self.gate.shortlist_view())
            if path in POST_ROUTES:
                return self._json(405, {"error": "decisions are POST only (C11.2)"}, {"Allow": "POST"})
            return self._page(path, q)
        if method != "POST":
            return self._json(405, {"error": "only GET and POST"}, {"Allow": "GET, POST"})
        if path not in POST_ROUTES:
            return self._json(404, {"error": "not found"})
        if (headers.get("content-type") or "").split(";")[0].strip().lower() != FORM_TYPE:
            return self._json(415, {"error": f"the form must be sent as {FORM_TYPE}"})
        if len(body) > MAX_BODY_BYTES:
            return self._json(413, {"error": "the form is too large"})
        try:
            pairs = urllib.parse.parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=20)
        except (UnicodeDecodeError, ValueError):
            return self._json(400, {"error": "the form does not parse"})
        form = {k: v[0] for k, v in pairs.items()}
        check = self.request_check(headers, form)
        try:
            if path == "/decide":
                outcome = self.gate.submit(check, form.get("proposal_id"), form.get("posting_key"), form.get("card_hash"),
                                           form.get("proposal_fingerprint"), form.get("decision"),
                                           form.get("reason", ""), form.get("approver"))
            elif path == "/revoke":
                outcome = self.gate.revoke(check, form.get("posting_key"), form.get("reason", ""), form.get("approver"))
            else:
                outcome = self._pause(check, form)
        except GATE.GateError as e:
            outcome = GATE.Outcome("refused", None, str(e))
            if "text/html" not in (headers.get("accept") or ""):
                return self._json(400, {"error": str(e)})
        if "text/html" in (headers.get("accept") or ""):
            back = (f"/card?{PAGES.q(proposal_id=form.get('proposal_id', ''), key=form.get('posting_key', ''))}"
                    if path == "/decide" else "/shortlist" if path == "/revoke" else "/")
            return self._html(200, PAGES.result_page(self.gate, self.session_token, outcome.as_dict(), back, self.gate.clock()))
        return self._json(200, outcome.as_dict())

    def _page(self, path, q):
        """The HTML pages (pages.py). Reading only, except the card snapshot (AM2)."""
        g, t, now = self.gate, self.session_token, self.gate.clock()
        if path == "/style.css":
            return 200, {"Content-Type": "text/css; charset=utf-8", "Cache-Control": "no-store",
                         "X-Content-Type-Options": "nosniff"}, PAGES.CSS
        if path == "/":
            return self._html(200, PAGES.dashboard(g, t, now))
        if path == "/proposal":
            try:
                prop = CARD.load_proposal(g.store, q.get("id", ""))
            except CARD.CardError as e:
                return self._html(404, PAGES.error_page(g, t, "Not found", str(e), now))
            return self._html(200, PAGES.proposal_page(g, t, prop, now))
        if path == "/card":
            try:
                view = self.open_card(q.get("proposal_id", ""), q.get("key", ""))
            except CARD.CardError as e:
                return self._html(404, PAGES.error_page(g, t, "No such card", str(e), now))
            return self._html(200, PAGES.card_page(g, t, view, now))
        if path == "/shortlist":
            return self._html(200, PAGES.shortlist_page(g, t, now))
        if path == "/timeline":
            page = PAGES.timeline_page(g, t, now, q.get("run"))
            return self._html(200, page) if page else self._html(404, PAGES.error_page(g, t, "Not found", "no such run", now))
        if path == "/evaluation":
            return self._html(200, PAGES.evaluation_page(g, t, now))
        return self._html(404, PAGES.error_page(g, t, "Not found", "not found", now))

    def _pause(self, check, form):
        fails = check.failures()
        if fails:
            return GATE.Outcome("refused", fails[0][0], fails[0][1], [c for c, _ in fails])
        try:
            PAUSE.pause(form.get("by") or "", form.get("reason", ""), root=self.gate.root,
                        now=GATE.iso(self.gate.clock()), via="review_page")
        except PAUSE.PauseRefused as e:
            return GATE.Outcome("refused", e.code, str(e))
        return GATE.Outcome("recorded", None, "paused from the review page")
