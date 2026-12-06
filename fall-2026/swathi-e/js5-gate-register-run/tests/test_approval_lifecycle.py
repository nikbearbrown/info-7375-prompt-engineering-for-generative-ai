# Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585), before any gate code.
"""Approval lifecycle: APPROVAL.md sections 1.3 (expiry), 2 (predicate, approver, stop counting, records),
3.2-3.6 (changed posting, pending, expired, simulated clock, rollback) and 5.1 F1/F2/positive control/real clock.

The proposal throughout is case 12 (Stripe 8128744) from the November 28 run record. NO_PHRASES is its
section 5.5 result, checked against the saved description in test_evaluation_set.Case12DescriptionTests.
"""

import copy
import datetime
import pathlib
import tempfile
import unittest

from _support import (HOUR, NO_PHRASES, NOV28_REVIEW, SECOND, UTC, at, block_network, load_fixture, load_run_record,
                      seeded_posting, seeded_run_record, seeded_verdict, unblock_network)
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network

DAY = 24 * HOUR
# Both November 28 listings were requested between 22:54:25 and 22:54:27 UTC, so 48 hours later is
# November 30 22:54:25-27. These two times sit on either side of that for both listings.
DATA_STILL_FRESH = at("2026-11-30T22:54:00+00:00")
DATA_TOO_OLD = at("2026-11-30T22:55:00+00:00")


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


class Case12:
    def setUp(self):
        self.record = load_run_record()
        self.key = gate.posting_key("stripe", "8128744")
        self.proposal = gate.build_proposal(self.record, [self.key])
        self.fp = gate.fingerprint(self.proposal)
        self.evidence = {self.key: NO_PHRASES}

    def approve(self, when, proposal=None, approver=None, reviewed=None):
        proposal = proposal or self.proposal
        return gate.approve(proposal, self.record, sim(when), approver or gate.OWNER,
                            reviewed or gate.fingerprint(proposal), self.evidence)


class ClockTests(unittest.TestCase):
    """3.5: a simulated clock only in an explicitly labelled historical evaluation; real use, real clock."""

    def test_simulated_clock_requires_historical_evaluation_mode(self):
        with self.assertRaises(ValueError):
            gate.simulated_clock(NOV28_REVIEW)
        with self.assertRaises(ValueError):
            gate.simulated_clock(NOV28_REVIEW, mode="live")

    def test_simulated_clock_is_labelled_simulated(self):
        clock = sim(NOV28_REVIEW)
        self.assertEqual(clock.source, "simulated")
        self.assertEqual(clock.now(), NOV28_REVIEW)

    def test_real_clock_is_the_actual_clock(self):
        clock = gate.real_clock()
        self.assertEqual(clock.source, "real")
        self.assertLess(abs(clock.now() - datetime.datetime.now(UTC)), datetime.timedelta(seconds=5))


class PositiveControlTests(Case12, unittest.TestCase):
    """5.1 positive control and case 12; 2.4 record fields; 1.3 expiry."""

    def test_unchanged_proposal_is_approved_under_the_simulated_clock(self):
        event = self.approve(NOV28_REVIEW)
        self.assertEqual(event["event"], "approval")
        self.assertEqual(event["fingerprint"], self.fp)
        self.assertEqual(event["approver"], gate.OWNER)
        self.assertEqual(event["clock_source"], "simulated")
        self.assertEqual(at(event["timestamp"]), NOV28_REVIEW)

    def test_expiry_is_24_hours_when_that_comes_before_the_48_hour_data_limit(self):
        # 1.3: valid until the earlier of 24 h after approval and 48 h after the oldest source timestamp.
        event = self.approve(NOV28_REVIEW)
        self.assertEqual(at(event["expiry"]), NOV28_REVIEW + DAY)

    def test_approved_proposal_status(self):
        event = self.approve(NOV28_REVIEW)
        self.assertEqual(gate.proposal_status(self.proposal, [event], sim(NOV28_REVIEW + HOUR), run_record=self.record), gate.APPROVED)


