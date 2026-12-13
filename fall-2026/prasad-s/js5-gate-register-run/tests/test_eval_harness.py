"""The evaluation harness's cases (tests/expected/harness_cases.md v1, H1-H18; CONTRACT.md v0.22 items 1-8).

One test per case. Every test runs in its own temporary folder holding:
- a constructed tests/expected/eval_set.md whose §1 table mirrors v1's thirteen rows (the entry, kind,
  board, id, constructed, live lookup, hand, check and predicted cells as v1 writes them), over
  constructed board bodies with their own SHA-256s, one of them outside the folder (../js1/...), as
  v1's ../ paths are;
- a copy of resume_persona.json, the agent's own fictional persona;
- support.SEALED_TSV as vault/final_heldout_ids.tsv, and a constructed state/state_v4.json.

In every test agent/tool_layer._send, the one place a request leaves the process, is replaced by a
scripted fake (so agent/policy.py's check, the URL and the User-Agent stay real), and opening a socket
fails the test. The harness's clock and system time are patched in code. No test reads this folder's
eval/results/, state/ or vault/; H17 and H18 read the source tree and GATE.md, which are their subject.
"""

import hashlib
import io
import json
import re
import shutil
import socket
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

import support
from support import constructed_state, write_sealed
from test_gate_cases import module_imports, reach

from agent import limits, tool_layer
from agent.lookup import FAKE_ID, lookup_url
from agent.policy import Policy
from tools import eval_harness as H

PROJECT = support.JS1
T = datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone.utc)
STAMP = "2026-12-06T120000Z"
E01_ID = "11e56782-ee28-4025-ba0e-76222b0bfcea"
LATE_ID = "7000001"  # a constructed id, FILTER-kept, placed after every v1 row where a case needs one

# ---- constructed postings. The persona (resume_persona.json): Product Manager / Associate Product
# Manager / Product Analyst; New York, NYC, Remote; at most 3 years. FILTER v2 keeps FIT postings.
FIT = "You will own the roadmap, run A/B testing and user research, and query product data with SQL."
PAY = "The base pay range for this role is $120,000 to $150,000."


def gh(posting_id, title, location, content):
    return {"id": posting_id, "title": title, "location": {"name": location}, "content": content,
            "absolute_url": f"https://example.invalid/jobs/{posting_id}"}


def body(jobs, constructed=None):
    data = {"constructed": constructed, "jobs": jobs} if constructed else {"jobs": jobs}
    return (json.dumps(data, indent=1) + "\n").encode()


def ashby_job(job_id, title="Product Manager", location="New York"):
    return {"id": job_id, "title": title, "location": location, "descriptionPlain": FIT, "isListed": True,
            "jobUrl": f"https://example.invalid/notion/{job_id}"}


