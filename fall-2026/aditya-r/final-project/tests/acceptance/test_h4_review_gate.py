"""H4 — the coordinator sees the full snapshot before deciding; a decision binds to the digest actually displayed; no decision stays pending.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from datetime import datetime, timedelta, timezone
from daythread.api import ContractViolation
from tests.acceptance._example_support import CLIENT, ExampleCase, digest, submit


class H4ReviewGate(ExampleCase):
    def test_h4_success(self):
        app = self.clocked()
        snap = self.pending(app)
        content = snap.content
        self.assertEqual(snap.digest, digest(content))
        self.assertTrue(snap.request_id)
        self.assertEqual(content["expires_at"], "2026-11-03T09:00:00Z")
        self.assertEqual(content["proposal_id"], snap.proposal_id)
        self.assertEqual(content["review_item_id"], snap.review_item_id)
        self.assertTrue(content["evidence"])
        self.assertTrue(content["checks"])
        action = content["proposed_action"]
        self.assertEqual(action["type"], "schedule_follow_up")
        self.assertEqual(action["target"], "internal:care-team-queue")
        self.assertEqual(action["payload"]["client_id"], CLIENT)
        self.assertEqual(app.execute(snap.proposal_id).reason, "no_decision")
        self.assertFalse(app.receipts())
        decision = submit(app, snap, "approve")
        self.assertEqual(decision.snapshot_request_id, snap.request_id)
        self.assertEqual(decision.snapshot_digest, snap.digest)
        self.assertEqual(decision.expires_at, content["expires_at"])
        self.assertFalse(app.receipts())

    def test_h4_broken_input(self):
        app = self.clocked()
        old = self.pending(app)
        self.now += timedelta(seconds=1)
        submit(app, old, "defer")
        self.assertEqual(app.execute(old.proposal_id).reason, "deferred")
        self.now += timedelta(seconds=1)
        new = app.review_snapshot(old.review_item_id)
        self.assertEqual(old.digest, new.digest)
        self.assertNotEqual(old.request_id, new.request_id)
        with self.assertRaises(ContractViolation) as stale:
            submit(app, old, "approve")
        self.assertEqual(stale.exception.code, "display_not_fresh")
        self.now = datetime(2026, 11, 3, 9, tzinfo=timezone.utc)
        with self.assertRaises(ContractViolation) as late:
            submit(app, new, "approve")
        self.assertEqual(late.exception.code, "approval_expired")
        self.assertFalse(any(p["status"] == "approved" for p in app.list_proposals()))
        self.assertFalse(app.receipts())

    # Add more broken inputs as extra methods named test_h4_broken_<what>.
