#!/usr/bin/env python3
"""The ten essential gate tests, G01-G10, written as skeletons before any gate code existed (2026-12-14).

Who wrote what
  * The scenarios and the code in this file: Claude Code, 2026-12-14, at Yash's request.
  * The EXPECTED outcome of every test: Yash Saraf, in the table tests/my-cases/g-expectations.csv
    (columns expected_result, expected_reason_code, expected_shortlist_effect, why).
    Claude Code wrote none of them, and this file contains none.

How each test behaves
  1. While any of its four expected values in the table is blank, the test FAILS and names the blank ones.
  2. Once they are written, but before the gate exists, the test is SKIPPED ("gate not implemented yet").
  3. Once the gate exists, the test runs its scenario and compares what the gate did with what Yash expected.

The scenario steps call the harness described in gate_test_support.py. Since 2026-12-16 (tests/gate_harness.py)
they run against the real gate code. No scenario below has changed since Yash's commit 7c1e2cd2; only this
docstring was updated. Any change to a scenario is recorded in CONTRACT.md section 15 with its date and Yash's
approval. Expected values are never changed to fit the code.

Run from the final-project folder:  python3 -B -m unittest discover -s tests -v
"""

import csv
import pathlib
import unittest

from gate_test_support import REASON_CODES, RESULTS, SHORTLIST_EFFECTS, get_harness

EXPECTATIONS = pathlib.Path(__file__).resolve().parent / "my-cases" / "g-expectations.csv"
FIELDS = ("expected_result", "expected_reason_code", "expected_shortlist_effect", "why")

# Test inputs (not expectations).
VALID_REASON = "Test input: a reason longer than twenty characters."
REASON_19 = "Too short: 19 chars"
OTHER_SITE = "https://other-site.example"


def one_character_changed(text):
    """The same text with its last character replaced: a one-character change."""
    return text[:-1] + ("x" if not text.endswith("x") else "y")


def read_expectations():
    """Yash's table, keyed by test_id. It tolerates what spreadsheet programs may add when saving: a byte-order
    mark (utf-8-sig), blank lines (including one above the header row), and spaces around column names.
    It never changes the file."""
    with open(EXPECTATIONS, newline="", encoding="utf-8-sig") as f:
        rows = [row for row in csv.reader(f) if any(cell.strip() for cell in row)]
    if not rows:
        return {}
    header = [name.strip() for name in rows[0]]
    table = {}
    for row in rows[1:]:
        record = dict(zip(header, row))
        table[(record.get("test_id") or "").strip()] = record
    return table