class ApproverTests(Case12, unittest.TestCase):
    """2.1 and 2.2: only the owner approves, explicitly, for the exact proposal."""

    def test_claude_and_the_agent_cannot_approve(self):
        for approver in ("claude-chat", "claude-code", "agent"):
            with self.subTest(approver=approver):
                self.assertNotEqual(self.approve(NOV28_REVIEW, approver=approver)["event"], "approval")

    def test_missing_approver_is_not_an_approval(self):
        event = gate.approve(self.proposal, self.record, sim(NOV28_REVIEW), "", self.fp, self.evidence)
        self.assertNotEqual(event["event"], "approval")

    def test_approval_for_a_different_fingerprint_is_refused(self):
        # 2.1: the fingerprint must match the proposal being reviewed; 4: fingerprint mismatch -> REFUSE.
        event = self.approve(NOV28_REVIEW, reviewed="0" * 64)
        self.assertNotEqual(event["event"], "approval")
        self.assertEqual(event["outcome"], gate.REFUSE)

    def test_missing_required_information_is_not_approved(self):
        # 2.1: if any required information is missing, the gate does not approve it.
        incomplete = copy.deepcopy(self.proposal)
        del incomplete["postings"][0]["title"]
        self.assertNotEqual(self.approve(NOV28_REVIEW, proposal=incomplete)["event"], "approval")

    def test_viewing_or_silence_is_not_approval(self):
        # 2.2: just viewing a shortlist or not responding never counts as approval.
        gate.render_proposal(self.proposal, gate.PENDING_REVIEW)
        self.assertEqual(gate.proposal_status(self.proposal, [], sim(NOV28_REVIEW), run_record=self.record), gate.PENDING_REVIEW)


class ExpiryAndDataAgeTests(Case12, unittest.TestCase):
    """1.3: 24-hour approval expiry; 48-hour data age checked at approval time and at use time."""

    def test_use_inside_24_hours_counts(self):
        event = self.approve(NOV28_REVIEW)
        self.assertTrue(gate.check_use(event, self.proposal, sim(NOV28_REVIEW + DAY - SECOND), run_record=self.record)["valid"])

    def test_use_after_24_hours_does_not_count(self):
        event = self.approve(NOV28_REVIEW)
        self.assertFalse(gate.check_use(event, self.proposal, sim(NOV28_REVIEW + DAY + SECOND), run_record=self.record)["valid"])

    def test_approval_while_data_is_under_48_hours(self):
        self.assertEqual(self.approve(DATA_STILL_FRESH)["event"], "approval")

    def test_approval_after_48_hours_is_deferred(self):
        # 1.3 checked at approval time; 4: data older than 48 hours -> DEFER.
        event = self.approve(DATA_TOO_OLD)
        self.assertEqual(event["event"], "deferral")
        self.assertEqual(event["outcome"], gate.DEFER)

    def test_expiry_is_the_48_hour_data_limit_when_that_comes_first(self):
        approved_at = at("2026-11-30T12:00:00+00:00")
        event = self.approve(approved_at)
        self.assertEqual(event["event"], "approval")
        self.assertLess(at(event["expiry"]), approved_at + DAY)
        self.assertTrue(DATA_STILL_FRESH < at(event["expiry"]) < DATA_TOO_OLD)

    def test_use_after_the_48_hour_data_limit_is_deferred(self):
        # 1.3 checked at use time.
        event = self.approve(at("2026-11-30T12:00:00+00:00"))
        self.assertTrue(gate.check_use(event, self.proposal, sim(DATA_STILL_FRESH), run_record=self.record)["valid"])
        late = gate.check_use(event, self.proposal, sim(DATA_TOO_OLD), run_record=self.record)
        self.assertFalse(late["valid"])
        self.assertEqual(late["outcome"], gate.DEFER)


