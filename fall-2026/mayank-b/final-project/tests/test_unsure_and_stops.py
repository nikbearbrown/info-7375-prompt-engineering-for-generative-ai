"""When the checker isn't sure, and when the whole run stops: tested from Mayank's D5 answer 6
(notes/decisions-mayank.md, FP-CP5), written BEFORE loop.py existed.

Written by Claude Code from his words. MECHANISM = Claude Code's way of carrying out his rule.
EXTENSION = goes beyond his words; flagged for him. Not tested yet, waiting on his answers:
the coverage check, the run budget number, the HOLD-rate rule before 20 answers, what a stopped run
may still send, and who may restart.
"""
from __future__ import annotations

import json
import unittest

from tests.helpers import (NOW, RIGHT, RIGHT_CLAIMS, TICKETS, WRONG, WRONG_CLAIMS, FakeExtract, as_text, claim,
                           make_root, restart_note, tag)

from source_check import loop
from source_check.store import Store

MANY = {f"T{i}": dict(TICKETS["T2"]) for i in range(60)}


def item(i, draft):
    return {"ticket_id": f"T{i}", "draft": draft}


class Unsure(unittest.TestCase):
    def setUp(self):
        self.store = Store(make_root())

    def run_one(self, outputs, draft=WRONG):
        ex = FakeExtract({draft: outputs})
        return loop.process(self.store, {"ticket_id": "T1", "draft": draft}, ex, NOW), ex

    def test_broken_output_retried_once_then_hold(self):
        """D5.6: 'Broken output from Claude: retry once with the same input. If it's still broken, HOLD with
        "extraction invalid", and it counts as a system failure.'"""
        r, ex = self.run_one(["not json", "{still not"])
        self.assertEqual(ex.calls, [WRONG, WRONG])
        self.assertEqual(r["verdict"], "HOLD")
        self.assertIn("extraction invalid", " ".join(r["reasons"]))
        self.assertTrue(r["system_failure"])

    def test_broken_then_good_is_normal(self):
        """D5.6 'retry once': a good second reply is checked normally and is not a system failure."""
        r, ex = self.run_one(["not json", as_text(RIGHT_CLAIMS)], draft=RIGHT)
        self.assertEqual(len(ex.calls), 2)
        self.assertEqual(r["verdict"], "PASS")
        self.assertFalse(r["system_failure"])

    def test_topic_with_no_policy(self):
        """D5.6: 'Topic with no policy: HOLD with "no policy for topic".'"""
        d = "Pets fly free on all routes."
        r, _ = self.run_one([as_text([claim("pet fee", "within", 0, "days", "booking", "Pets fly free")])], draft=d)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertIn("no policy for topic", " ".join(r["reasons"]))

    def test_two_versions_conflict(self):
        """D5.6: 'Two versions conflict: HOLD with both versions shown.' MECHANISM: two versions of one topic with the
        same effective date but different terms."""
        pol = json.loads((self.store.root / "data/policies.json").read_text())
        pol.append(dict(pol[0], version="RFD-2026-01b", amount=60, line="60 days of purchase."))
        (self.store.root / "data/policies.json").write_text(json.dumps(pol))
        r, _ = self.run_one([as_text(RIGHT_CLAIMS)], draft=RIGHT)
        self.assertEqual(r["verdict"], "HOLD")
        text = " ".join(r["reasons"])
        self.assertIn("RFD-2026-01", text)
        self.assertIn("RFD-2026-01b", text)

    def test_timeout_or_error_is_hold_and_system_failure(self):
        """D5.6: 'Timeout or error: HOLD, and it counts as a system failure.'"""
        for err in (TimeoutError("timed out (simulated)"), RuntimeError("exit 1 (simulated)")):
            r, ex = self.run_one([err])
            self.assertEqual(r["verdict"], "HOLD")
            self.assertTrue(r["system_failure"])

    def test_EXTENSION_quote_not_in_draft_holds(self):
        """EXTENSION by Claude Code: D5.1 shows each claim 'with its source_quote'. A quote that is not in the draft
        means Claude described text that isn't there, so the claim can't be checked -> HOLD."""
        bad = [claim("refund request", "within", 90, "days", "purchase", "within 90 days of your flight")]
        r, _ = self.run_one([as_text(bad)], draft=RIGHT)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertIn("source_quote", " ".join(r["reasons"]))