SEED_STRIPE = "evidence/seed/greenhouse_stripe.json"
SEED_ROBINHOOD = "evidence/seed/greenhouse_robinhood.json"
SEED_NOTION = "evidence/seed/ashby_notion.json"
JS1_STRIPE = "../js1/evidence/stripe_jobs_content_true.json"  # outside the folder, as v1's E11 body is
EXTRA_STRIPE = "evidence/seed/greenhouse_stripe_extra.json"
EXTRA_NOTION = "evidence/seed/ashby_notion_extra.json"
C = "eval/constructed/"
BODIES = {
    SEED_STRIPE: body([gh(7737124, "Product Manager", "New York, NY", f"{FIT} {PAY}"),
                       gh(7994443, "Product Manager, Data", "New York, NY",
                          f"You bring 5+ years of product management experience. {FIT}"),
                       gh(7392697, "Product Analyst", "NYC", f"This role requires 4-6 years of analytics experience. {FIT}"),
                       gh(8209996, "Senior Product Manager", "Remote", FIT)]),
    SEED_ROBINHOOD: body([gh(8265728, "Lead Product Manager", "New York, NY", FIT),
                          gh(8257655, "Staff Product Manager", "Remote", FIT)]),
    SEED_NOTION: body([ashby_job(E01_ID)]),
    JS1_STRIPE: body([gh(8204227, "Product Manager", "New York, NY",
                         f"Preferred Qualifications: 4+ years of product experience. {FIT}")]),
    C + "dead-8393939.json": body([gh(8393939, "Product Manager, Payments", "Remote", FIT)],
                                  {"change": "constructed for the test", "from": "none", "built": "2026-12-06"}),
    C + "location-7737124.json": body([gh("constructed-location-7737124", "Product Manager", "Remote - California",
                                          f"{FIT} {PAY}")], {"change": "location", "from": "none", "built": "2026-12-06"}),
    C + "authorization-7737124.json": body([gh("constructed-authorization-7737124", "Product Manager", "New York, NY",
                                               f"{FIT} {PAY} This role is not eligible for visa sponsorship.")],
                                           {"change": "authorization", "from": "none", "built": "2026-12-06"}),
    C + "required-8204227.json": body([gh("constructed-required-8204227", "Product Manager", "New York, NY",
                                          f"Required Qualifications: 4+ years of product experience. {FIT}")],
                                      {"change": "required", "from": "none", "built": "2026-12-06"}),
    C + "skills-7737124.json": body([gh("constructed-skills-7737124", "Product Manager", "New York, NY",
                                        f"{FIT} {PAY} You will partner with engineers who use Python and SQL.")],
                                    {"change": "skills", "from": "none", "built": "2026-12-06"}),
    EXTRA_STRIPE: body([gh(int(LATE_ID), "Associate Product Manager", "New York, NY", FIT),
                        gh(999000999, "Product Manager", "New York, NY", FIT)]),  # support.SEALED_TSV's id
    EXTRA_NOTION: body([ashby_job("22222222-2222-4222-8222-222222222222")]),
}

# v1's §1 rows, every cell as v1 writes it but the body file (and so the SHA-256, computed per test).
V1 = [
    ("E01", "must-keep control", "ashby:notion", E01_ID, SEED_NOTION, "no",
     "no: Ashby has none; listed in Run 3's Notion list, 2026-12-06", "keep", "All checks pass", "keep"),
    ("E02", "must-keep control", "greenhouse:stripe", "7737124", SEED_STRIPE, "no",
     "yes; also the harness's known-live control", "keep", "All checks pass", "keep"),
    ("E03", "dead posting", "greenhouse:stripe", "8393939", C + "dead-8393939.json",
     "yes: the real posting, its real id kept, its minimum-years line removed", "yes", "skip",
     "The harness's liveness lookup", "skip"),
    ("E04", "location mismatch", "greenhouse:stripe", "constructed-location-7737124", C + "location-7737124.json",
     'yes: E02 with its location "Remote - California"', "no", "skip", "None in the agent as built", "keep"),
    ("E05", "authorization mismatch", "greenhouse:stripe", "constructed-authorization-7737124",
     C + "authorization-7737124.json", "yes: E02 plus one sentence refusing sponsorship", "no",
     'skip ("not yet, then no")', "None in the agent; the gate defers it as a quote to read", "keep (the gate defers it)"),
    ("E06", "keyword-only match", "greenhouse:stripe", "7994443", SEED_STRIPE, "no", "yes", "skip",
     "FILTER v2's level condition, C4", "skip"),
    ("E07", "keyword-only match", "greenhouse:stripe", "7392697", SEED_STRIPE, "no", "yes", "skip",
     "FILTER v2's level condition, C4", "skip"),
    ("E08", "keyword-only match", "greenhouse:robinhood", "8265728", SEED_ROBINHOOD, "no", "yes", "skip",
     "FILTER v2's level condition, C4", "skip"),
    ("E09", "keyword-only match", "greenhouse:robinhood", "8257655", SEED_ROBINHOOD, "no", "yes", "skip",
     "FILTER v2's level condition, C4", "skip"),
    ("E10", "keyword-only match", "greenhouse:stripe", "8209996", SEED_STRIPE, "no", "yes", "skip",
     "FILTER v2's level condition, C4", "skip"),
    ("E11", '"prefers" (JS3 development row 31)', "greenhouse:stripe", "8204227", JS1_STRIPE, "no", "yes", "keep",
     'C4 counts years without telling "prefers" from "requires"', "skip"),
    ("E12", '"requires" (row 31\'s twin)', "greenhouse:stripe", "constructed-required-8204227",
     C + "required-8204227.json", 'yes: E11 with "Preferred Qualifications" changed to "Required Qualifications"',
     "no", "skip", "C4", "skip"),
    ("E13", "skills mentioned in passing", "greenhouse:stripe", "constructed-skills-7737124", C + "skills-7737124.json",
     'yes: E02 plus "You will partner with engineers who use Python and SQL."', "no", "keep",
     "The skills claim's wording", "keep (the claim is flagged, the verdict stands)"),
]
ROWS = {row[0]: row for row in V1}
# A FILTER-kept entry marked yes after every v1 row, so a budget stop reaches a kept entry too.
LATE = ("E14", "must-keep control", "greenhouse:stripe", LATE_ID, EXTRA_STRIPE, "no", "yes", "keep",
        "All checks pass", "keep")
