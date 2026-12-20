"""Regression tests for audit round 2 (review/round2/findings.md), written before the fixes.
One test (or more) per finding; the finding number is in each test's name.
"""

import copy
import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from sf import evaluate as EV
from sf import explain as XP
from sf import faults as F
from sf import spec as SP
from sf.db import Sandbox
from sf.policy import Policy

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT / "out" / "run-20261214-heuristic-v2"
GOOD = {"id": "fare_not_null", "type": "not_null", "column": "fare_amount", "error_if": 0, "rationale": ""}


def dev_cols():
    return Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, Policy(ROOT, "evaluate")).columns("dev")


def temp_root_without_reserve() -> Path:
    """A project copy with dev and held-out data only: the reserve slice is never copied (or read)."""
    tmp = Path(tempfile.mkdtemp(prefix="sf-r2-"))
    (tmp / "data").mkdir()
    for f in ("dev_clean.parquet", "heldout_clean.parquet"):
        shutil.copy(ROOT / "data" / f, tmp / "data" / f)
    shutil.copytree(ROOT / "faults", tmp / "faults")
    for f in ("budget.json", "owners.json"):
        shutil.copy(ROOT / f, tmp / f)
    (tmp / "out" / "run").mkdir(parents=True)
    shutil.copy(V2 / "proposal.json", tmp / "out" / "run" / "proposal.json")
    (tmp / "suites").mkdir()
    return tmp


class Finding1InvalidBaselineBeforeLedger(unittest.TestCase):
    def _run(self, baseline):
        tmp = temp_root_without_reserve()
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "suites" / "b.json").write_text(json.dumps(baseline))
        old = os.getcwd()
        os.chdir(tmp)
        try:
            with self.assertRaises(SystemExit):
                EV.main(["out/run", "--reserve", "--baseline", "suites/b.json"])
        finally:
            os.chdir(old)
        self.assertFalse((tmp / EV.LEDGER).exists(), "the reserve ledger was written for a run that could not finish")

    def test_1_unknown_column_refused_before_ledger(self):
        self._run([{**GOOD, "column": "nope"}])

    def test_1_duplicate_ids_refused_before_ledger(self):
        self._run([GOOD, {**GOOD, "type": "range", "column": "trip_distance", "max": 1000}])

    def test_1_empty_baseline_refused_before_ledger(self):
        self._run([])


