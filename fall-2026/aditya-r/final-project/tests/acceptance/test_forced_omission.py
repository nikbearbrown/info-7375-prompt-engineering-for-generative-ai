"""Controlled failure: a summary that omits Peg's "just a little tumble" from an unchanged raw record.

Aditya writes these tests. Claude wrote only this blank scaffold (2026-12-16).
Your dated prediction belongs in PREDICTIONS.md and packet/pre-mortem.md first.
"""

from datetime import timedelta
from daythread.testing import load_trained_checker_or_skip
from tests.acceptance._example_support import DAMAGED, ExampleCase, FULL, TUMBLE, submit


class ForcedOmission(ExampleCase):
    def test_summary_only_path_misses_tumble(self):
        app = self.app(checker=load_trained_checker_or_skip(self))
        self.ingest(app, TUMBLE)
        original = app.get_turns("s1")
        self.assertIn("fall", app.summary_only_concerns(FULL))
        self.assertNotIn("fall", app.summary_only_concerns(DAMAGED))
        self.assertEqual(app.get_turns("s1"), original)

    def test_raw_checks_catch_tumble_independently(self):
        app, report, row = self.real_case(TUMBLE)
        self.assertIs(row.model_flag, True, "A rule rescue is not a model hit")
        self.assertEqual(row.final, "concern")
        self.assertTrue(report.review_item_ids)
        self.assertTrue(app.verify_raw("s1").ok)
        self.assertEqual(app.get_turns("s1")[1].text, TUMBLE)

    def test_recovery_requires_new_review(self):
        # Test simulated authorization separately from real model accuracy.
        app = self.clocked()
        snap = self.pending(app)
        submit(app, snap, "approve")
        self.now += timedelta(minutes=2)
        action = snap.content["proposed_action"]
        updated = dict(action["payload"], due_day="2026-11-04")
        self.assertNotEqual(updated, action["payload"])
        pid = app.revise_proposal(snap.proposal_id, payload=updated)
        self.assertNotEqual(pid, snap.proposal_id)
        self.assertEqual(app.execute(snap.proposal_id).reason, "superseded_proposal")
        self.assertEqual(app.execute(pid).reason, "no_decision")
        self.assertFalse(app.receipts())
        self.now += timedelta(seconds=1)
        current = app.review_snapshot(snap.review_item_id)
        self.assertEqual(current.proposal_id, pid)
        self.assertNotEqual(current.digest, snap.digest)
        self.assertEqual(current.content["expires_at"], "2026-11-03T09:02:00Z")
        submit(app, current, "approve")
        self.assertTrue(app.execute(pid).executed)
        (rec,) = app.receipts()
        self.assertEqual(rec["proposal_id"], pid)
        self.assertEqual(rec["payload"], updated)
