#!/usr/bin/env python3
"""My three gate tests, Y01-Y03.

Who did what
  * Yash Saraf SELECTED the three scenarios and their EXPECTED OUTCOMES, and approved them on 2026-12-16.
    His approved wording is quoted, unchanged, in each test's docstring.
  * Claude Code WROTE THIS TEST IMPLEMENTATION on 2026-12-16, at Yash's request: the set-up steps, the calls
    to the planned harness, the test inputs (the valid reason text and the unlisted approver's name), and the
    assertions that encode Yash's expected outcomes. It adds no expectation beyond the ones Yash approved;
    the "set-up checks" only confirm that a scenario's starting situation exists.

These tests call the harness described in gate_test_support.py. Since 2026-12-16 (tests/gate_harness.py, written by
Claude Code) they run against the real gate code, with synthetic postings and a fake board. Nothing in this file
was changed to make them pass; this paragraph is the only change since Yash's commit 7c1e2cd2.

Run from the final-project folder:  python3 -B -m unittest discover -s tests -v
"""

import unittest

from gate_test_support import get_harness

# Test inputs written by Claude Code. They are not expectations.
VALID_REASON = "Test input: a reason longer than twenty characters."
UNLISTED_APPROVER = "Unlisted Approver"  # a fictional name that is not on the approver list (CONTRACT C1.1)


class MyGateTests(unittest.TestCase):

    def require_approved_entry(self, h, n):
        """A set-up check, not an expectation: the scenario starts from card n as an approved, real entry."""
        entry = h.shortlist_entry(n)
        if entry is None or entry["status"] != "approved" or entry["simulated"]:
            self.fail(f"set-up: card {n} is not an approved, real shortlist entry, so this scenario cannot run")

    def test_Y01_empty_reason_is_refused(self):
        """Y01, checklist T8, CONTRACT C4.2, C4.3, A6.

        Yash's approved scenario (2026-12-16): "An approval with an empty reason must be refused with
        reason_missing, leaving the shortlist unchanged."
        """
        h = get_harness(self)
        view_before = h.shortlist_view()
        entry_before = h.shortlist_entry(1)
        card = h.view_card(1)

        outcome = h.submit(card, "approve", "")

        self.assertEqual(outcome.result, "refused", "Y01: the approval must be refused")
        self.assertEqual(outcome.reason_code, "reason_missing", "Y01: the reason code must be reason_missing")
        self.assertEqual(h.effect_since(1, entry_before), "unchanged", "Y01: card 1's entry must be unchanged")
        self.assertEqual(h.shortlist_view(), view_before, "Y01: the shortlist must be unchanged")

    def test_Y02_unauthorized_approver_is_refused(self):
        """Y02, checklist T13, CONTRACT C1.1, A1.

        Yash's approved scenario (2026-12-16): "An unauthorized approver must be refused with
        approver_not_allowed, leaving the shortlist unchanged."
        """
        h = get_harness(self)
        view_before = h.shortlist_view()
        entry_before = h.shortlist_entry(1)
        card = h.view_card(1)

        outcome = h.submit(card, "approve", VALID_REASON, approver=UNLISTED_APPROVER)

        self.assertEqual(outcome.result, "refused", "Y02: the approval must be refused")
        self.assertEqual(outcome.reason_code, "approver_not_allowed",
                         "Y02: the reason code must be approver_not_allowed")
        self.assertEqual(h.effect_since(1, entry_before), "unchanged", "Y02: card 1's entry must be unchanged")
        self.assertEqual(h.shortlist_view(), view_before, "Y02: the shortlist must be unchanged")

    def test_Y03_entry_becomes_stale_after_seven_days(self):
        """Y03, checklist T27, CONTRACT C7.3, C7.4.

        Yash's approved scenario (2026-12-16): "After more than seven days without live verification, an
        approved posting must become stale, stay visible and stop counting as currently approved."

        Additional expectation approved by Yash (2026-12-16): reading a shortlist entry must not change its
        status. So the entry, read after the clock moves but before h.update_staleness(), is still "approved".

        Staleness is applied by the explicit harness operation h.update_staleness(), at the harness clock's
        time. The seven-day clock starts at the later of the initial successful live check and the latest
        successful verification (confirmed by Yash, 2026-12-16; gate_test_support.py).
        """
        h = get_harness(self)
        h.submit(h.view_card(1), "approve", VALID_REASON)
        self.require_approved_entry(h, 1)

        h.advance_clock(days=7, hours=1)  # more than seven days, with no verification in between
        self.assertEqual(h.shortlist_entry(1)["status"], "approved", "Y03: reading the entry must not change its status")
        h.update_staleness()

        entry = h.shortlist_entry(1)
        view = h.shortlist_view()
        self.assertIsNotNone(entry, "Y03: the entry must stay visible")
        self.assertEqual(entry["status"], "stale", "Y03: the entry must become stale")
        self.assertIn(1, view["stale"], "Y03: the shortlist page must still show it, as stale")
        self.assertNotIn(1, view["currently_approved"], "Y03: it must stop counting as currently approved")


if __name__ == "__main__":
    unittest.main()
