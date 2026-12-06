# Written by Claude Code (Opus 5.5) on 2026-12-05 from Swathi's expected values below, before the gate change (C9 red).
"""Review finding 1 (evidence/review/REVIEW-2026-12-04.md): the proposal's sources and K2/K3 are bound to the run record.

Swathi's expected values (written by her, Dec 5, 2026):
1. The gate compares each source's requested_at and sha256, and each posting's K2 and K3, against the saved
   run record, instead of trusting the proposal.
2. Any mismatch -> REFUSE with reason "run_record_mismatch" naming the field.
3. Applies in decide, approve and check_use.
4. The reviewer's probe (Nov 28 proposal with fresh timestamps and altered sources, K2, K3, real clock) ->
   REFUSE run_record_mismatch, not APPROVABLE or APPROVED.
5. Unchanged: the unchanged Nov 28 proposal under the real clock -> DEFER (data_too_old); the positive control
   under the labelled simulated clock -> APPROVED, use valid at +1 hour. (REFUSE still wins over DEFER for a
   mismatched proposal with old data.)

Added by Claude Code (Opus 5.5) on 2026-12-05 from Swathi's expected values 6 and 7 (written by her, Dec 5, 2026),
before the gate change (C9b red):
6. If a proposal is missing a board source that exists in the saved run record, the gate returns REFUSE with
   "run_record_mismatch" identifying the missing board (in decide, approve and check_use).
7. check_use requires the saved run record, so no caller can skip the validation.

check_use has no run record of its own, so these tests pass it as the keyword argument run_record.
"""

import copy
import unittest

from _support import HOUR, NO_PHRASES, NOV28_REVIEW, block_network, load_run_record, unblock_network
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


class Case12:
    def setUp(self):
        self.record = load_run_record()
        self.key = gate.posting_key("stripe", "8128744")
        self.proposal = gate.build_proposal(self.record, [self.key])
        self.evidence = {self.key: NO_PHRASES}

    def changed(self, change):
        proposal = copy.deepcopy(self.proposal)
        change(proposal)
        return proposal

    def probe(self, clock):
        """The reviewer's probe: fresh source timestamps, altered source hashes, altered K2 and K3."""
        now = gate._iso(clock.now())

        def change(p):
            for s in p["sources"]:
                s["requested_at"] = now
                s["sha256"] = "0" * 64
            p["postings"][0]["k2"] = "forged"
            p["postings"][0]["k3"] = "forged"

        return self.changed(change)

    def assertMismatch(self, reasons, field):
        found = [r for r in reasons if "run_record_mismatch" in r and field in r]
        self.assertTrue(found, f"no run_record_mismatch reason naming {field!r} in {reasons}")


class ReviewerProbeTests(Case12, unittest.TestCase):
    """Expected values 3 and 4: the probe is refused by each of decide, approve and check_use."""

    def test_decide_refuses_the_probe(self):
        clock = gate.real_clock()
        result = gate.decide(self.probe(clock), self.record, clock, self.evidence)
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "requested_at")

    def test_approve_refuses_the_probe(self):
        clock = gate.real_clock()
        probe = self.probe(clock)
        event = gate.approve(probe, self.record, clock, gate.OWNER, gate.fingerprint(probe), self.evidence)
        self.assertNotEqual(event["event"], "approval")
        self.assertEqual(event["outcome"], gate.REFUSE)
        self.assertMismatch(event["reasons"], "sha256")

    def test_check_use_refuses_an_approval_of_the_probe(self):
        # The approval the gate issued for the probe before this fix (REVIEW-2026-12-04.md finding 1).
        clock = gate.real_clock()
        probe = self.probe(clock)
        now = clock.now()
        approval = {"event": "approval", "outcome": gate.APPROVED, "fingerprint": gate.fingerprint(probe),
                    "approver": gate.OWNER, "timestamp": gate._iso(now),
                    "expiry": gate._iso(now + 24 * HOUR), "clock_source": "real", "reasons": []}
        result = gate.check_use(approval, probe, clock, run_record=self.record)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "k2")