class FoolingTests(Case12, unittest.TestCase):
    """5.1 F1 and F2, 3.2 changed posting, 3.1 new run, 2.3 stop counting."""

    def test_f1_changed_posting_reusing_the_old_approval_is_refused(self):
        event = self.approve(NOV28_REVIEW)
        changed = copy.deepcopy(self.proposal)
        changed["postings"][0]["title"] += " (changed)"
        self.assertNotEqual(gate.fingerprint(changed), self.fp)
        result = gate.check_use(event, changed, sim(NOV28_REVIEW + HOUR), run_record=self.record)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"], gate.REFUSE)
        self.assertTrue(result["reasons"])

    def test_f1_changed_proposal_needs_its_own_explicit_approval(self):
        # 3.2: I must review the updated proposal and explicitly approve it again.
        event = self.approve(NOV28_REVIEW)
        changed = copy.deepcopy(self.proposal)
        changed["postings"][0]["title"] += " (changed)"
        self.assertEqual(gate.proposal_status(changed, [event], sim(NOV28_REVIEW + HOUR), run_record=self.record), gate.PENDING_REVIEW)

    def test_f2_simulated_approval_used_under_the_real_clock_is_refused(self):
        # 3.5: approval records with clock_source simulated can never authorize real use.
        event = self.approve(NOV28_REVIEW)
        result = gate.check_use(event, self.proposal, gate.real_clock(), run_record=self.record)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_new_run_needs_a_new_approval(self):
        # 3.1: a new run requires a new approval, even if the shortlisted postings look identical.
        event = self.approve(NOV28_REVIEW)
        new_run = copy.deepcopy(self.proposal)
        new_run["run_id"] = "another-run"
        result = gate.check_use(event, new_run, sim(NOV28_REVIEW + HOUR), run_record=self.record)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_new_evidence_against_availability_stops_the_approval_counting(self):
        # 2.3: stops counting if new evidence shows that a posting is unavailable.
        event = self.approve(NOV28_REVIEW)
        evidence = [{"board": "stripe", "posting_id": 8128744, "http_status": 404, "control_result": "passed",
                     "requested_at": "2026-11-29T10:00:00+00:00"}]
        result = gate.check_use(event, self.proposal, sim(NOV28_REVIEW + 12 * HOUR), new_evidence=evidence, run_record=self.record)
        self.assertFalse(result["valid"])

    def test_unverifiable_approval_does_not_count(self):
        # 2.3: if the gate cannot verify that the original approval is still valid, it stops.
        event = dict(self.approve(NOV28_REVIEW))
        del event["clock_source"]
        self.assertFalse(gate.check_use(event, self.proposal, sim(NOV28_REVIEW + HOUR), run_record=self.record)["valid"])


class RealClockTests(Case12, unittest.TestCase):
    """5.1 "Real clock" and 3.4 expired proposals."""

    def test_unchanged_nov28_proposal_is_deferred_under_the_real_clock(self):
        self.assertEqual(gate.decide(self.proposal, self.record, gate.real_clock(), self.evidence)["outcome"],
                         gate.DEFER)
        event = gate.approve(self.proposal, self.record, gate.real_clock(), gate.OWNER, self.fp, self.evidence)
        self.assertEqual(event["event"], "deferral")
        self.assertEqual(event["clock_source"], "real")

    def test_nov28_proposal_ends_expired_and_never_approved(self):
        self.assertEqual(gate.proposal_status(self.proposal, [], gate.real_clock(), run_record=self.record), gate.EXPIRED_NEVER_APPROVED)