class Finding2And3BaselineChecks(unittest.TestCase):
    def test_2_duplicate_ids_refused(self):
        with self.assertRaises(EV.BaselineError):
            EV.check_baseline([GOOD, {**GOOD, "type": "range", "column": "trip_distance", "max": 1000}], dev_cols())

    def test_2_evaluate_refuses_duplicate_ids_too(self):
        with self.assertRaises(EV.BaselineError):
            EV.evaluate(ROOT, [GOOD], baseline=[GOOD, GOOD])

    def test_3_empty_baseline_refused(self):
        with self.assertRaises(EV.BaselineError):
            EV.check_baseline([], dev_cols())

    def test_3_generated_suite_under_out_refused_as_baseline(self):
        with self.assertRaises(EV.BaselineError):
            EV.load_baseline(Policy(ROOT, "evaluate"), "out/run-20261214-heuristic-v2/proposal.json", dev_cols())

    def test_missing_baseline_file_is_a_clean_refusal(self):
        with self.assertRaises(EV.BaselineError):
            EV.load_baseline(Policy(ROOT, "evaluate"), "suites/does_not_exist.json", dev_cols())

    def test_3_baseline_file_hash_recorded(self):
        tmp = temp_root_without_reserve()
        self.addCleanup(shutil.rmtree, tmp, True)
        p = tmp / "suites" / "b.json"
        p.write_text(json.dumps([GOOD]))
        specs, sha = EV.load_baseline(Policy(tmp, "evaluate"), p, dev_cols())
        self.assertEqual(sha, hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual([s["id"] for s in specs], ["fare_not_null"])


class ReportFindings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = json.loads((V2 / "proposal.json").read_text())["suite"]
        cls.res = EV.evaluate(ROOT, cls.suite, "heldout", seeds=2, baseline=[GOOD])

    def test_4_report_warns_false_alarm_rate_falls_when_tests_are_added(self):
        md = EV.report(self.res, "t", "UNAPPROVED")
        self.assertIn("adding tests that never fail lowers it", md)

    def test_5_false_alarm_shown_to_one_decimal_and_judged_exactly(self):
        res = copy.deepcopy(self.res)
        b = res["heldout_faults_on_other"]
        res["suite_size"] = 19
        b["noisy"] = b["noisy"][:1]
        b["false_alarm_rate"] = 1 / 19
        md = EV.report(res, "t", "UNAPPROVED")
        self.assertIn("5.3% (1/19 tests), NOT met", md)
        self.assertIn("12.5%", md)          # 1/8 held-out faults, not "12%"

    def test_6_catch_target_states_what_it_means_on_this_many_faults(self):
        md = EV.report(self.res, "t", "UNAPPROVED")
        self.assertIn("at least 7/8 here", md)

    def test_7_per_fault_seed_counts_labelled_by_cell(self):
        pf = self.res["per_fault_catch_count"]
        self.assertEqual(set(pf), {"dev_faults_on_dev", "heldout_faults_on_other"})
        self.assertIn("D01", pf["dev_faults_on_dev"])
        self.assertIn("H01", pf["heldout_faults_on_other"])
        md = EV.report(self.res, "t", "UNAPPROVED")
        self.assertIn("dev faults on dev (not evidence):", md)
        self.assertIn("held-out faults on heldout:", md)

    def test_8_detectability_reported_for_every_seed(self):
        d = self.res["not_detectable_on_some_seed"]
        self.assertEqual(d, {"dev_faults_on_dev": [], "heldout_faults_on_other": [], "dev_faults_on_other": []})
        self.assertIn("Detectable on every seed", EV.report(self.res, "t", "UNAPPROVED"))

    def test_11_report_with_baseline_has_its_column_and_verdict(self):
        md = EV.report(self.res, "t", "UNAPPROVED")
        self.assertIn("baseline caught", md)
        self.assertRegex(md, r"No worse than the person-written baseline: .*\*\*(met|NOT met)\*\*")

    def test_11_report_without_baseline_says_not_measured(self):
        res = copy.deepcopy(self.res)
        del res["baseline"]
        md = EV.report(res, "t", "UNAPPROVED")
        self.assertNotIn("baseline caught", md)
        self.assertIn("**not measured**", md)


class Finding10EmptySuite(unittest.TestCase):
    def test_10_report_on_empty_suite_does_not_crash(self):
        res = EV.evaluate(ROOT, [], "heldout")
        md = EV.report(res, "t", "UNAPPROVED")
        self.assertIn("no tests", md)


class Finding9ExplainRow(unittest.TestCase):
    def test_9_example_row_is_one_the_oracle_flags_on_every_seed(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet",
                      "heldout": ROOT / "data" / "heldout_clean.parquet"}, pol)
        d08 = {f["id"]: f for f in F.catalogue(pol)}["D08"]
        orc = F.oracles(pol)["D08"]
        for clean in ("dev", "heldout"):
            for k in range(10):
                ex = XP.explain_fault(sb, clean, F.reseeded(d08, k), orc, [])
                self.assertTrue(ex["row_flagged_by_oracle"], (clean, k, ex.get("before"), ex.get("after")))

    def test_9_fault_that_changes_nothing_is_reported_not_crashed(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, pol)
        d08 = {f["id"]: f for f in F.catalogue(pol)}["D08"]
        noop = {**d08, "params": {"factor": 1}}
        ex = XP.explain_fault(sb, "dev", noop, F.oracles(pol)["D08"], [])
        self.assertEqual(ex["change"], "none")
        self.assertIn("No row changed", XP.render([ex], "t"))


class Finding11StrongerTests(unittest.TestCase):
    def test_11_reseeding_changes_the_faulted_rows(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, pol)
        for f in F.catalogue(pol):
            if f["split"] != "dev" or f["kind"] == "drop_rows":
                continue
            F.apply(sb, "dev", "s0", F.reseeded(f, 0))
            F.apply(sb, "dev", "s1", F.reseeded(f, 1))
            self.assertNotEqual(sb.table_digest("s0"), sb.table_digest("s1"), f["id"])

    def test_11_every_fault_is_detectable_on_heldout(self):
        pol = Policy(ROOT, "evaluate")
        sb = Sandbox({"heldout": ROOT / "data" / "heldout_clean.parquet"}, pol)
        orc = F.oracles(pol)
        for f in F.catalogue(pol):
            self.assertTrue(EV.detectable(sb, "heldout", f, orc[f["id"]], "x"), f["id"])


if __name__ == "__main__":
    unittest.main()
