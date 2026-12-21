"""Which date picks the policy version: tests written from Mayank's decisions D2 and D3
(notes/decisions-mayank.md, recorded 2026-12-20T05:24:05Z and 05:37:34Z), BEFORE the checker was changed.

Written by Claude Code from his words. Each test quotes the part of his answer it checks.
One test (marked EXTENSION) went beyond his words; he confirmed it in D4 (2026-12-20T05:45:14Z).

The ticket record (booking date, whether the booking changed) is passed separately from the claims:
D3.2 "The booking date should come from the ticket record, not from Claude reading the text."
"""
from __future__ import annotations

import unittest

from source_check.checker import HOLD, PASS, check_answer

REFUND = [
    {"topic": "refund request", "version": "RFD-2024-06", "effective": "2024-06-01",
     "relation": "within", "amount": 30, "unit": "days", "anchor": "purchase", "line": "30 days of purchase."},
    {"topic": "refund request", "version": "RFD-2026-01", "effective": "2026-01-15",
     "relation": "within", "amount": 90, "unit": "days", "anchor": "purchase", "line": "90 days of purchase."},
    {"topic": "refund request", "version": "RFD-2027-03", "effective": "2027-03-01",
     "relation": "within", "amount": 60, "unit": "days", "anchor": "purchase", "line": "60 days of purchase."},
]
# A travel-anchored topic with a change (synthetic fixture for these tests only).
BEREAVEMENT = [
    {"topic": "bereavement fare", "version": "BRV-2026-03", "effective": "2026-03-01",
     "relation": "before", "amount": 0, "unit": "days", "anchor": "travel", "line": "Request before travel."},
    {"topic": "bereavement fare", "version": "BRV-2027-01", "effective": "2027-01-01",
     "relation": "before", "amount": 7, "unit": "days", "anchor": "travel", "line": "Request 7 days before travel."},
]
POLICIES = REFUND + BEREAVEMENT


def refund(amount, anchor="purchase"):
    return {"topic": "refund request", "relation": "within", "amount": amount, "unit": "days", "anchor": anchor}


def ticket(booking_date="2026-02-01", booking_changed=False, **extra):
    t = {"booking_date": booking_date, "booking_changed": booking_changed}
    t.update(extra)
    return t


def reasons(d):
    return " | ".join(d.reasons)


class BookingDatePicksVersion(unittest.TestCase):
    def test_booking_version_used_when_policy_unchanged(self):
        """D2: 'the booking date' picks the version. Booked under 90 days, still 90 days today: PASS."""
        d = check_answer([refund(90)], POLICIES, ticket("2026-02-01"), today="2026-12-20")
        self.assertEqual(d.verdict, PASS, reasons(d))
        self.assertEqual(d.policy_version, "RFD-2026-01")

    def test_old_booking_uses_old_version_not_todays(self):
        """D2: a booking made under RFD-2024-06 (30 days) is judged by 30 days, not by a version from after it."""
        d = check_answer([refund(30)], POLICIES, ticket("2025-03-01"), today="2025-12-01")
        self.assertEqual(d.verdict, PASS, reasons(d))
        self.assertEqual(d.policy_version, "RFD-2024-06")

    def test_policy_changed_since_booking_holds(self):
        """D3.1: 'the checker also looks at today's version ... If the two doesnt match on the claim, it's a HOLD
        with a "policy changed since booking" reason, and a person decides.'
        Booked 2027-02-10 under 90 days; on 2027-03-05 the rule is 60 days."""
        d = check_answer([refund(90)], POLICIES, ticket("2027-02-10"), today="2027-03-05")
        self.assertEqual(d.verdict, HOLD)
        self.assertIn("policy changed since booking", reasons(d))
        self.assertIn("RFD-2026-01", d.policy_version)   # the booking version is named
        self.assertIn("RFD-2027-03", d.policy_version)   # and so is today's

    def test_claim_matching_only_todays_version_holds(self):
        """D2: the booking version decides. A claim that matches only today's rule is wrong for this customer."""
        d = check_answer([refund(60)], POLICIES, ticket("2027-02-10"), today="2027-03-05")
        self.assertEqual(d.verdict, HOLD)

    def test_travel_anchored_topic_uses_booking_version_and_checks_today(self):
        """D3.1, asked about topics tied to travel: 'Yes, the booking date still picks the version' plus today's check."""
        claim = {"topic": "bereavement fare", "relation": "before", "amount": 0, "unit": "days", "anchor": "travel"}
        d = check_answer([claim], POLICIES, ticket("2026-12-01"), today="2027-01-10")
        self.assertEqual(d.verdict, HOLD)
        self.assertIn("policy changed since booking", reasons(d))

    def test_no_version_in_effect_on_booking_date_holds(self):
        """D3.2: 'Without a booking date I can't pick a version' -- same when no version existed yet on that date."""
        d = check_answer([refund(30)], POLICIES, ticket("2024-01-01"), today="2025-01-01")
        self.assertEqual(d.verdict, HOLD)


