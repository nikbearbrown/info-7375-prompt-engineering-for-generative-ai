"""CONTRACT-FINAL.md item 3 and task C: a local review page (python -m agent5 review-page --proposal ...).

Standard library only, 127.0.0.1 only, no internet. It shows each batch entry's full posting text with
evidence quotes highlighted, and the essentials up front (location, seniority/years, sponsorship text,
skills evidence). Opening a posting is optional; the page records which postings were opened and for how
long, as information only. Approve / Refuse / Defer call the same gate functions as the CLI, and the
decision records the batch fingerprint shown on the page plus the open/time records.

Written before the code. CONSTRUCTED memory and run, SIMULATED decisions; the server tests talk to
127.0.0.1 only.
"""
import json
import threading
import urllib.error
import urllib.parse
import urllib.request
import unittest

from tests.test_final_apply_recheck import (NOW, RUN_ID, TEXT, Base, cli, gh_job)

YEARS_TEXT = ("<p>You have 2+ years of experience with Python and SQL. Visa sponsorship is available: "
              "we sponsor visas.</p>" + TEXT)
# Double-escaped, as Greenhouse sends a literal "<script>" written in a posting: agent3.filter.strip_html
# unescapes twice, so the text the page shows contains "<script>" and must be escaped there.
SCRIPTY = TEXT + "<p>&amp;lt;script&amp;gt;alert(1)&amp;lt;/script&amp;gt; and Tableau.</p>"


def page_mod():
    import importlib
    return importlib.import_module("agent5.review_page")


class Page(Base):
    GH = {"faire": [gh_job(101, "Data Analyst", content=YEARS_TEXT), gh_job(102, "Senior Data Scientist", content=SCRIPTY)],
          "instacart": [gh_job(201, "Analytics Engineer", "United States - Remote")]}

    def setUp(self):
        super().setUp()
        self.rp = page_mod()
        self.app = self.rp.ReviewApp(self.root, self.proposal, token="t0k3n")

    def html(self):
        return self.app.render()


class Render(Page):
    def test_the_fingerprint_and_the_prefix_to_type_are_shown(self):
        html = self.html()
        self.assertIn(self.fp, html)
        self.assertIn(self.fp[:12], html)

    def test_every_batch_entry_has_its_essentials_before_its_full_text(self):
        html = self.html()
        for key in self.batch_keys:
            start = html.index(f'data-key="{key}"')
            essentials = html.index("Essentials", start)
            full = html.index("<details", start)
            self.assertLess(essentials, full, key)
        for word in ("Location", "Seniority / years", "Sponsorship text", "Skills evidence"):
            self.assertIn(word, html)

    def test_essentials_carry_the_posting_s_own_words(self):
        html = self.html()
        self.assertIn("Boston, MA", html)
        self.assertIn("2+ years", html)
        self.assertIn("we sponsor visas", html)
        self.assertIn("Senior", html)                       # seniority word in the title
        self.assertIn("Python", html)

    def test_evidence_quotes_are_highlighted_and_text_is_escaped(self):
        html = self.html()
        self.assertIn("<mark>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert", html)

    def test_the_page_loads_nothing_from_the_internet(self):
        html = self.html().lower()
        for bad in ("<script src", "<link", "@import", "<img", "<iframe", "src=\"http", "href=\"http"):
            self.assertNotIn(bad, html)


