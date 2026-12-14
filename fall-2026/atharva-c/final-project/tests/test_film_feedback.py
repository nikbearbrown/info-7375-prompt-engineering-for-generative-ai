"""Film-feedback additions (2026-12-14), committed before the code:
detectability oracles, false-alarm rate and pitch targets, multi-seed spread, baseline comparison,
and clean-row / faulted-row examples (sf.explain).
"""

import json
import unittest
from pathlib import Path

from sf import evaluate as EV
from sf import explain as XP
from sf import faults as F
from sf import spec as SP
from sf.db import Sandbox
from sf.policy import Policy, PolicyViolation

ROOT = Path(__file__).resolve().parent.parent
SUITE = [{"id": "fare_not_null", "type": "not_null", "column": "fare_amount", "error_if": 0, "rationale": ""},
         {"id": "pt_codes", "type": "accepted_values", "column": "payment_type", "values": [0, 1, 2, 3, 4, 5, 6],
          "error_if": 0, "rationale": ""}]


class Oracles(unittest.TestCase):
    def test_one_valid_oracle_per_fault(self):
        cat = F.catalogue(Policy(ROOT, "evaluate"))
        orc = F.oracles(Policy(ROOT, "evaluate"))
        self.assertEqual(set(orc), {f["id"] for f in cat})
        cols = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, Policy(ROOT, "evaluate")).columns("dev")
        for fid, o in orc.items():
            SP.validate(o, cols)

    def test_loop_cannot_read_oracles(self):
        with self.assertRaises(PolicyViolation):
            F.oracles(Policy(ROOT, "loop"))

    def test_every_fault_is_detectable_on_dev(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, pol)
        orc = F.oracles(pol)
        for f in F.catalogue(pol):
            self.assertTrue(EV.detectable(sb, "dev", f, orc[f["id"]], "x"), f["id"])


class Seeds(unittest.TestCase):
    def test_seed_zero_is_the_catalogue_and_others_differ(self):
        f = F.catalogue(Policy(ROOT, "evaluate"))[0]
        self.assertEqual(F.reseeded(f, 0), f)
        self.assertNotEqual(F.reseeded(f, 1)["seed"], f["seed"])
        self.assertNotEqual(F.reseeded(f, 1)["seed"], F.reseeded(f, 2)["seed"])   # round 2, finding 11: was a tautology


class Evaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = EV.evaluate(ROOT, SUITE, "heldout", seeds=3, baseline=SUITE[:1])

    def test_cells_report_detectability_and_false_alarm_rate(self):
        c = self.res["dev_faults_on_dev"]
        self.assertEqual(c["detectable"], 8)
        self.assertIn("false_alarm_rate", c)
        self.assertEqual(c["false_alarm_rate"], 0.0)

    def test_seed_spread_has_one_entry_per_seed_and_seed0_matches(self):
        sp = self.res["seed_spread"]
        self.assertEqual(len(sp["heldout_faults_on_other"]), 3)
        self.assertEqual(sp["heldout_faults_on_other"][0], self.res["heldout_faults_on_other"]["caught"])

    def test_baseline_compared_fault_by_fault(self):
        b = self.res["baseline"]
        self.assertIn("dev_faults_on_dev", b)
        self.assertIn("D01", b["dev_faults_on_dev"]["faults"])

    def test_report_states_pitch_targets(self):
        md = EV.report(self.res, "t", "UNAPPROVED")
        self.assertIn("Pitch targets", md)
        self.assertIn("Seed spread", md)
        self.assertIn("fault by fault", md)
        self.assertRegex(md, r"Catch at least .*: \*\*.*(met|NOT met)\*\*\.")      # round 2, finding 11
        self.assertRegex(md, r"At most 5% clean false alarms: \*\*.*(met|NOT met)\*\*\.")
        self.assertIn("baseline caught", md)


class Explain(unittest.TestCase):
    def test_changed_value_shown_with_the_check_that_fails(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, pol)
        f = {x["id"]: x for x in F.catalogue(pol)}["D04"]
        ex = XP.explain_fault(sb, "dev", f, F.oracles(pol)["D04"], SUITE)
        self.assertEqual(ex["change"], "value")
        self.assertEqual(ex["column"], "payment_type")
        self.assertEqual(ex["after"]["payment_type"], 9)
        self.assertIn(ex["before"]["payment_type"], [0, 1, 2, 3, 4, 5, 6])
        self.assertTrue(ex["oracle"]["passes_clean"] and ex["oracle"]["fails_faulted"])
        self.assertEqual(ex["suite_catches"], ["pt_codes"])

    def test_row_level_faults_are_described(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, pol)
        cat = {x["id"]: x for x in F.catalogue(pol)}
        self.assertEqual(XP.explain_fault(sb, "dev", cat["D02"], F.oracles(pol)["D02"], SUITE)["change"], "added rows")
        self.assertEqual(XP.explain_fault(sb, "dev", cat["H07"], F.oracles(pol)["H07"], SUITE)["change"], "removed rows")


if __name__ == "__main__":
    unittest.main()
