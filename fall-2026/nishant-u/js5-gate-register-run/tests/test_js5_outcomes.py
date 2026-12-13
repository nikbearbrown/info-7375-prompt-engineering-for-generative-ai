"""APPROVAL.md "Outcomes": refuse, defer and escalate are recorded outcomes with time and fingerprint,
not errors. CONSTRUCTED proposals; the details are fixture text, not anyone's real decision.
Since 2026-12-12 (Nishant U) every outcome also records who decided, as decided_by."""
import unittest

from tests.js5_helpers import CREATED, gate, proposal, read_lines, tmp

REFUSE = {"decided_by": "Nishant U", "reason": "E7 is a known false accept", "entries": ["greenhouse:faire:9000000101"]}
DEFER = {"decided_by": "Nishant U", "condition": "per-job liveness checks pending for these postings", "checker": "Nishant U",
         "by": "2099-01-02"}
ESCALATE = {"decided_by": "Nishant U", "to": "school international-student adviser (DSO)",
            "question": "does this work-authorization wording rule out a student on F-1 OPT?"}


class RecordedOutcomes(unittest.TestCase):
    def setUp(self):
        self.root, self.p = tmp(self), proposal()
        self.fp = gate().fingerprint(self.p)

    def test_each_outcome_is_returned_not_raised(self):
        for outcome, details in (("refuse", REFUSE), ("defer", DEFER), ("escalate", ESCALATE)):
            with self.subTest(outcome=outcome):
                r = gate().record(self.root, outcome, self.p, CREATED, **details)
                self.assertEqual(r["outcome"], outcome)
                self.assertEqual(r["fingerprint"], self.fp)
                self.assertEqual(r["at"], CREATED.isoformat())
                for k, v in details.items():
                    self.assertEqual(r[k], v)

    def test_each_outcome_is_appended_to_the_log(self):
        gate().record(self.root, "refuse", self.p, CREATED, **REFUSE)
        gate().record(self.root, "defer", self.p, CREATED, **DEFER)
        gate().record(self.root, "escalate", self.p, CREATED, **ESCALATE)
        lines = read_lines(self.root / "approved" / "outcomes.jsonl")
        self.assertEqual([x["outcome"] for x in lines], ["refuse", "defer", "escalate"])
        self.assertTrue(all(x["fingerprint"] == self.fp and x["at"] for x in lines))

    def test_defer_needs_condition_checker_and_date(self):
        for missing in DEFER:
            with self.subTest(missing=missing):
                details = {k: v for k, v in DEFER.items() if k != missing}
                with self.assertRaises(ValueError):
                    gate().record(self.root, "defer", self.p, CREATED, **details)

    def test_escalate_needs_whom_and_the_question(self):
        for missing in ESCALATE:
            with self.subTest(missing=missing):
                details = {k: v for k, v in ESCALATE.items() if k != missing}
                with self.assertRaises(ValueError):
                    gate().record(self.root, "escalate", self.p, CREATED, **details)

    def test_refuse_needs_a_reason(self):
        with self.assertRaises(ValueError):
            gate().record(self.root, "refuse", self.p, CREATED, entries=["x"])

    def test_no_outcome_writes_an_approved_shortlist(self):
        gate().record(self.root, "refuse", self.p, CREATED, **REFUSE)
        gate().record(self.root, "defer", self.p, CREATED, **DEFER)
        gate().record(self.root, "escalate", self.p, CREATED, **ESCALATE)
        approved = [x.name for x in (self.root / "approved").iterdir()]
        self.assertEqual(approved, ["outcomes.jsonl"])

    def test_an_unknown_outcome_is_not_recorded(self):
        for bad in ("approve", "maybe", ""):
            with self.subTest(outcome=bad):
                with self.assertRaises(ValueError):
                    gate().record(self.root, bad, self.p, CREATED, reason="x")


if __name__ == "__main__":
    unittest.main()