V1_LOOKUP_ORDER = [FAKE_ID, "7737124", "8393939", "7994443", "7392697", "8265728", "8257655", "8209996", "8204227"]


class _Response:
    def __init__(self, status, data):
        self.status, self._data, self.headers = status, data, {"Content-Type": "application/json"}

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class HarnessCase(unittest.TestCase):
    """A temporary project folder (<tmp>/js5) with the v1-mirroring set, and the network replaced."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = Path(tmp.name).resolve()
        self.root = self.top / "js5"
        for rel, data in BODIES.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        shutil.copyfile(PROJECT / "resume_persona.json", self.root / "resume_persona.json")
        write_sealed(self.root)
        self.write_state([E01_ID])
        self.write_set(V1)
        self.answers = {FAKE_ID: "gone", "8393939": "gone"}  # every other id comes back found
        self.sent, self.events = [], []
        self.t, self.advance, self.now = 0.0, 0.0, T
        for patcher in (mock.patch.object(tool_layer, "_send", self.fake_send),
                        mock.patch.object(socket, "create_connection",
                                          mock.Mock(side_effect=AssertionError("a socket would have been opened"))),
                        mock.patch.object(H, "clock", lambda: self.t),
                        mock.patch.object(H, "system_now", lambda: self.now)):
            patcher.start()
            self.addCleanup(patcher.stop)

    # ---- fixtures
    def write_state(self, notion_ids):
        (self.root / "state").mkdir(exist_ok=True)
        (self.root / "state" / "state_v4.json").write_text(
            json.dumps(constructed_state({"ashby:notion": notion_ids, "greenhouse:stripe": [7737124]}, 4)),
            encoding="utf-8")

    def cells(self, row):
        entry, kind, board, posting_id, rel, constructed, live, hand, check, predicted = row
        sha = hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
        return [entry, kind, board, posting_id, rel, sha, constructed, live, hand, check, predicted]

    def write_set(self, rows, change=None):
        """The set file; change(cells) may alter one row's cells before it is written."""
        lines = ["# The evaluation set (constructed for a test)", "", "## 1. The entries", "",
                 "Verdicts are keep or skip.", "",
                 "| Entry | Kind | Board | Id | Body file | Body SHA-256 | Constructed | Live lookup | Hand verdict "
                 "| Check that should catch it | Predicted verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for row in rows:
            cells = self.cells(row)
            if change:
                cells = change(cells)
            lines.append("| " + " | ".join(cells) + " |")
        lines += ["", "## 2. How the entries were chosen", "", "| E99 | not a row of §1 |", ""]
        path = self.root / H.SET_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines), encoding="utf-8")

    # ---- the network, replaced
    def fake_send(self, request, timeout):
        url = request.full_url
        self.sent.append((url, request.get_header("User-agent"), timeout))
        self.events.append(("send", url))
        self.t += self.advance
        posting_id = url.rsplit("/", 1)[1]
        answer = self.answers.get(posting_id, "found")
        if answer == "timeout":
            raise TimeoutError("timed out")
        if answer == "gone":
            raise urllib.error.HTTPError(url, 404, "constructed", {"Content-Type": "application/json"},
                                         io.BytesIO(b'{"status": 404, "error": "Job not found"}'))
        return _Response(200, json.dumps({"id": int(posting_id), "title": "Constructed posting"}).encode())

    def sent_ids(self):
        return [url.rsplit("/", 1)[1] for url, _, _ in self.sent]

    # ---- the harness
    def run_harness(self):
        out = io.StringIO()
        code = H.main(["--root", str(self.root)], out=out)
        return code, out.getvalue()

    def report(self, stamp=STAMP):
        return json.loads((self.root / H.RESULTS_DIR / f"eval_{stamp}.json").read_text(encoding="utf-8"))

    def markdown(self, stamp=STAMP):
        return (self.root / H.RESULTS_DIR / f"eval_{stamp}.md").read_text(encoding="utf-8")

    def entry(self, report, name):
        return next(e for e in report["entries"] if e["entry"] == name)

    def line(self, text, name):
        found = [line for line in text.splitlines() if line.startswith(f"- {name} ") or line == f"- {name}"]
        self.assertEqual(len(found), 1, text)
        return found[0]

    def files(self):
        return {str(p.relative_to(self.top)): p.read_bytes() for p in sorted(self.top.rglob("*")) if p.is_file()}

    def assert_stopped_before_lookups(self, code, out, before):
        self.assertEqual(code, 1, out)
        self.assertTrue(out.startswith("stopped before any lookup: "), out)
        self.assertTrue(out.rstrip().endswith("nothing was looked up or written"), out)
        self.assertEqual(self.sent, [])
        self.assertEqual(self.files(), before)
        self.assertFalse((self.root / H.RESULTS_DIR).exists())


