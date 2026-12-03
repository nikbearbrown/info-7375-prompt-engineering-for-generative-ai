# Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585), before any gate code.
"""Attention budget: APPROVAL.md section 6 (5 items per review, order, overflow, what an approval covers)."""

import unittest

from _support import HOUR, NOV28_REVIEW, at, block_network, load_run_record, unblock_network
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network

FRESH = "2026-12-03T12:00:00+00:00"


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


def item(kind, posting_id, score=None, board="seeded-board", requested_at=FRESH):
    return {"board": board, "posting_id": posting_id, "kind": kind, "score": score, "requested_at": requested_at}


# Eight queue items, all on one board with seven-digit IDs.
EIGHT = [
    item("I cannot tell", "9000104"), item("shortlisted", "9000202", 6), item("I cannot tell", "9000101"),
    item("escalated", "9000301", 8), item("shortlisted", "9000201", 6), item("I cannot tell", "9000103"),
    item("shortlisted", "9000203", 7), item("I cannot tell", "9000102"),
]


def ids(items):
    return [str(i["posting_id"]) for i in items]


class OrderTests(unittest.TestCase):
    def test_review_order(self):
        # 6.2: escalated first; shortlisted by score high to low, then posting ID; "I cannot tell" last by ID.
        self.assertEqual(ids(gate.order_queue(EIGHT)),
                         ["9000301", "9000203", "9000201", "9000202", "9000101", "9000102", "9000103", "9000104"])


class EightItemTests(unittest.TestCase):
    """6.5: a queue of 8 with a budget of 5."""

    def setUp(self):
        self.session = gate.plan_review_session(EIGHT, sim(at(FRESH) + HOUR))

    def test_five_presented_three_deferred(self):
        self.assertEqual(len(self.session["presented"]), 5)
        self.assertEqual(len(self.session["deferred"]), 3)

    def test_first_five_in_review_order_are_presented(self):
        # 6.3: the agent shows the first 5 and defers the rest.
        self.assertEqual(ids(self.session["presented"]), ["9000301", "9000203", "9000201", "9000202", "9000101"])
        self.assertEqual(ids(self.session["deferred"]), ["9000102", "9000103", "9000104"])

    def test_none_dropped(self):
        # 6.5: none of the 8 is silently dropped.
        kept = ids(self.session["presented"]) + ids(self.session["deferred"]) + ids(self.session["expired"])
        self.assertEqual(sorted(kept), sorted(ids(EIGHT)))

    def test_deferred_items_keep_id_reason_timestamp_and_status(self):
        # 6.3: the remaining items stay in a visible queue with their IDs, reasons, original data timestamps
        # and status; 6.5 the gate records which were deferred and why.
        for d in self.session["deferred"]:
            with self.subTest(posting_id=d["posting_id"]):
                self.assertTrue(d["posting_id"])
                self.assertTrue(d["reason"])
                self.assertEqual(d["requested_at"], FRESH)
                self.assertTrue(d["status"])

    def test_nothing_is_approved_by_planning(self):
        # 6.1 and 6.5: the agent never approves anything automatically.
        for i in self.session["presented"] + self.session["deferred"]:
            self.assertNotEqual(i.get("status"), gate.APPROVED)


class Nov28QueueTests(unittest.TestCase):
    """6.4 example: 1 shortlisted and 15 uncertain postings."""

    @classmethod
    def setUpClass(cls):
        cls.record = load_run_record()

    def setUp(self):
        self.items = gate.review_items(self.record)
        self.session = gate.plan_review_session(self.items, sim(NOV28_REVIEW))

    def test_queue_has_1_shortlisted_and_15_uncertain(self):
        kinds = [i["kind"] for i in self.items]
        self.assertEqual(kinds.count("shortlisted"), 1)
        self.assertEqual(kinds.count("I cannot tell"), 15)
        self.assertEqual(len(self.items), 16)

    def test_first_session_presents_5_and_defers_11(self):
        self.assertEqual(len(self.session["presented"]), 5)
        self.assertEqual(len(self.session["deferred"]), 11)

    def test_shortlisted_posting_is_presented_first(self):
        self.assertTrue(gate.same_posting(self.session["presented"][0]["posting_id"], "8128744"))

    def test_proposal_contains_only_8128744(self):
        proposal = gate.session_proposal(self.session, self.record)
        self.assertEqual([(p["board"], str(p["posting_id"])) for p in proposal["postings"]],
                         [("stripe", "8128744")])

    def test_overflow_is_later_marked_expired_never_reviewed(self):
        # 6.3: before the next session the 48-hour limit is checked again; expired items are marked
        # "expired, never reviewed" rather than silently disappearing.
        later = gate.plan_review_session(self.session["deferred"], sim(at("2026-11-30T23:00:00+00:00")))
        self.assertEqual(later["presented"], [])
        self.assertEqual(len(later["expired"]), 11)
        for i in later["expired"]:
            self.assertEqual(i["status"], gate.EXPIRED_NEVER_REVIEWED)
        self.assertEqual(gate.EXPIRED_NEVER_REVIEWED, "expired, never reviewed")


if __name__ == "__main__":
    unittest.main()
