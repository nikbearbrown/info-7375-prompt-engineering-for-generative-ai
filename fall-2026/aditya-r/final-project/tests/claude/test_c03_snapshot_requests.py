"""C03 — never-displayed digests and invalid snapshot requests (INTERFACE §8, checks 1–4).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
"""

from __future__ import annotations

import unittest

from tests.claude._support import REVIEWER, ClaudeCase, canonical_digest


class SnapshotRequests(ClaudeCase):
    def two_items(self, app):
        _r1, _rep1, rid1 = self.flagged_item(app, "s1")
        _r2, _rep2, rid2 = self.flagged_item(app, "s2")
        self.assertNotEqual(rid1, rid2)
        return app.review_snapshot(rid1), app.review_snapshot(rid2)

    def assert_nothing_decided(self, app, snap, proposals_before):
        self.assertEqual(app.list_proposals(), proposals_before)
        self.assertEqual(self.proposal(app, snap.proposal_id)["status"], "pending")
        self.assertEqual(app.execute(snap.proposal_id).reason, "no_decision")
        self.assertNoReceipts(app)

    def test_digest_is_recomputable(self):
        app = self.make()
        snap1, _snap2 = self.two_items(app)
        self.assertEqual(canonical_digest(snap1.content), snap1.digest)
        self.assertRegex(snap1.digest, r"^[0-9a-f]{64}$")
        self.assertTrue(snap1.request_id)

    def test_invalid_requests_record_nothing(self):
        app = self.make()
        snap1, snap2 = self.two_items(app)
        baseline = app.list_proposals()
        cases = [
            ("unknown_review_item", dict(review_item_id="ri-does-not-exist")),
            ("snapshot_request_unknown", dict(request_id="req-made-up",
                                              digest=canonical_digest(snap1.content))),
            ("snapshot_request_unknown", dict(request_id="req-made-up", digest="0" * 64)),
            ("snapshot_request_wrong_item", dict(request_id=snap2.request_id,
                                                 digest=snap2.digest)),
            ("digest_not_displayed", dict(digest="0" * 64)),
            ("digest_not_displayed", dict(digest=snap2.digest)),
        ]
        for code, overrides in cases:
            for decision in ("approve", "refuse", "defer"):
                with self.subTest(code=code, decision=decision, overrides=sorted(overrides)):
                    self.assertViolation(code, self.decide, app, snap1, decision, **overrides)
                    self.assert_nothing_decided(app, snap1, baseline)

    def test_check_order(self):
        app = self.make()
        snap1, snap2 = self.two_items(app)
        # unknown item wins over an unknown request
        self.assertViolation("unknown_review_item", app.decide, review_item_id="ri-nope",
                             snapshot_request_id="req-nope", displayed_digest="0" * 64,
                             decision="approve", reviewer=REVIEWER)
        # unknown request wins over a wrong digest
        self.assertViolation("snapshot_request_unknown", self.decide, app, snap1, "approve",
                             request_id="req-nope", digest="1" * 64)
        # wrong item wins over a wrong digest
        self.assertViolation("snapshot_request_wrong_item", self.decide, app, snap1, "approve",
                             request_id=snap2.request_id, digest="1" * 64)

    def test_positive_control_after_rejections(self):
        app = self.make()
        snap1, snap2 = self.two_items(app)
        self.assertViolation("digest_not_displayed", self.decide, app, snap1, "approve",
                             digest="0" * 64)
        decision = self.decide(app, snap1, "approve")
        self.assertEqual(decision.decision, "approve")
        self.assertEqual(decision.snapshot_request_id, snap1.request_id)
        self.assertEqual(decision.snapshot_digest, snap1.digest)
        self.assertEqual(decision.review_item_id, snap1.review_item_id)
        self.assertEqual(self.proposal(app, snap1.proposal_id)["status"], "approved")
        self.assertEqual(self.proposal(app, snap2.proposal_id)["status"], "pending")


if __name__ == "__main__":
    unittest.main()