class MissingBookingDate(unittest.TestCase):
    def test_missing_booking_date_holds(self):
        """D3.2: 'HOLD. Without a booking date I can't pick a version, so the claim can't be checked.'"""
        t = ticket(); t.pop("booking_date")
        d = check_answer([refund(90)], POLICIES, t, today="2026-12-20")
        self.assertEqual(d.verdict, HOLD)
        self.assertIn("booking date", reasons(d))

    def test_no_fallback_to_latest_version(self):
        """D3.2: 'falling to the latest version is how a wrong answer gets a PASS.'
        The claim matches today's version exactly; with no booking date it must still HOLD."""
        d = check_answer([refund(90)], POLICIES, ticket(None), today="2026-12-20")
        self.assertEqual(d.verdict, HOLD)

    def test_unreadable_booking_date_holds(self):
        """D3.2: 'missing or unreadable' -> HOLD."""
        for bad in ("", "next Tuesday", "2026-13-45", "02/01/2026", 20260201):
            d = check_answer([refund(90)], POLICIES, ticket(bad), today="2026-12-20")
            self.assertEqual(d.verdict, HOLD, bad)
            self.assertIn("booking date", reasons(d), bad)

    def test_booking_date_inside_a_claim_is_not_used(self):
        """D3.2: 'The booking date should come from the ticket record, not from Claude reading the text.'
        A claim carrying its own booking date breaks the claim contract.
        Fixed for review finding #14 (D14): the ticket now has a good booking date and the claim is otherwise right,
        so only the contract check can HOLD it (before, a missing booking date HOLDed it first)."""
        c = refund(90); c["booking_date"] = "2024-07-01"
        self.assertEqual(check_answer([refund(90)], POLICIES, ticket("2026-02-01"), today="2026-12-20").verdict, PASS)
        d = check_answer([c], POLICIES, ticket("2026-02-01"), today="2026-12-20")
        self.assertEqual(d.verdict, HOLD)
        self.assertIn("breaks the contract", reasons(d))


class AnchorsAndRebooking(unittest.TestCase):
    def test_anchor_mismatch_holds(self):
        """D3.3: '"90 days of travel" vs "90 days of booking" should HOLD.'"""
        d = check_answer([refund(90, anchor="travel")], POLICIES, ticket("2026-02-01"), today="2026-12-20")
        self.assertEqual(d.verdict, HOLD)

    def test_changed_booking_holds(self):
        """D3.3: 'for v1 any changed booking HOLDs until the rule is written down.' The claim is otherwise correct."""
        d = check_answer([refund(90)], POLICIES, ticket("2026-02-01", booking_changed=True), today="2026-12-20")
        self.assertEqual(d.verdict, HOLD)
        self.assertIn("booking was changed", reasons(d))

    def test_EXTENSION_unknown_changed_status_holds(self):
        """EXTENSION by Claude Code, not in Mayank's words: if the ticket record does not say whether the booking
        changed, treat it as unknown and HOLD (his 'can't be checked is a HOLD' rule applied to this field).
        Confirmed by Mayank in D4 (2026-12-20T05:45:14Z): "yes"."""
        t = ticket("2026-02-01"); t.pop("booking_changed")
        d = check_answer([refund(90)], POLICIES, t, today="2026-12-20")
        self.assertEqual(d.verdict, HOLD)


if __name__ == "__main__":
    unittest.main()