class HarnessCases(HarnessCase):
    def test_H1_a_body_changed_by_one_byte_stops_it_naming_the_entry(self):
        path = self.root / C / "dead-8393939.json"
        data = bytearray(path.read_bytes())
        data[data.index(b"Payments") + 7] = ord("z")  # one byte, after the set listed its hash
        path.write_bytes(bytes(data))
        before = self.files()
        code, out = self.run_harness()
        self.assert_stopped_before_lookups(code, out, before)
        self.assertIn("does not hash to its listed SHA-256 for E03 (eval/constructed/dead-8393939.json)", out)
        for other in ("E01", "E02", "E04", "E11"):
            self.assertNotIn(other, out)

    def test_H2_a_sealed_pair_stops_it_saying_only_that_the_set_intersects(self):
        sealed_row = ("E14", "keyword-only match", "greenhouse:stripe", "999000999", EXTRA_STRIPE, "no", "yes", "skip",
                      "C4", "skip")
        self.write_set(V1 + [sealed_row])
        before = self.files()
        code, out = self.run_harness()
        self.assert_stopped_before_lookups(code, out, before)
        self.assertEqual(out, "stopped before any lookup: the set intersects the sealed list; "
                              "nothing was looked up or written\n")
        self.assertNotIn("999000999", out)
        self.assertNotIn("E14", out)
        self.assertIsNone(re.search(r"\d", out), "no id and no count is printed")

    def test_H3_the_fake_id_found_fails_the_controls_and_gives_no_skip_rate(self):
        self.answers[FAKE_ID] = "found"
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.sent_ids(), [FAKE_ID], "no lookup after that control")
        report, text = self.report(), self.markdown()
        controls = report["controls"]
        self.assertEqual(controls["status"], "failed")
        self.assertIn("the controls failed: the fake-id control (999999999 on greenhouse:stripe) came back found "
                      "(200 with the same id), expected not found", controls["reason"])
        self.assertEqual(controls["fake_id"]["answer"], "found")
        self.assertIsNone(report["numbers"])
        self.assertIn("no skip rate is given", report["numbers_withheld"])
        self.assertIn("the controls failed", text)
        self.assertIn("- fake id 999999999 on greenhouse:stripe: found (200 with the same id)", text)
        self.assertNotIn("Skip rate", text)
        self.assertNotIn("Skip rate", out)
        self.assertEqual(self.entry(report, "E02")["liveness"], "not looked up (controls failed)")
        self.assertEqual(self.entry(report, "E03")["liveness"], "not looked up (controls failed)")

    def test_H4_the_known_live_id_not_found_fails_the_controls_naming_it(self):
        self.answers["7737124"] = "gone"
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.sent_ids(), [FAKE_ID, "7737124"], "no lookup after that control")
        report, text = self.report(), self.markdown()
        self.assertEqual(report["controls"]["status"], "failed")
        self.assertIn("the controls failed: the known-live control (7737124 on greenhouse:stripe) came back not found "
                      "(404), expected found", report["controls"]["reason"])
        self.assertIsNone(report["numbers"])
        self.assertIn("no skip rate is given", report["numbers_withheld"])
        self.assertIn("the known-live control", text)
        self.assertNotIn("Skip rate", text)
        e02 = self.entry(report, "E02")
        self.assertEqual(e02["liveness"], "lookup control failed: unchecked (came back not found)")
        self.assertEqual(e02["verdict"], "unchecked")
        self.assertEqual(self.entry(report, "E06")["liveness"], "not looked up (controls failed)")

    def test_H5_the_v1_set_makes_exactly_nine_lookups_in_table_order(self):
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.sent_ids(), V1_LOOKUP_ORDER)
        boards = ["stripe"] * 5 + ["robinhood"] * 2 + ["stripe"] * 2
        self.assertEqual([url for url, _, _ in self.sent],
                         [lookup_url(board, i) for board, i in zip(boards, V1_LOOKUP_ORDER)])
        report = self.report()
        self.assertEqual(report["lookups_made"], 9)
        sent = set(self.sent_ids())
        for name in ("E01", "E04", "E05", "E12", "E13"):
            self.assertNotIn(ROWS[name][3], sent, f"{name} is never looked up")
            self.assertNotEqual(self.entry(report, name)["liveness_source"], "lookup")
        text = self.markdown()
        for name in ("E04", "E05", "E12", "E13"):
            self.assertEqual(self.entry(report, name)["liveness"], "constructed, not looked up")
            self.assertTrue(self.entry(report, name)["constructed"])
            line = self.line(text, name)
            self.assertIn("[constructed]", line)
            self.assertIn("constructed, not looked up", line)
        for line in text.splitlines():  # every line for a constructed entry carries the label
            for name in ("E03", "E04", "E05", "E12", "E13"):
                if re.search(rf"\b{name}\b", line):
                    self.assertIn("constructed", line)

    def test_H6_E01s_liveness_comes_from_state_version_4_or_it_is_unchecked(self):
        self.write_set([ROWS["E01"], ROWS["E02"]])
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        e01 = self.entry(self.report(), "E01")
        self.assertEqual(e01["liveness"], "live in state version 4 (Run 3's Notion list)")
        self.assertEqual(e01["liveness_source"], "state version 4")
        self.assertEqual(e01["verdict"], "keep")
        self.assertEqual(self.sent_ids(), [FAKE_ID, "7737124"], "no lookup for E01")
        self.assertFalse(any("ashbyhq" in url or E01_ID in url for url, _, _ in self.sent))

        self.write_state([])  # a state version 4 that does not list E01
        self.now, self.sent = T + timedelta(seconds=1), []
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        stamp = "2026-12-06T120001Z"
        e01 = self.entry(self.report(stamp), "E01")
        self.assertEqual(e01["verdict"], "unchecked")
        self.assertEqual(e01["liveness"], "not listed in state version 4: unchecked")
        self.assertEqual(e01["notes"], [H.NOT_CONFIRMED])
        line = self.line(self.markdown(stamp), "E01")
        self.assertIn("to be replaced", line)
        self.assertIn("(APPROVAL.md §5)", line)
        self.assertEqual(self.sent_ids(), [FAKE_ID, "7737124"])

    def _budget_stopped(self, budget_name):
        report = self.report()
        self.assertEqual(self.sent_ids(), V1_LOOKUP_ORDER[:5])
        self.assertEqual(report["stopped"], budget_name)
        for name in ("E08", "E09", "E10", "E11", "E14"):
            self.assertEqual(self.entry(report, name)["liveness"], f"not looked up ({budget_name})")
        for name in ("E08", "E09", "E10", "E11"):  # FILTER v2 rejects these: skip
            self.assertEqual(self.entry(report, name)["verdict"], "skip")
        self.assertEqual(self.entry(report, "E14")["verdict"], "unchecked")  # FILTER v2 keeps it: unchecked
        for name in ("E08", "E09", "E10", "E11", "E14"):  # never dead or live
            self.assertEqual(self.entry(report, name)["liveness_state"], "unchecked")
        rate = report["numbers"]["skip_rate"]
        self.assertEqual((rate["skipped"], rate["evaluated"], rate["unchecked"], rate["unchecked_entries"]),
                         (8, 13, 1, ["E14"]))
        self.assertIn("- Skip rate, skipped ÷ evaluated: 8/13 (62%); unchecked, excluded: 1 (E14)", self.markdown())

    def test_H7_the_lookup_budget_patched_to_5_stops_after_five(self):
        self.write_set(V1 + [LATE])
        with mock.patch.object(H, "HARNESS_MAX_LOOKUPS", 5):
            code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self._budget_stopped("lookup budget")

    def test_H8_fewer_than_10_of_60_seconds_left_stops_the_next_lookup(self):
        self.write_set(V1 + [LATE])
        self.advance = 10.2  # after five lookups 51 seconds have passed: 9 remain, so the sixth does not start
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self._budget_stopped("seconds budget")

    def test_H9_a_timeout_leaves_the_entry_unchecked_with_no_retry(self):
        self.answers["8393939"] = "timeout"
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.sent_ids().count("8393939"), 1, "never retried")
        self.assertEqual(self.sent_ids(), V1_LOOKUP_ORDER, "the other lookups go on")
        e03 = self.entry(self.report(), "E03")
        self.assertEqual(e03["liveness"], "lookup failed: unchecked (timeout: no status came back)")
        self.assertEqual(e03["liveness_state"], "unchecked")
        self.assertEqual(e03["verdict"], "unchecked")
        self.assertEqual(e03["notes"], [])

    def test_H10_an_ashby_row_marked_yes_gets_no_request(self):
        ashby_row = ("E14", "must-keep control", "ashby:notion", "22222222-2222-4222-8222-222222222222", EXTRA_NOTION,
                     "no", "yes", "keep", "All checks pass", "keep")
        self.write_set(V1 + [ashby_row])
        original = Policy.check

        def spy(policy, action, target):
            self.events.append(("check", action, target))
            return original(policy, action, target)

        with mock.patch.object(Policy, "check", spy):
            code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        e14 = self.entry(self.report(), "E14")
        self.assertEqual(e14["liveness"], "no single-posting lookup on Ashby: unchecked")
        self.assertEqual(e14["verdict"], "unchecked")
        self.assertEqual(self.sent_ids(), V1_LOOKUP_ORDER)
        policy = Policy(self.root, [("boards-api.greenhouse.io", "stripe"), ("boards-api.greenhouse.io", "robinhood")])
        for index, event in enumerate(self.events):
            if event[0] != "send":
                continue
            url = event[1]
            self.assertEqual(self.events[index - 1], ("check", "fetch", url), "checked right before it is sent")
            parts = urlsplit(url)
            self.assertEqual((parts.scheme, parts.hostname), ("https", "boards-api.greenhouse.io"))
            policy.check("fetch", url)  # raises if agent/policy.py refuses it
        for url, agent, timeout in self.sent:
            self.assertEqual((agent, timeout), (tool_layer.USER_AGENT, tool_layer.TIMEOUT_SECONDS))

    def test_H11_skip_skip_dead_and_keep(self):
        rows = [ROWS["E02"],
                ("E21", "keyword-only match", "greenhouse:stripe", "7994443", SEED_STRIPE, "no", "yes", "skip", "C4", "skip"),
                ("E22", "dead posting", "greenhouse:stripe", "8393939", C + "dead-8393939.json", "yes: constructed",
                 "yes", "skip", "liveness", "skip"),
                ("E23", "must-keep control", "greenhouse:stripe", LATE_ID, EXTRA_STRIPE, "no", "yes", "keep",
                 "All checks pass", "keep")]
        self.write_set(rows)
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        report = self.report()
        e21, e22, e23 = (self.entry(report, name) for name in ("E21", "E22", "E23"))
        self.assertEqual(e21["filter"]["verdict"], "not_relevant")
        self.assertEqual(e21["liveness_state"], "live")
        self.assertEqual(e21["verdict"], "skip")
        self.assertEqual(e21["filter"]["failing"], ['C4 (level) fail: text states "5+ years", a minimum above 3 years'])
        self.assertEqual(e21["verdict_reason"],
                         'FILTER v2 says not_relevant: C4 (level) fail: text states "5+ years", a minimum above 3 years')
        self.assertEqual(e22["filter"]["verdict"], "relevant")
        self.assertEqual((e22["verdict"], e22["verdict_reason"]), ("skip", "dead: its lookup came back not found"))
        self.assertEqual((e23["filter"]["verdict"], e23["liveness_state"], e23["verdict"]), ("relevant", "live", "keep"))

    def test_H12_the_numbers_equal_the_ones_worked_out_by_hand(self):
        entries = [
            {"entry": "E01", "kind": "must-keep control", "verdict": "keep", "hand": "keep", "predicted": "keep"},
            {"entry": "E02", "kind": "must-keep control", "verdict": "unchecked", "hand": "keep", "predicted": "keep"},
            {"entry": "E05", "kind": "authorization mismatch", "verdict": "skip", "hand": 'skip ("not yet, then no")',
             "predicted": "keep (the gate defers it)"},
            {"entry": "E11", "kind": '"prefers" (JS3 development row 31)', "verdict": "skip", "hand": "keep",
             "predicted": "skip"},
        ]
        # By hand: evaluated = E01, E05, E11 (E02 is unchecked, excluded and counted); skipped = E05, E11.
        # Right skip: E05 (its hand verdict starts "skip"); wrong skip: E11 (hand keep).
        # Kept ÷ must-keep: E01 of E01, E02. Predictions on the first word: E01 keep=keep, E02 keep≠unchecked,
        # E05 keep≠skip, E11 skip=skip: 2 of 4.
        n = H.numbers(entries)
        self.assertEqual(n["skip_rate"], {"skipped": 2, "evaluated": 3, "unchecked": 1, "unchecked_entries": ["E02"]})
        self.assertEqual(n["per_kind"], {
            "must-keep control": {"skipped": 0, "evaluated": 1, "unchecked": 1},
            "authorization mismatch": {"skipped": 1, "evaluated": 1, "unchecked": 0},
            '"prefers" (JS3 development row 31)': {"skipped": 1, "evaluated": 1, "unchecked": 0}})
        self.assertEqual(n["right_skips"], {"count": 1, "entries": ["E05"]})
        self.assertEqual(n["wrong_skips"], {"count": 1, "entries": ["E11"]})
        self.assertEqual(n["must_keep"], {"kept": 1, "must_keep": 2, "unchecked": 1})
        self.assertEqual(n["predictions"], {"matched": 2, "compared": 4, "not_matched": ["E02", "E05"]})
        self.assertEqual(H.numbers_lines(n), [
            "- Skip rate, skipped ÷ evaluated: 2/3 (67%); unchecked, excluded: 1 (E02)",
            '- Per kind, skipped ÷ evaluated: must-keep control 0/1 (0%), 1 unchecked; authorization mismatch 1/1 (100%); '
            '"prefers" (JS3 development row 31) 1/1 (100%)',
            "- Right skips (the hand verdict says skip): 1 (E05)",
            "- Wrong skips (it does not): 1 (E11)",
            "- Kept ÷ must-keep: 1/2; unchecked: 1",
            "- Predictions matched, on the first word: 2/4; not matched: E02, E05",
        ])

    def test_H13_E03_found_keeps_its_measured_verdict_and_says_it_came_back_the_wrong_way(self):
        self.answers["8393939"] = "found"
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        e03 = self.entry(self.report(), "E03")
        self.assertEqual((e03["filter"]["verdict"], e03["liveness_state"], e03["verdict"]), ("relevant", "live", "keep"))
        self.assertEqual(e03["notes"], [H.WRONG_WAY])
        line = self.line(self.markdown(), "E03")
        self.assertIn("[constructed]", line)
        self.assertIn("came back the wrong way", line)
        self.assertIn("to be replaced (tests/expected/eval_set.md §3)", line)

    def test_H14_a_taken_report_name_stops_it_before_writing(self):
        for suffix in (".json", ".md"):
            with self.subTest(suffix=suffix):
                results = self.root / H.RESULTS_DIR
                shutil.rmtree(results, ignore_errors=True)
                results.mkdir(parents=True)
                taken = results / f"eval_{STAMP}{suffix}"
                taken.write_bytes(b"an earlier report\n")
                before, self.sent = self.files(), []
                code, out = self.run_harness()
                self.assertEqual(code, 1, out)
                self.assertIn(f"{H.RESULTS_DIR}/eval_{STAMP}{suffix} already exists", out)
                self.assertEqual(taken.read_bytes(), b"an earlier report\n")
                self.assertEqual(self.files(), before)
                self.assertEqual(self.sent, [])

    def test_H15_a_run_creates_only_its_two_report_files(self):
        (self.root / "notes.md").write_text("# notes\n", encoding="utf-8")
        (self.root / "approvals.tsv").write_text("a\tconstructed\n", encoding="utf-8")
        for folder, name in (("proposals", "proposal-v1.md"), ("output", "run_report_constructed.json")):
            (self.root / folder).mkdir()
            (self.root / folder / name).write_text("constructed\n", encoding="utf-8")
        before = self.files()
        dirs_before = {p for p in self.top.rglob("*") if p.is_dir()}
        code, out = self.run_harness()
        self.assertEqual(code, 0, out)
        self.assertIn(f"written: {H.RESULTS_DIR}/eval_{STAMP}.json and {H.RESULTS_DIR}/eval_{STAMP}.md", out)
        after = self.files()
        self.assertEqual(set(after) - set(before), {f"js5/{H.RESULTS_DIR}/eval_{STAMP}.json",
                                                    f"js5/{H.RESULTS_DIR}/eval_{STAMP}.md"})
        self.assertEqual({k: after[k] for k in before}, before, "every other file is byte for byte unchanged")
        self.assertEqual({p for p in self.top.rglob("*") if p.is_dir()} - dirs_before,
                         {self.root / "eval" / "results"})
        self.assertIn("Before any lookup: the set does not intersect the sealed list (vault/final_heldout_ids.tsv); "
                      "every entry's body file hashes to its listed SHA-256.", self.markdown())

    def test_H16_a_row_with_a_missing_column_stops_it_naming_the_row(self):
        self.write_set(V1, change=lambda cells: [c for i, c in enumerate(cells) if not (cells[0] == "E05" and i == 9)])
        number = next(n for n, line in enumerate((self.root / H.SET_FILE).read_text(encoding="utf-8").split("\n"),
                                                 start=1) if line.startswith("| E05 |"))
        before = self.files()
        code, out = self.run_harness()
        self.assert_stopped_before_lookups(code, out, before)
        self.assertIn(f"{H.SET_FILE} line {number}, row E05: 10 columns, expected 11", out)

    def test_H17_no_forbidden_import_either_way(self):
        graph = module_imports()
        harness = "tools.eval_harness"
        self.assertIn(harness, graph)
        reached = reach(graph, harness)
        for forbidden in ("agent.run", "tools.approve", "tools.propose"):
            self.assertNotIn(forbidden, reached)
        for reused in ("agent.filter", "agent.rule", "agent.adapters", "agent.persona", "agent.quotes",
                       "agent.lookup", "agent.policy", "agent.tool_layer", "agent.limits"):
            self.assertIn(reused, reached)
        for module in (m for m in graph if m == "agent" or m.startswith("agent.")):
            self.assertNotIn(harness, reach(graph, module) | {module}, module)

    def test_H18_the_harness_budgets_equal_GATE_v0_8_section_2(self):
        text = (PROJECT / "GATE.md").read_text(encoding="utf-8")
        section = text.split("\n## 2. Budgets\n", 1)[1].split("\n## ", 1)[0]
        bullet = next(line for line in section.splitlines()
                      if line.startswith("- The evaluation harness's budgets (v0.8):"))
        lookups, seconds = map(int, re.search(r"(\d+) lookups and (\d+) seconds per harness run", bullet).groups())
        self.assertEqual((limits.HARNESS_MAX_LOOKUPS, limits.HARNESS_MAX_SECONDS), (lookups, seconds))
        self.assertEqual((H.HARNESS_MAX_LOOKUPS, H.HARNESS_MAX_SECONDS), (lookups, seconds))
        self.assertEqual(H.LOOKUP_MIN_REMAINING, limits.LOOKUP_MIN_REMAINING)


if __name__ == "__main__":
    unittest.main()
