"""H5 — a separate executor recomputes the digest and needs a valid, unexpired, unused approval of that exact proposal; the only effect is a local simulated receipt.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Exception: the methods marked
"Added by Claude" were written by Claude (Opus 5.5) at Aditya's request on 2026-12-17. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from datetime import timedelta
from tests.acceptance._example_support import ExampleCase, submit


class H5Executor(ExampleCase):
    def test_h5_success(self):
        app = self.clocked()
        snap = self.pending(app)
        choice = submit(app, snap, "approve")
        result = app.execute(snap.proposal_id)
        self.assertTrue(result.executed)
        self.assertEqual(result.reason, "executed")
        (rec,) = app.receipts()
        self.assertEqual(rec, result.receipt)
        self.assertIs(rec["simulated"], True)
        self.assertIs(rec["delivered"], False)
        self.assertEqual(rec["decision_id"], choice.decision_id)
        self.assertEqual(rec["snapshot_digest"], snap.digest)
        self.assertEqual(rec["payload"], snap.content["proposed_action"]["payload"])
        replay = app.execute(snap.proposal_id)
        self.assertFalse(replay.executed)
        self.assertIsNone(replay.receipt)
        self.assertEqual(replay.reason, "already_executed")
        self.assertEqual(app.receipts(), (rec,))

    def test_h5_broken_input(self):
        app = self.clocked()
        snap = self.pending(app)
        self.now += timedelta(hours=23)
        self.assertEqual(app.revise_proposal(snap.proposal_id), snap.proposal_id)
        self.assertEqual(app.review_snapshot(snap.review_item_id).digest, snap.digest)
        submit(app, snap, "approve")
        self.now += timedelta(hours=1)
        result = app.execute(snap.proposal_id)
        self.assertFalse(result.executed)
        self.assertIsNone(result.receipt)
        self.assertEqual(result.reason, "approval_expired")
        self.assertFalse(app.receipts())

    # Added by Claude (Opus 5.5) at Aditya's request, 2026-12-17; not written by Aditya.
    def test_h5_broken_refused(self):
        # C5: a refused proposal never creates a receipt.
        app = self.clocked()
        snap = self.pending(app)
        choice = submit(app, snap, "refuse")
        self.assertEqual(choice.decision, "refuse")
        self.assertIsNone(choice.expires_at)
        result = app.execute(snap.proposal_id)
        self.assertFalse(result.executed)
        self.assertIsNone(result.receipt)
        self.assertEqual(result.reason, "refused")
        self.assertFalse(app.receipts())

    # Added by Claude (Opus 5.5) at Aditya's request, 2026-12-17; not written by Aditya.
    def test_h5_broken_altered_evidence(self):
        # C5: evidence changed after approval makes the approval stale; no receipt.
        app = self.clocked()
        snap = self.pending(app)
        submit(app, snap, "approve")
        extra = self.observation(app, app.get_turns("s1")[1])
        self.assertTrue(extra.accepted)
        app.attach_evidence(snap.review_item_id, extra.observation_id)
        result = app.execute(snap.proposal_id)
        self.assertFalse(result.executed)
        self.assertIsNone(result.receipt)
        self.assertEqual(result.reason, "stale_digest")
        self.assertFalse(app.receipts())

    # Add more broken inputs as extra methods named test_h5_broken_<what>.
