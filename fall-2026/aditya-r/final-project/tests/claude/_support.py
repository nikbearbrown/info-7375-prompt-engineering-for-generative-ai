"""Shared support for Claude's reference tests (tests/claude/).

AI-AUTHORED: written by Claude (Opus 5.5, claude-opus-5-5) on 2026-12-17 at
Aditya's request, against interface v0.5.1 (daythread/INTERFACE.md). These are
NOT Aditya's student-authored acceptance tests (tests/acceptance/) and do not
count as the gate "you wrote before Claude implemented". Every sentence below
is an acceptance example and stays out of training and development data (D5).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from daythread.api import ContractViolation, DayThread, PermissionDenied, Turn
from daythread.testing import ConstantChecker
from tests.acceptance._base import AcceptanceCase

CLIENT = "peg-hollis"
OTHER_CLIENT = "ada-marsh"            # a second fictional client
DAY = "2026-11-02"
START = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)
EXPIRES = "2026-11-03T09:00:00Z"      # START + 24 h (G3)
TARGET = "internal:care-team-queue"
ACTION_TYPE = "schedule_follow_up"
AUTO_INTERPRETATION = "automatic: sentence flagged by run_checks"
REVIEWER = "simulated-coordinator"
PAYLOAD_KEYS = {"client_id", "concern_type", "observation_ids", "due_day", "message"}

# The professor's three fall cases and neutral turns (acceptance examples).
FALL = "I fell in the kitchen last night."
DENIAL = "I didn't fall when I went out to the garden today."
NEIGHBOUR = "My neighbour fell on the path outside yesterday."
NEUTRAL = "I had toast for breakfast."
GREETING = "How was your evening?"
THANKS = "Thank you for telling me."

UNSET = object()


def canonical_digest(obj) -> str:
    """INTERFACE.md section 1, recomputed independently of the application."""
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def turn_sha256(record) -> str:
    return canonical_digest({"client_id": record.client_id, "session_id": record.session_id,
                             "day": record.day, "turn_index": record.turn_index,
                             "speaker": record.speaker, "text": record.text})


def turn_dict(record) -> dict:
    return {"turn_id": record.turn_id, "speaker": record.speaker, "text": record.text}


class Clock:
    """A timezone-aware UTC clock a test can advance."""

    def __init__(self, start: datetime = START) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta) -> None:
        self.now += timedelta(**delta)

    def set(self, value: datetime) -> None:
        self.now = value


class ClaudeCase(AcceptanceCase):
    """Fresh database per test (AcceptanceCase) plus a controllable clock."""

    def setUp(self) -> None:
        super().setUp()
        self.clock = Clock()

    # ---- construction
    def make(self, checker=UNSET, db_path=None) -> DayThread:
        if checker is UNSET:
            checker = ConstantChecker(0.95)
        return DayThread(db_path or self.db_path, checker=checker, clock=self.clock)

    def ingest(self, app, sid="s1", client_texts=(FALL,), client_id=CLIENT):
        turns = [Turn("assistant", GREETING)]
        turns += [Turn("client", t) for t in client_texts]
        turns.append(Turn("assistant", THANKS))
        return app.ingest_session(client_id, sid, DAY, turns)

    def flagged_item(self, app, sid="s1", client_texts=(FALL,)):
        """Ingest and check one session that must yield exactly one review item."""
        records = self.ingest(app, sid, client_texts)
        report = app.run_checks(sid)
        self.assertEqual(report.status, "complete")
        self.assertEqual(len(report.review_item_ids), 1)
        return records, report, report.review_item_ids[0]

    def decide(self, app, snap, decision, *, review_item_id=None, request_id=None, digest=None):
        return app.decide(review_item_id=review_item_id or snap.review_item_id,
                          snapshot_request_id=snap.request_id if request_id is None else request_id,
                          displayed_digest=snap.digest if digest is None else digest,
                          decision=decision, reviewer=REVIEWER)

    def approved(self, app, sid="s1"):
        """One review item, displayed and approved. Returns (records, rid, snap, decision)."""
        records, _report, rid = self.flagged_item(app, sid)
        snap = app.review_snapshot(rid)
        record = self.decide(app, snap, "approve")
        return records, rid, snap, record

    def proposal(self, app, proposal_id) -> dict:
        found = [p for p in app.list_proposals() if p["proposal_id"] == proposal_id]
        self.assertEqual(len(found), 1, proposal_id)
        return found[0]

    def location_observation(self, app, record, quote="in the kitchen"):
        start = record.text.index(quote)
        result = app.propose_observation(client_id=record.client_id, day=record.day,
                                         turn_id=record.turn_id, char_start=start,
                                         char_end=start + len(quote), quote=quote,
                                         speaker=record.speaker,
                                         interpretation="Reported location")
        self.assertTrue(result.accepted, result.reasons)
        return result.observation_id

    # ---- assertions
    def assertViolation(self, code, fn, *args, **kwargs):
        with self.assertRaises(ContractViolation) as caught:
            fn(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(str(caught.exception), code)

    def assertDenied(self, code, fn, *args, **kwargs):
        with self.assertRaises(PermissionDenied) as caught:
            fn(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(str(caught.exception), code)

    def assertNoReceipts(self, *apps):
        for app in apps:
            self.assertEqual(list(app.receipts()), [])

    def assertSimulatedReceipt(self, receipt, *, proposal_id, digest, decision_id, action):
        self.assertEqual(receipt["schema"], "daythread.receipt/1")
        self.assertEqual(receipt["proposal_id"], proposal_id)
        self.assertEqual(receipt["snapshot_digest"], digest)
        self.assertEqual(receipt["decision_id"], decision_id)
        self.assertEqual(receipt["action_type"], action["type"])
        self.assertEqual(receipt["target"], TARGET)
        self.assertEqual(receipt["payload"], action["payload"])
        self.assertIs(receipt["simulated"], True)
        self.assertIs(receipt["delivered"], False)
        self.assertEqual(receipt["note"], "local simulated receipt; nothing was sent")
