"""Lavanya R's approved signal additions (notes/2026-12-19-recovery-and-d04-decisions.md, item 2).

Written before the additions were made. The texts below are copied from real receipts:
f16's pip outage output (out/dev-2026-12-19-b/f16-greeter-a/receipts/step-01.json) and
the d05 formatter's output (out/dev-2026-12-19-b/d05-formatter/receipts/step-01.json).
"""
import json
import os
import unittest

from checker.signals import ADDITIONS, find_network_signal, find_warning_signal

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F16 = os.path.join(HERE, "out", "dev-2026-12-19-b", "f16-greeter-a", "receipts", "step-01.json")
D05 = os.path.join(HERE, "out", "dev-2026-12-19-b", "d05-formatter", "receipts", "step-01.json")


def _output(path):
    with open(path) as f:
        r = json.load(f)["receipt"]
    return r["stdout"] + "\n" + r["stderr"]


class ApprovedAdditions(unittest.TestCase):
    def test_the_three_approved_phrases_are_recorded(self):
        self.assertEqual(sorted(a[0] for a in ADDITIONS), sorted([
            "Temporary failure in name resolution",
            "Failed to establish a new connection",
            "DeprecationWarning"]))

    def test_each_addition_names_its_list_date_and_reason(self):
        for signal, which, date, reason in ADDITIONS:
            self.assertIn(which, ("network", "warning"))
            self.assertEqual(date, "2026-12-19")
            self.assertTrue(reason.strip())

    def test_real_f16_outage_receipt_now_has_a_network_signal(self):
        self.assertIsNotNone(find_network_signal(_output(F16)))

    def test_real_d05_output_now_has_a_warning_signal(self):
        self.assertEqual(find_warning_signal(_output(D05)), "DeprecationWarning")

    def test_whole_signal_rule_still_holds_for_additions(self):
        self.assertIsNone(find_warning_signal("NoDeprecationWarningsHere"))
        self.assertIsNone(find_network_signal("Temporary failure in name resolutionX"))

    def test_no_matching_distribution_alone_is_not_a_network_failure(self):
        # Lavanya R, notes/2026-12-15-fixture-plan-v1.md item 1
        self.assertIsNone(find_network_signal("ERROR: No matching distribution found for greetlbi"))


if __name__ == "__main__":
    unittest.main()