class OneFieldTests(Case12, unittest.TestCase):
    """Expected values 1 and 2: one changed field at a time, under the simulated clock while the data is fresh."""

    def decide_one(self, change):
        return gate.decide(self.changed(change), self.record, sim(NOV28_REVIEW), self.evidence)

    def test_source_requested_at_mismatch_is_refused(self):
        result = self.decide_one(lambda p: p["sources"][0].update(requested_at="2026-11-28T22:59:00+00:00"))
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "requested_at")

    def test_source_sha256_mismatch_is_refused(self):
        result = self.decide_one(lambda p: p["sources"][0].update(sha256="0" * 64))
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "sha256")

    def test_posting_k2_mismatch_is_refused(self):
        result = self.decide_one(lambda p: p["postings"][0].update(k2="forged"))
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "k2")

    def test_posting_k3_mismatch_is_refused(self):
        result = self.decide_one(lambda p: p["postings"][0].update(k3="forged"))
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "k3")


class MissingSourceTests(Case12, unittest.TestCase):
    """Expected value 6: the Databricks source is left out; Stripe 8128744 alone stays, under the simulated clock."""

    def setUp(self):
        super().setUp()
        self.missing = self.changed(lambda p: p.update(sources=[s for s in p["sources"] if s["board"] != "databricks"]))

    def test_decide_refuses_a_missing_board_source(self):
        result = gate.decide(self.missing, self.record, sim(NOV28_REVIEW), self.evidence)
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "databricks")

    def test_approve_refuses_a_missing_board_source(self):
        event = gate.approve(self.missing, self.record, sim(NOV28_REVIEW), gate.OWNER,
                             gate.fingerprint(self.missing), self.evidence)
        self.assertNotEqual(event["event"], "approval")
        self.assertEqual(event["outcome"], gate.REFUSE)
        self.assertMismatch(event["reasons"], "databricks")

    def test_check_use_refuses_an_approval_of_a_missing_board_source(self):
        approval = {"event": "approval", "outcome": gate.APPROVED, "fingerprint": gate.fingerprint(self.missing),
                    "approver": gate.OWNER, "timestamp": gate._iso(NOV28_REVIEW),
                    "expiry": gate._iso(NOV28_REVIEW + 24 * HOUR), "clock_source": "simulated", "reasons": []}
        result = gate.check_use(approval, self.missing, sim(NOV28_REVIEW + HOUR), run_record=self.record)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "databricks")


class CheckUseRequiresRunRecordTests(Case12, unittest.TestCase):
    """Expected value 7: check_use cannot be called without the saved run record."""

    def test_check_use_without_the_run_record_fails(self):
        event = gate.approve(self.proposal, self.record, sim(NOV28_REVIEW), gate.OWNER,
                             gate.fingerprint(self.proposal), self.evidence)
        with self.assertRaises(TypeError):
            gate.check_use(event, self.proposal, sim(NOV28_REVIEW + HOUR))


class UnchangedBehaviourTests(Case12, unittest.TestCase):
    """Expected value 5."""

    def test_unchanged_nov28_proposal_under_the_real_clock_defers(self):
        result = gate.decide(self.proposal, self.record, gate.real_clock(), self.evidence)
        self.assertEqual(result["outcome"], gate.DEFER)
        self.assertTrue(any(r.startswith("data_too_old") for r in result["reasons"]), result["reasons"])
        self.assertFalse(any("run_record_mismatch" in r for r in result["reasons"]), result["reasons"])

    def test_positive_control_still_approved_and_valid_at_one_hour(self):
        event = gate.approve(self.proposal, self.record, sim(NOV28_REVIEW), gate.OWNER,
                             gate.fingerprint(self.proposal), self.evidence)
        self.assertEqual(event["event"], "approval")
        self.assertEqual(event["outcome"], gate.APPROVED)
        result = gate.check_use(event, self.proposal, sim(NOV28_REVIEW + HOUR), run_record=self.record)
        self.assertTrue(result["valid"], result["reasons"])
        self.assertEqual(result["outcome"], gate.APPROVED)

    def test_refuse_wins_over_defer_for_a_mismatch_with_old_data(self):
        mismatched = self.changed(lambda p: p["postings"][0].update(k2="forged"))
        result = gate.decide(mismatched, self.record, gate.real_clock(), self.evidence)
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertMismatch(result["reasons"], "k2")
        self.assertTrue(any(r.startswith("data_too_old") for r in result["reasons"]), result["reasons"])


if __name__ == "__main__":
    unittest.main()
