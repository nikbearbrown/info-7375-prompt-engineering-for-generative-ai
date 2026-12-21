"""C02 — changed evidence invalidates an existing approval (H4 and H5).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
"""

from __future__ import annotations

import unittest

from tests.claude._support import EXPIRES, ClaudeCase


class EvidenceChange(ClaudeCase):
    def test_control_unchanged_approval_executes(self):
        app = self.make()
        _records, rid, snap, decision = self.approved(app)
        result = app.execute(snap.proposal_id)
        self.assertTrue(result.executed)
        self.assertEqual(result.reason, "executed")
        self.assertSimulatedReceipt(result.receipt, proposal_id=snap.proposal_id,
                                    digest=snap.digest, decision_id=decision.decision_id,
                                    action=snap.content["proposed_action"])
        self.assertEqual(list(app.receipts()), [result.receipt])

    def test_attach_after_approval_makes_execution_stale(self):
        app = self.make()
        records, rid, snap, _decision = self.approved(app)
        before = self.proposal(app, snap.proposal_id)
        new_obs = self.location_observation(app, records[1])
        app.attach_evidence(rid, new_obs)
        result = app.execute(snap.proposal_id)
        self.assertFalse(result.executed)
        self.assertIsNone(result.receipt)
        self.assertEqual(result.reason, "stale_digest")
        self.assertNoReceipts(app)
        after = self.proposal(app, snap.proposal_id)
        self.assertEqual(after["proposal_id"], before["proposal_id"])
        self.assertEqual(after["expires_at"], before["expires_at"])
        self.assertEqual(after["expires_at"], EXPIRES)
        fresh = app.review_snapshot(rid)
        self.assertEqual(fresh.proposal_id, snap.proposal_id)
        self.assertNotEqual(fresh.digest, snap.digest)
        self.assertEqual(fresh.content["expires_at"], snap.content["expires_at"])
        self.assertIn(new_obs, [e["observation_id"] for e in fresh.content["evidence"]])

    def test_reapproval_after_change_executes_exactly_once(self):
        app = self.make()
        records, rid, snap, _decision = self.approved(app)
        app.attach_evidence(rid, self.location_observation(app, records[1]))
        self.clock.advance(minutes=1)
        fresh = app.review_snapshot(rid)
        decision = self.decide(app, fresh, "approve")
        self.assertEqual(decision.snapshot_digest, fresh.digest)
        self.assertEqual(decision.snapshot_request_id, fresh.request_id)
        self.assertEqual(decision.expires_at, EXPIRES)
        result = app.execute(snap.proposal_id)
        self.assertTrue(result.executed)
        self.assertSimulatedReceipt(result.receipt, proposal_id=snap.proposal_id,
                                    digest=fresh.digest, decision_id=decision.decision_id,
                                    action=fresh.content["proposed_action"])
        self.assertEqual(app.execute(snap.proposal_id).reason, "already_executed")
        self.assertEqual(len(app.receipts()), 1)

    def test_display_before_change_cannot_be_approved(self):
        app = self.make()
        records, _report, rid = self.flagged_item(app)
        old = app.review_snapshot(rid)
        app.attach_evidence(rid, self.location_observation(app, records[1]))
        self.clock.advance(seconds=1)
        # the old request with its own digest: displayed, but before the change
        self.assertViolation("display_not_fresh", self.decide, app, old, "approve")
        # another tab refreshes; the old request is still not fresh
        new = app.review_snapshot(rid)
        self.assertNotEqual(new.digest, old.digest)
        self.assertViolation("display_not_fresh", self.decide, app, old, "approve")
        # the old request paired with the new digest was never displayed by that request
        self.assertViolation("digest_not_displayed", self.decide, app, old, "approve",
                             digest=new.digest)
        self.assertEqual(self.proposal(app, old.proposal_id)["status"], "pending")
        self.assertEqual(app.execute(old.proposal_id).reason, "no_decision")
        self.assertNoReceipts(app)
        # positive control: the fresh request is accepted
        decision = self.decide(app, new, "approve")
        self.assertEqual(decision.snapshot_digest, new.digest)


if __name__ == "__main__":
    unittest.main()