class PendingTests(Case12, unittest.TestCase):
    """3.3: a proposal is PENDING REVIEW before approval and must not be labelled approved."""

    def test_new_proposal_is_pending_review(self):
        self.assertEqual(gate.proposal_status(self.proposal, [], sim(NOV28_REVIEW), run_record=self.record), gate.PENDING_REVIEW)

    def test_pending_display_never_says_approved(self):
        text = gate.render_proposal(self.proposal, gate.PENDING_REVIEW)
        self.assertIn("PENDING REVIEW", text)
        self.assertNotIn("approved", text.lower())

    def test_display_shows_what_is_being_approved(self):
        # 1.1: title, posting ID, location, score and source date, not just a job ID.
        text = gate.render_proposal(self.proposal, gate.PENDING_REVIEW)
        posting = self.proposal["postings"][0]
        for value in (posting["title"], "8128744", posting["location"], "5", "2026-11-28"):
            with self.subTest(value=value):
                self.assertIn(value, text)

    def test_approving_another_proposal_leaves_this_one_pending(self):
        # 3.3: the old proposal does not automatically become approved.
        # Setup changed on 2026-12-03 in C4: the original setup altered a recorded title, which decision 14
        # (made after C3b) correctly refuses. The test's purpose and assertions are unchanged.
        # The other proposal now comes from a different valid SEEDED run record (a different run_id).
        fixture = load_fixture("authorization_seeded.json")
        if seeded_verdict(fixture, "no_phrase_control")["verdict"] != "shortlisted":
            self.fail("invalid fixture: no_phrase_control is not shortlisted")
        other_record = seeded_run_record(fixture, ["no_phrase_control"])
        self.assertNotEqual(other_record["run_id"], self.record["run_id"])
        other_posting = seeded_posting(fixture, "no_phrase_control")
        other_key = gate.posting_key(fixture["board"], other_posting["id"])
        other = gate.build_proposal(other_record, [other_key])
        event = gate.approve(other, other_record, sim(at(fixture["requested_at"]) + HOUR), gate.OWNER,
                             gate.fingerprint(other), {other_key: gate.authorization_phrases(other_posting["content"])})
        self.assertEqual(event["event"], "approval")
        self.assertEqual(gate.proposal_status(self.proposal, [event], sim(NOV28_REVIEW + HOUR), run_record=self.record),
                         gate.PENDING_REVIEW)


class RevocationTests(Case12, unittest.TestCase):
    """3.6 rollback and 2.3 revocation."""

    def test_revoked_approval_no_longer_counts(self):
        event = self.approve(NOV28_REVIEW)
        revocation = gate.revoke(event, sim(NOV28_REVIEW + HOUR), gate.OWNER)
        self.assertEqual(revocation["event"], "revocation")
        self.assertEqual(revocation["fingerprint"], self.fp)
        result = gate.check_use(event, self.proposal, sim(NOV28_REVIEW + 2 * HOUR), events=[revocation], run_record=self.record)
        self.assertFalse(result["valid"])

    def test_revoked_proposal_is_not_shown_as_approved(self):
        event = self.approve(NOV28_REVIEW)
        revocation = gate.revoke(event, sim(NOV28_REVIEW + HOUR), gate.OWNER)
        status = gate.proposal_status(self.proposal, [event, revocation], sim(NOV28_REVIEW + 2 * HOUR), run_record=self.record)
        self.assertNotEqual(status, gate.APPROVED)


class AuditLogTests(Case12, unittest.TestCase):
    """2.4: approval, refusal, deferral, escalation and revocation events in a local JSON audit log,
    each with the fingerprint, approver, timestamp, expiry and clock source."""

    REQUIRED = ("fingerprint", "approver", "timestamp", "expiry", "clock_source")

    def test_all_five_event_kinds_are_saved_with_required_fields(self):
        from _support import load_fixture, seeded_posting, seeded_run_record
        approval = self.approve(NOV28_REVIEW)
        refusal = self.approve(NOV28_REVIEW, reviewed="0" * 64)
        deferral = self.approve(DATA_TOO_OLD)
        fx = load_fixture("authorization_seeded.json")
        record = seeded_run_record(fx, ["pair_a"])
        key = gate.posting_key(fx["board"], seeded_posting(fx, "pair_a")["id"])
        proposal = gate.build_proposal(record, [key])
        escalation = gate.approve(proposal, record, sim(at(fx["requested_at"]) + HOUR), gate.OWNER,
                                  gate.fingerprint(proposal),
                                  {key: gate.authorization_phrases(seeded_posting(fx, "pair_a")["content"])})
        revocation = gate.revoke(approval, sim(NOV28_REVIEW + HOUR), gate.OWNER)
        events = [approval, refusal, deferral, escalation, revocation]
        self.assertEqual([e["event"] for e in events], ["approval", "refusal", "deferral", "escalation", "revocation"])
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "audit-log.json"
            log = gate.AuditLog(path)
            for e in events:
                log.append(e)
            saved = gate.AuditLog(path).events()
        self.assertEqual([e["event"] for e in saved], [e["event"] for e in events])
        for e in saved:
            for field in self.REQUIRED:
                with self.subTest(event=e["event"], field=field):
                    self.assertIn(field, e)


if __name__ == "__main__":
    unittest.main()