class Server(Page):
    def setUp(self):
        super().setUp()
        self.server = self.rp.make_server(self.app, host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, path, data=None, host=None, ctype="application/x-www-form-urlencoded"):
        url = f"http://127.0.0.1:{self.port}{path}"
        body = None if data is None else (json.dumps(data) if ctype == "application/json"
                                          else urllib.parse.urlencode(data)).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST" if data is not None else "GET")
        if data is not None:
            req.add_header("Content-Type", ctype)
        if host:
            req.add_header("Host", host)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    def view(self, key, seconds):
        return self.request("/view", {"token": "t0k3n", "key": key, "opened_at": "2099-01-01T12:10:00+00:00",
                                      "seconds": seconds}, ctype="application/json")

    def decide(self, **fields):
        form = {"token": "t0k3n", "shown_fingerprint": self.fp, "by": "Nishant U"} | fields
        return self.request("/decide", form)

    def decision(self, did):
        return json.loads((self.root / "approved" / "decisions" / f"{did}.json").read_text(encoding="utf-8"))

    def outcomes(self):
        path = self.root / "approved" / "outcomes.jsonl"
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def test_the_page_is_served_on_127_0_0_1(self):
        status, html = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(self.fp, html)

    def test_only_127_0_0_1_can_be_bound(self):
        for host in ("0.0.0.0", "", "192.168.1.5", "localhost"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                self.rp.make_server(self.app, host=host, port=0)

    def test_approve_records_the_same_decision_as_the_cli_plus_the_page_records(self):
        self.assertEqual(self.view("greenhouse:faire:101", 42.5)[0], 200)
        status, _ = self.decide(action="approve", decision_id="d-page", typed_prefix=self.fp[:12])
        self.assertEqual(status, 200)
        d = self.decision("d-page")
        self.assertEqual((d["approved"], d["approver"], d["typed_prefix"], d["fingerprint"]),
                         (True, "Nishant U", self.fp[:12], self.fp))
        self.assertEqual(d["page_fingerprint"], self.fp)
        self.assertEqual(d["shown_on"], "review-page")
        self.assertEqual(d["views"], [{"key": "greenhouse:faire:101", "opened_at": "2099-01-01T12:10:00+00:00",
                                       "seconds": 42.5}])
        self.assertEqual(d["opened_keys"], ["greenhouse:faire:101"])
        cli_like = self.decision("d-1")             # recorded by `approve` in setUp
        for field in ("approved", "approver", "fingerprint", "proposal_fingerprint", "run_id", "budget", "batch_keys"):
            self.assertEqual(d[field], cli_like[field], field)

    def test_opening_postings_is_optional(self):
        status, _ = self.decide(action="approve", decision_id="d-page", typed_prefix=self.fp[:12])
        self.assertEqual(status, 200)
        self.assertEqual((self.decision("d-page")["views"], self.decision("d-page")["opened_keys"]), ([], []))

    def test_a_page_approval_goes_through_apply_like_any_other(self):
        self.decide(action="approve", decision_id="d-page", typed_prefix=self.fp[:12])
        code, out, msg = cli(self.root, "apply", "--decision", "d-page", "--now", NOW.isoformat(),
                             "--recheck-replay", str(self.manifest()))
        self.assertEqual(code, 0, (out, msg))

    def test_refuse_and_defer_go_to_the_gate_record_with_the_page_records(self):
        self.view("greenhouse:instacart:201", 3)
        status, _ = self.decide(action="refuse", reason="not for me")
        self.assertEqual(status, 200)
        rec = self.outcomes()[-1]
        self.assertEqual((rec["outcome"], rec["decided_by"], rec["reason"]), ("refuse", "Nishant U", "not for me"))
        self.assertEqual(rec["batch_fingerprint"], self.fp)
        self.assertEqual(rec["page_fingerprint"], self.fp)
        self.assertEqual(rec["opened_keys"], ["greenhouse:instacart:201"])

    def test_defer_needs_its_fields(self):
        status, _ = self.decide(action="defer", condition="", checker="me", by_date="2099-01-05")
        self.assertEqual(status, 400)
        status, _ = self.decide(action="defer", condition="after the career fair", checker="Nishant U",
                                by_date="2099-01-05")
        self.assertEqual(status, 200)
        self.assertEqual(self.outcomes()[-1]["outcome"], "defer")

    def test_one_decision_per_page(self):
        self.decide(action="refuse", reason="no")
        status, _ = self.decide(action="refuse", reason="again")
        self.assertEqual(status, 409)

    def test_a_proposal_changed_after_the_page_was_shown_is_refused(self):
        p = json.loads(self.proposal.read_text(encoding="utf-8"))
        p["entries"][0]["title"] = "Something else"
        self.proposal.write_text(json.dumps(p), encoding="utf-8")
        status, _ = self.decide(action="approve", decision_id="d-page", typed_prefix=self.fp[:12])
        self.assertEqual(status, 409)
        self.assertFalse((self.root / "approved" / "decisions" / "d-page.json").exists())

    def test_requests_without_the_token_or_with_a_foreign_host_are_refused(self):
        status, _ = self.request("/decide", {"token": "wrong", "shown_fingerprint": self.fp, "by": "Nishant U",
                                             "action": "refuse", "reason": "x"})
        self.assertEqual(status, 403)
        status, _ = self.request("/", host="evil.example")
        self.assertEqual(status, 403)
        self.assertFalse(any(r.get("outcome") == "refuse" for r in self.outcomes()) if
                         (self.root / "approved" / "outcomes.jsonl").exists() else False)

    def test_only_nishant_u_may_decide(self):
        status, _ = self.decide(action="refuse", reason="x", by="Someone Else")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
