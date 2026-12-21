"""The coverage check from Mayank's D8.5 (notes/decisions-mayank.md, FP-CP12), written BEFORE coverage.py existed.
Written by Claude Code from his words. It is the independent check: plain Python over the raw draft, not Claude
and not the policy checker. EXTENSION = beyond his words, flagged for him."""
from __future__ import annotations

import unittest

from tests.helpers import NOW, RIGHT, RIGHT_CLAIMS, FakeExtract, as_text, claim, make_root

from source_check import coverage, loop
from source_check.store import Store

REFUND_Q = "You can request a refund within 90 days of buying your ticket"


def refund(quote=REFUND_Q, relation="within", amount=90, unit="days", negated=False):
    return claim("refund request", relation, amount, unit, "purchase", quote, negated)


class Step1Quotes(unittest.TestCase):
    def test_quote_must_be_exact_substring_and_position_recorded(self):
        """D8.5 step 1: 'every claim's source_quote is an exact substring of the draft and records where it sits.'"""
        r = coverage.check(RIGHT, [refund()])
        self.assertEqual(r.problems, [])
        self.assertEqual(r.spans, [(RIGHT.index(REFUND_Q), RIGHT.index(REFUND_Q) + len(REFUND_Q))])
        r = coverage.check(RIGHT, [refund("You can request a refund within 90 days of your flight")])
        self.assertTrue(any("source_quote" in p for p in r.problems))


