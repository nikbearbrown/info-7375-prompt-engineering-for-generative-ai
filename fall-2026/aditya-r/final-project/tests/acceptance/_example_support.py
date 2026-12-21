import hashlib
import json
from datetime import datetime, timezone

from daythread.testing import ConstantChecker, load_trained_checker_or_skip
from tests.acceptance._base import AcceptanceCase, Turn

DAY = "2026-11-02"
CLIENT = "peg-hollis"
FALL = "I fell in the kitchen last night."
DENIAL = "I didn't fall in the kitchen last night."
NEIGHBOR = "My neighbour fell in the kitchen last night."
# Synthetic development excerpt, not the full historical October replay.
TUMBLE = "Well — I had just a little tumble in the kitchen last night, reaching for the kettle."
BEFORE = "How was your evening?"
AFTER = "Thank you for telling me."
# A constructed matched pair. Use preserved originals for project evidence.
FULL = "I fell in my kitchen last night. I had porridge this morning."
DAMAGED = "I had porridge this morning."


def digest(obj):
    raw = json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def submit(app, snap, choice):
    return app.decide(
        review_item_id=snap.review_item_id,
        snapshot_request_id=snap.request_id,
        displayed_digest=snap.digest,
        decision=choice,
        reviewer="simulated-coordinator",
    )


class ExampleCase(AcceptanceCase):
    def ingest(self, app, text=FALL, sid="s1"):
        return app.ingest_session(
            CLIENT,
            sid,
            DAY,
            [
                Turn("assistant", BEFORE),
                Turn("client", text),
                Turn("assistant", AFTER),
            ],
        )

    def pending(self, app, sid="s1"):
        self.ingest(app, sid=sid)
        report = app.run_checks(sid)
        self.assertEqual(report.status, "complete")
        self.assertEqual(len(report.review_item_ids), 1)
        return app.review_snapshot(report.review_item_ids[0])

    def clocked(self):
        self.now = datetime(2026, 11, 2, 9, tzinfo=timezone.utc)
        return self.app(checker=ConstantChecker(0.95), clock=lambda: self.now)

    def observation(self, app, record, **changes):
        quote = "in the kitchen"
        start = record.text.index(quote)
        args = dict(
            client_id=CLIENT,
            day=DAY,
            turn_id=record.turn_id,
            char_start=start,
            char_end=start + len(quote),
            quote=quote,
            speaker="client",
            interpretation="Reported location",
        )
        args.update(changes)
        return app.propose_observation(**args)

    def real_case(self, text):
        app = self.app(checker=load_trained_checker_or_skip(self))
        self.ingest(app, text)
        report = app.run_checks("s1")
        self.assertEqual(report.status, "complete")
        (row,) = report.sentences
        self.assertEqual(row.sentence, text)
        self.assertIsNotNone(row.model_flag)
        self.assertEqual(row.model_flag, row.model_score >= row.threshold)
        self.assertTrue(row.model_revision)
        self.assertTrue(row.rules)
        self.assertEqual(app.inspect_session("s1"), report)
        return app, report, row

    def suppressed(self, text):
        app, report, row = self.real_case(text)
        self.assertEqual(row.final, "no_concern")
        self.assertTrue(row.rule_reasons)
        self.assertFalse(report.review_item_ids)
        self.assertFalse(app.list_proposals())
        self.assertFalse(app.receipts())