class EssentialGateTests(unittest.TestCase):

    def expected(self, test_id):
        row = read_expectations().get(test_id)
        if row is None:
            self.fail(f"{test_id}: no row for it in {EXPECTATIONS.name}")
        values = {name: (row.get(name) or "").strip() for name in FIELDS}
        missing = [name for name, value in values.items() if not value]
        if missing:
            self.fail(f"{test_id}: Yash has not written {', '.join(missing)} yet ({EXPECTATIONS.name})")
        problems = []
        if values["expected_result"] not in RESULTS:
            problems.append(f"expected_result {values['expected_result']!r} is not one of {sorted(RESULTS)}")
        if values["expected_reason_code"] not in REASON_CODES:
            problems.append(f"expected_reason_code {values['expected_reason_code']!r} is not in CONTRACT.md section 14")
        if values["expected_shortlist_effect"] not in SHORTLIST_EFFECTS:
            problems.append(f"expected_shortlist_effect {values['expected_shortlist_effect']!r} "
                            f"is not one of {sorted(SHORTLIST_EFFECTS)}")
        if problems:
            self.fail(f"{test_id}: " + "; ".join(problems))
        return values

    def compare(self, test_id, expected, outcome, effect):
        self.assertEqual(outcome.result, expected["expected_result"], f"{test_id}: result")
        self.assertEqual(outcome.reason_code or "none", expected["expected_reason_code"], f"{test_id}: reason code")
        self.assertEqual(effect, expected["expected_shortlist_effect"], f"{test_id}: shortlist effect")

    def require_on_shortlist(self, h, n):
        """A scenario precondition, not an expectation: the scenario needs card n on the shortlist first."""
        if h.shortlist_entry(n) is None:
            self.fail(f"setup: card {n} is not on the shortlist, so this scenario cannot run")

    def test_G01_card_text_changed_after_viewing(self):
        """G01 (checklist T1; CONTRACT C3.4, A2). I see card 1. Then one character of its posting text
        changes on disk. Then I approve it with a valid reason."""
        expected = self.expected("G01")
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        h.change_on_disk(1, "text", one_character_changed(card["text"]))
        outcome = h.submit(card, "approve", VALID_REASON)
        self.compare("G01", expected, outcome, h.effect_since(1, before))

    def test_G02_score_changed_after_viewing(self):
        """G02 (checklist T2; CONTRACT C2.1, C3.2). I see card 1. Then the agent's score for it changes on
        disk, and nothing else changes. Then I approve it with a valid reason."""
        expected = self.expected("G02")
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        h.change_on_disk(1, "score", card["score"] + 1)
        outcome = h.submit(card, "approve", VALID_REASON)
        self.compare("G02", expected, outcome, h.effect_since(1, before))

    def test_G03_reason_of_19_characters(self):
        """G03 (checklist T9; CONTRACT C4.3, A6). I approve card 1, unchanged, with a reason of exactly
        19 characters."""
        expected = self.expected("G03")
        self.assertEqual(len(REASON_19.strip()), 19)  # checks the test input itself
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        outcome = h.submit(card, "approve", REASON_19)
        self.compare("G03", expected, outcome, h.effect_since(1, before))

    def test_G04_normal_approval(self):
        """G04 (checklist T12; CONTRACT section 5). I approve card 1, unchanged, with a valid reason,
        through the review page, before expiry, not paused, and the fake board shows the posting live."""
        expected = self.expected("G04")
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        outcome = h.submit(card, "approve", VALID_REASON)
        self.compare("G04", expected, outcome, h.effect_since(1, before))

    def test_G05_proposal_expired_before_approval(self):
        """G05 (checklist T25, the "after" case; CONTRACT C7.1, C7.2). I see card 1. Then 25 hours pass
        after the listings were observed (the proposal expires 24 hours after observation). Then I approve
        it with a valid reason."""
        expected = self.expected("G05")
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        h.advance_clock(hours=25)
        outcome = h.submit(card, "approve", VALID_REASON)
        self.compare("G05", expected, outcome, h.effect_since(1, before))

    def test_G06_revoke_an_entry(self):
        """G06 (checklist T28; CONTRACT C9.1, C9.2). Card 1 is on the shortlist. I revoke its approval
        through the review page, with a valid reason."""
        expected = self.expected("G06")
        h = get_harness(self)
        h.submit(h.view_card(1), "approve", VALID_REASON)
        self.require_on_shortlist(h, 1)
        before = h.shortlist_entry(1)
        outcome = h.revoke(1, VALID_REASON)
        self.compare("G06", expected, outcome, h.effect_since(1, before))

    def test_G07_posting_changed_on_board_after_approval(self):
        """G07 (checklist T30, the verification case; CONTRACT C9.3, C10.6). Card 1 is on the shortlist.
        Then the board starts showing posting 1 with one character of its text changed. Then the live
        verification of card 1's entry runs."""
        expected = self.expected("G07")
        h = get_harness(self)
        card = h.view_card(1)
        h.submit(card, "approve", VALID_REASON)
        self.require_on_shortlist(h, 1)
        before = h.shortlist_entry(1)
        h.change_on_board(1, "text", one_character_changed(card["text"]))
        outcome = h.verify_entry(1)
        self.compare("G07", expected, outcome, h.effect_since(1, before))

    def test_G08_decision_posted_from_another_website(self):
        """G08 (checklist T36; CONTRACT A10, C11.2). A page from another website, open in my browser,
        submits an approval of card 1, with a valid reason, to the local server. Its Origin header is
        that other website."""
        expected = self.expected("G08")
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        outcome = h.submit(card, "approve", VALID_REASON, origin=OTHER_SITE)
        self.compare("G08", expected, outcome, h.effect_since(1, before))

    def test_G09_pause_file_deleted_by_hand(self):
        """G09 (checklist T42; CONTRACT C11.4, A8). I see card 1. Then I pause the system. Then the PAUSED
        file is deleted by hand, with no logged resume. Then I approve card 1 with a valid reason."""
        expected = self.expected("G09")
        h = get_harness(self)
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        h.pause()
        h.delete_pause_file_by_hand()
        outcome = h.submit(card, "approve", VALID_REASON)
        self.compare("G09", expected, outcome, h.effect_since(1, before))

    def test_G10_offline_simulated_approval(self):
        """G10 (checklist T34; CONTRACT C10.4, P3). Offline mode: no board at all, so liveness comes from
        saved fixtures. I approve card 1, unchanged, with a valid reason."""
        expected = self.expected("G10")
        h = get_harness(self, network="offline")
        before = h.shortlist_entry(1)
        card = h.view_card(1)
        outcome = h.submit(card, "approve", VALID_REASON)
        self.compare("G10", expected, outcome, h.effect_since(1, before))


if __name__ == "__main__":
    unittest.main()