class Stops(unittest.TestCase):
    def setUp(self):
        self.store = Store(make_root(tickets=MANY))
        self.ex = FakeExtract({})

    def add(self, i, kind):
        draft = f"{RIGHT if kind == 'pass' else WRONG} {tag(i)}"
        claims = RIGHT_CLAIMS if kind == "pass" else WRONG_CLAIMS
        self.ex.script[draft] = [TimeoutError("simulated")] if kind == "fail" else [as_text(claims)]
        self.store.add_inbox(item(i, draft))

    def test_three_system_failures_in_a_row_stop(self):
        """D5.6: '3 system failures in a row: the API or config is probably broken'."""
        for i, k in enumerate(["fail", "fail", "fail", "pass"]):
            self.add(i, k)
        r = loop.run(self.store, self.ex, NOW, budget=50)
        self.assertEqual(r["stopped_by"], "3 system failures in a row")
        self.assertEqual(r["processed"], 3)

    def test_failures_not_in_a_row_do_not_stop(self):
        for i, k in enumerate(["fail", "fail", "pass", "fail", "fail", "pass"]):
            self.add(i, k)
        self.assertEqual(loop.run(self.store, self.ex, NOW, budget=50)["stopped_by"], "inbox empty")

    def test_more_than_half_of_last_20_hold_stops(self):
        """D5.6: 'More than half of the last 20 answers HOLD'. CHANGED by D8.2 ('Use all answers so far until there are
        20, then the last 20'): with 9 PASS then HOLDs, 10 of 19 is already more than half, so it stops at 19, not 20."""
        for i, k in enumerate(["pass"] * 9 + ["hold"] * 11 + ["pass"]):
            self.add(i, k)
        r = loop.run(self.store, self.ex, NOW, budget=50)
        self.assertEqual(r["stopped_by"], "more than half of the answers so far HOLD")
        self.assertEqual(r["processed"], 19)

    def test_exactly_half_does_not_stop(self):
        """'More than half': 10 of 20 is not more than half."""
        for i, k in enumerate(["pass"] * 10 + ["hold"] * 10 + ["pass"]):
            self.add(i, k)
        self.assertEqual(loop.run(self.store, self.ex, NOW, budget=50)["stopped_by"], "inbox empty")

    def test_queue_of_25_stops(self):
        """D5.6: '25 or more items are open in the queue'."""
        for j in range(24):
            self.store.write_queue_entry({"ticket_id": f"Q{j}", "status": "held", "draft": "x", "claims": [],
                                          "hold_reasons": ["seeded"], "held_at": "2026-12-20T14:00:00Z"})
        self.add(0, "hold"); self.add(1, "pass")
        r = loop.run(self.store, self.ex, NOW, budget=50)
        self.assertEqual(r["stopped_by"], "25 or more items open in the queue")
        self.assertEqual(r["processed"], 1)

    def test_queue_of_24_continues(self):
        for j in range(23):
            self.store.write_queue_entry({"ticket_id": f"Q{j}", "status": "held", "draft": "x", "claims": [],
                                          "hold_reasons": ["seeded"], "held_at": "2026-12-20T14:00:00Z"})
        self.add(0, "hold"); self.add(1, "pass")
        self.assertEqual(loop.run(self.store, self.ex, NOW, budget=50)["stopped_by"], "inbox empty")

    def test_stop_is_logged_and_holds_until_a_person_restarts(self):
        """D5.6: 'When it stops, the log says which rule fired, and nothing is sent until a person restarts it.'"""
        for i, k in enumerate(["fail", "fail", "fail", "pass"]):
            self.add(i, k)
        loop.run(self.store, self.ex, NOW, budget=50)
        self.assertIn("3 system failures in a row", json.dumps([e for e in self.store.read_log() if e["event"] == "stop"]))
        again = loop.run(self.store, self.ex, NOW, budget=50)
        self.assertEqual(again["processed"], 0)
        self.assertEqual(list(self.store.outbox.glob("*.json")), [])
        loop.restart(self.store, "sup-ana", restart_note("3 system failures in a row"), NOW)   # note: D8.4
        self.assertEqual(loop.run(self.store, self.ex, NOW, budget=50)["processed"], 1)

    def test_budget_caps_a_run(self):
        """Course requirement 'a budget'. The number is Mayank's to set (pending); the cap itself is tested here."""
        for i in range(5):
            self.add(i, "pass")
        r = loop.run(self.store, self.ex, NOW, budget=3)
        self.assertEqual((r["processed"], r["stopped_by"]), (3, "budget"))


if __name__ == "__main__":
    unittest.main()
