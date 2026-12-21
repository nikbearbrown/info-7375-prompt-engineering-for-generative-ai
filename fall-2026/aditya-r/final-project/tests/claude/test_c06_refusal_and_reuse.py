"""C06 — refusal and snapshot-request reuse (INTERFACE §8, v0.5.1).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
Aditya, 2026-12-17: each snapshot request may authorize only one accepted decision;
display_not_fresh is preserved after deferral or material changes.
"""

from __future__ import annotations

import contextlib
import unittest
from datetime import datetime, timezone

from daythread.api import ContractViolation
from tests.claude._support import REVIEWER, ClaudeCase


class RefusalAndReuse(ClaudeCase):
    def displayed(self, app):
        _records, _report, rid = self.flagged_item(app)
        return app.review_snapshot(rid)

    def test_refusal_is_recorded_and_blocks_execution(self):
        app = self.make()
        snap = self.displayed(app)
        record = self.decide(app, snap, "refuse")
        self.assertEqual(record.decision, "refuse")
        self.assertIsNone(record.expires_at)
        self.assertEqual(record.snapshot_request_id, snap.request_id)
        self.assertEqual(record.snapshot_digest, snap.digest)
        self.assertEqual(record.reviewer, REVIEWER)
        self.assertEqual(record.proposal_id, snap.proposal_id)
        self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "refused")
        result = app.execute(snap.proposal_id)
        self.assertEqual((result.executed, result.receipt, result.reason), (False, None, "refused"))
        self.assertNoReceipts(app)

    def test_request_is_consumed_by_a_refusal(self):
        app = self.make()
        snap = self.displayed(app)
        self.decide(app, snap, "refuse")
        for decision in ("approve", "refuse", "defer"):
            with self.subTest(decision=decision):
                self.assertViolation("snapshot_request_consumed", self.decide, app, snap, decision)
                self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "refused")
        self.assertEqual(app.execute(snap.proposal_id).reason, "refused")
        self.assertNoReceipts(app)

    def test_request_is_consumed_by_an_approval(self):
        app = self.make()
        snap = self.displayed(app)
        approval = self.decide(app, snap, "approve")
        for decision in ("refuse", "approve", "defer"):
            with self.subTest(decision=decision):
                self.assertViolation("snapshot_request_consumed", self.decide, app, snap, decision)
                self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "approved")
        result = app.execute(snap.proposal_id)
        self.assertTrue(result.executed)
        self.assertEqual(result.receipt["decision_id"], approval.decision_id)
        self.assertEqual(len(app.receipts()), 1)

    def test_new_decision_needs_a_fresh_request(self):
        app = self.make()
        first = self.displayed(app)
        self.decide(app, first, "refuse")
        self.clock.advance(minutes=1)
        second = app.review_snapshot(first.review_item_id)
        self.assertNotEqual(second.request_id, first.request_id)
        self.assertEqual(second.digest, first.digest)
        approval = self.decide(app, second, "approve")
        self.assertEqual(approval.snapshot_request_id, second.request_id)
        self.assertEqual(self.proposal(app, first.proposal_id)["status"], "approved")
        self.assertViolation("snapshot_request_consumed", self.decide, app, second, "approve")
        self.assertTrue(app.execute(first.proposal_id).executed)
        # after execution no later decision can produce a second receipt
        third = app.review_snapshot(first.review_item_id)
        with contextlib.suppress(ContractViolation):
            self.decide(app, third, "approve")
        self.assertEqual(app.execute(first.proposal_id).reason, "already_executed")
        self.assertEqual(len(app.receipts()), 1)

    def test_rejected_decision_does_not_consume_the_request(self):
        app = self.make()
        snap = self.displayed(app)
        self.clock.set(datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc))   # == expires_at
        self.assertViolation("approval_expired", self.decide, app, snap, "approve")
        self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "pending")
        record = self.decide(app, snap, "refuse")   # refusal is not blocked by expiry
        self.assertEqual(record.decision, "refuse")
        self.assertEqual(record.snapshot_request_id, snap.request_id)
        self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "refused")
        self.assertNoReceipts(app)

    def test_reuse_after_deferral_keeps_display_not_fresh(self):
        app = self.make()
        snap = self.displayed(app)
        self.decide(app, snap, "defer")
        self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "deferred")
        self.assertEqual(app.execute(snap.proposal_id).reason, "deferred")
        for decision in ("approve", "refuse", "defer"):
            with self.subTest(decision=decision):
                self.assertViolation("display_not_fresh", self.decide, app, snap, decision)
        self.assertNoReceipts(app)

    def test_reuse_after_material_revision_keeps_display_not_fresh(self):
        app = self.make()
        snap = self.displayed(app)
        self.decide(app, snap, "approve")
        payload = {**snap.content["proposed_action"]["payload"], "due_day": "2026-11-04"}
        new_id = app.revise_proposal(snap.proposal_id, payload=payload)
        self.assertNotEqual(new_id, snap.proposal_id)
        self.assertViolation("display_not_fresh", self.decide, app, snap, "approve")
        self.assertEqual(app.execute(new_id).reason, "no_decision")
        self.assertEqual(app.execute(snap.proposal_id).reason, "superseded_proposal")
        self.assertNoReceipts(app)


if __name__ == "__main__":
    unittest.main()