class Step2Uncovered(unittest.TestCase):
    """D8.5 step 2: 'Every flagged word has to fall inside some claim's quote. Any sentence with a promise word but no
    claim covering it is HOLD, with "uncovered promise in sentence N".'"""
    FLAGGED = [  # one per category he listed, as a second sentence nobody extracted
        ("numbers", "It takes seven days to process."), ("numbers", "You get 15% back."),
        ("money", "There is a $50 charge."), ("money", "You will get a voucher."), ("money", "The amount is in CAD."),
        ("time", "Processing takes 5 business days."), ("time", "There is a 24-hour hold."),
        ("time", "Allow a full day for that."),
        ("condition", "This applies only if you booked online."), ("condition", "Do it prior to boarding."),
        ("condition", "Ask no later than Friday."), ("condition", "Unless you upgrade, it stays."),
        ("negation", "Basic fares are non-refundable."), ("negation", "We never charge for that."),
        ("anchor", "Count from the date of booking."), ("anchor", "Check in before departure."),
        ("promise", "We will reimburse your hotel."), ("promise", "The fee is waived."),
        ("promise", "Seats are guaranteed."), ("promise", "You're entitled to a meal."),
        ("commitment", "WE WILL sort it out."), ("commitment", "You're eligible for more."),
    ]

    def test_each_category_flagged_when_uncovered(self):
        for cat, extra in self.FLAGGED:
            draft = f"{RIGHT} {extra}"
            r = coverage.check(draft, [refund()])
            self.assertTrue(any("uncovered promise in sentence 2" in p for p in r.problems), (cat, extra, r.problems))

    def test_case_insensitive(self):
        """D8.5: 'case insensitive'."""
        r = coverage.check(f"{RIGHT} WE WILL REFUND THE FEE.", [refund()])
        self.assertTrue(r.problems)

    def test_covered_words_are_fine(self):
        self.assertEqual(coverage.check(RIGHT, [refund()]).problems, [])

    def test_plain_sentence_without_flags_is_fine(self):
        """A sentence with nothing flagged needs no claim."""
        self.assertEqual(coverage.check(f"{RIGHT} Thanks for flying with us.", [refund()]).problems, [])

    def test_uncovered_promise_holds_even_when_the_checker_would_pass(self):
        """The coverage check is independent of the policy checker: the extracted claim is right, the dropped one
        is not checked at all, so the answer must HOLD."""
        draft = f"{RIGHT} We will also waive the change fee."
        store = Store(make_root())
        r = loop.process(store, {"ticket_id": "T1", "draft": draft}, FakeExtract({draft: [as_text([refund()])]}), NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertIn("uncovered promise in sentence 2", " ".join(r["reasons"]))


class Step3QuoteMatchesFields(unittest.TestCase):
    def test_relation_flip_caught(self):
        """D8.5 step 3: '"after" in the quote with timing: before is a mismatch.' This is the controlled-failure shape:
        Claude writes 'before' (which matches the policy), but the quote it had to copy still says 'after'."""
        d = "You can claim the bereavement fare after your trip."
        c = claim("bereavement fare", "before", 0, "days", "travel", "You can claim the bereavement fare after your trip")
        r = coverage.check(d, [c])
        self.assertTrue(any("after" in p and "before" in p for p in r.problems), r.problems)

    def test_controlled_failure_shape_holds_end_to_end(self):
        """Same as above through the loop: without the coverage check the policy checker would PASS this claim."""
        d = "You can claim the bereavement fare after your trip."
        c = claim("bereavement fare", "before", 0, "days", "travel", "You can claim the bereavement fare after your trip")
        store = Store(make_root())
        r = loop.process(store, {"ticket_id": "T1", "draft": d}, FakeExtract({d: [as_text([c])]}), NOW)
        self.assertEqual(r["verdict"], "HOLD")

    def test_number_mismatch(self):
        """D8.5 step 3: 'A number in the quote must equal the number in the field.'"""
        d = "You can request a refund within 30 days of buying your ticket."
        r = coverage.check(d, [refund("You can request a refund within 30 days of buying your ticket", amount=90)])
        self.assertTrue(any("30" in p and "90" in p for p in r.problems), r.problems)

    def test_claim_number_absent_from_quote(self):
        d = "You can request a refund soon after buying your ticket."
        r = coverage.check(d, [refund("You can request a refund soon after buying your ticket", relation="after", amount=90)])
        self.assertTrue(r.problems)

    def test_written_numbers_match(self):
        """D8.5: 'written numbers ("seven", "a full day")'."""
        d = "Cancellation is free within a full day of booking."
        c = claim("free cancellation", "within", 24, "hours", "booking", "Cancellation is free within a full day of booking")
        self.assertEqual(coverage.check(d, [c]).problems, [])
        d2 = "Refunds are open for seven days after purchase."
        c2 = claim("refund request", "after", 7, "days", "purchase", "Refunds are open for seven days after purchase")
        self.assertEqual(coverage.check(d2, [c2]).problems, [])

    def test_negation_must_be_marked(self):
        """D8.5 step 3: 'Negation in the quote means the claim must be marked negated.'
        Changed for D14 #2: the quote now names its anchor ('of purchase'); without one, the anchor compare (correctly)
        reports a second problem and the clean control below could no longer be clean."""
        d = "Refunds are not available after 90 days of purchase."
        q = "Refunds are not available after 90 days of purchase"
        r = coverage.check(d, [claim("refund request", "after", 90, "days", "purchase", q, negated=False)])
        self.assertTrue(any("negat" in p for p in r.problems), r.problems)
        r = coverage.check(d, [claim("refund request", "after", 90, "days", "purchase", q, negated=True)])
        self.assertEqual(r.problems, [])

    def test_EXTENSION_negated_claim_holds_in_checker(self):
        """EXTENSION by Claude Code, asked of Mayank 2026-12-20: policy records carry no negation, so a negated
        claim can't be checked against them -> HOLD (his 'can't be checked is a HOLD' rule)."""
        d = "Refunds are not available after 90 days."
        c = claim("refund request", "after", 90, "days", "purchase", "Refunds are not available after 90 days", True)
        store = Store(make_root())
        r = loop.process(store, {"ticket_id": "T1", "draft": d}, FakeExtract({d: [as_text([c])]}), NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertIn("negated", " ".join(r["reasons"]))

    def test_contract_needs_negated_boolean(self):
        """The extraction contract gains 'negated' (true/false), so D8.5 step 3 has a field to compare."""
        c = dict(RIGHT_CLAIMS[0]); c.pop("negated")
        self.assertIsNone(loop.parse_extraction(as_text([c]))[0])
        c["negated"] = "no"
        self.assertIsNone(loop.parse_extraction(as_text([c]))[0])


if __name__ == "__main__":
    unittest.main()
