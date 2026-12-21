"""C-023: the two reporting defects Ashwin found on 2026-12-19.

Both live in `eval/harness.py`, which is inside freeze-1-2026-12-18. They are
therefore NOT fixed in place -- `eval/report_correction.py` writes corrected
companions and the originals stay as emitted.

These tests do two jobs that must not be confused:

  * CHARACTERISATION -- they pin the frozen harness's wrong behaviour, so that
    when the freeze is lifted and the fix lands, these tests fail and force the
    correction module to be retired rather than left running over code that no
    longer needs it.
  * REGRESSION -- they pin the correction itself, so it cannot drift or start
    firing on runs that did produce an answer.
"""

from __future__ import annotations

import json
from pathlib import Path
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from eval import harness  # noqa: E402
from eval import report_correction  # noqa: E402


class TheFrozenHarnessMisappliesD4(unittest.TestCase):
    """Characterisation. These assert the DEFECT, on purpose.

    eval/RUBRIC.md D4: "a CONFIDENT ANSWER on an answerable: false scenario is
    incorrect". A run that produced no diagnosis is not a confident answer.
    """

    def _scenario(self, answerable):
        return {"scenario_id": "s", "answerable": answerable, "true_cause": "c"}

    def test_a_run_with_no_diagnosis_on_an_unanswerable_scenario_is_called_incorrect(self):
        result = harness.score_diagnosis(
            self._scenario(False),
            {"diagnosis": None, "stop_reason": "tool_error"},
            None,
        )
        self.assertEqual(result["outcome"], "incorrect")
        self.assertIn("rubric D4", result["decided_by"])
        self.assertIsNone(result["diagnosis"],
                          "the harness itself records that there was no diagnosis, "
                          "while calling it a confident answer")

    def test_the_same_run_on_an_ANSWERABLE_scenario_is_correctly_no_answer(self):
        """Why development never saw this: the order only matters when answerable is false."""
        result = harness.score_diagnosis(
            self._scenario(True),
            {"diagnosis": None, "stop_reason": "tool_error"},
            None,
        )
        self.assertEqual(result["outcome"], "no_answer")

    def test_d4_is_right_when_there_really_is_an_answer(self):
        """The rule itself is sound; only its position in the chain is wrong."""
        result = harness.score_diagnosis(
            self._scenario(False),
            {"diagnosis": "the cache TTL change", "stop_reason": "supported"},
            None,
        )
        self.assertEqual(result["outcome"], "incorrect")
        self.assertIn("rubric D4", result["decided_by"])


class TheFrozenHarnessCountsCallsAcrossEverySplit(unittest.TestCase):
    """Characterisation of defect 2, from the reports actually on disk."""

    def _report(self, name):
        path = os.path.join(PROJECT_ROOT, "results", name)
        if not os.path.isfile(path):
            self.skipTest("%s has not been generated" % name)
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def test_the_two_splits_report_the_same_total(self):
        dev = self._report("dev-A.json")["arms"]["agent"]["model"]["live_model_calls"]
        held = self._report("held-out-A.json")["arms"]["agent"]["model"]["live_model_calls"]
        self.assertEqual(
            dev, held,
            "if these ever differ the frozen harness has been fixed, and "
            "eval/report_correction.py plus this test should be retired")

    def test_every_other_field_in_the_arm_is_split_correct(self):
        """The leak is confined to the model block. Worth pinning."""
        held = self._report("held-out-A.json")["arms"]["agent"]
        self.assertEqual(held["scenarios_in_set"], 7)
        self.assertEqual(held["runs_found"], 7)
        self.assertEqual(len(held["per_scenario"]), 7)


class TheCorrectionFiresOnlyWhenItShould(unittest.TestCase):
    def _entry(self, outcome, decided_by, run_id, stop_reason="tool_error"):
        return {
            "scenario_id": "s", "run_id": run_id, "stop_reason": stop_reason,
            "diagnosis": {"outcome": outcome, "decided_by": decided_by,
                          "true_cause": "c"},
        }

    def test_it_leaves_an_ordinary_incorrect_alone(self):
        entry = self._entry("incorrect", "Ashwin, rubric D2", "whatever")
        _fixed, changed = report_correction.correct_diagnosis(entry)
        self.assertFalse(changed)

    def test_it_leaves_a_d4_verdict_alone_when_the_run_did_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_id = "r-answered"
            folder = os.path.join(tmp, "evidence", "runs", run_id)
            os.makedirs(folder)
            Path(folder, "draft.json").write_text(json.dumps({"diagnosis": "a real cause"}), encoding="utf-8")
            original_root = report_correction.ROOT
            report_correction.ROOT = tmp
            try:
                entry = self._entry("incorrect", "code (rubric D4: ...)", run_id)
                _fixed, changed = report_correction.correct_diagnosis(entry)
            finally:
                report_correction.ROOT = original_root
            self.assertFalse(changed, "a run that answered must keep its D4 verdict")

    def test_it_does_not_fire_when_it_cannot_tell(self):
        """No run folder on disk means unknown, and unknown is not a correction."""
        with tempfile.TemporaryDirectory() as tmp:
            original_root = report_correction.ROOT
            report_correction.ROOT = tmp
            try:
                entry = self._entry("incorrect", "code (rubric D4: ...)", "r-missing")
                _fixed, changed = report_correction.correct_diagnosis(entry)
            finally:
                report_correction.ROOT = original_root
            self.assertFalse(changed)

    def test_it_fires_when_the_run_produced_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_id = "r-silent"
            folder = os.path.join(tmp, "evidence", "runs", run_id)
            os.makedirs(folder)
            Path(folder, "manifest.json").write_text(json.dumps({"run_id": run_id, "proposal_id": None, "stop_reason": "tool_error"}), encoding="utf-8")
            original_root = report_correction.ROOT
            report_correction.ROOT = tmp
            try:
                entry = self._entry("incorrect", "code (rubric D4: ...)", run_id)
                fixed, changed = report_correction.correct_diagnosis(entry)
            finally:
                report_correction.ROOT = original_root
            self.assertTrue(changed)
            self.assertEqual(fixed["diagnosis"]["outcome"], "no_answer")
            self.assertEqual(fixed["diagnosis"]["corrected_from"]["outcome"], "incorrect")

    def test_a_correction_never_touches_a_human_label(self):
        """The correction may only move code-decided outcomes."""
        source = Path(PROJECT_ROOT, "eval", "report_correction.py").read_text(encoding="utf-8")
        for forbidden in ("support_label", "diagnosis_verdict", "eval/labels"):
            self.assertNotIn(
                forbidden, source,
                "the correction module must never read or write %s" % forbidden)


class TheCorrectedCompaniesAreFreshAndSeparate(unittest.TestCase):
    def test_the_originals_are_never_overwritten(self):
        source = Path(PROJECT_ROOT, "eval", "report_correction.py").read_text(encoding="utf-8")
        self.assertIn("-corrected", source)
        self.assertIn("corrected_path", source)

    def test_the_corrected_buckets_still_sum_to_the_scenario_count(self):
        path = os.path.join(PROJECT_ROOT, "results", "held-out-A-corrected.json")
        if not os.path.isfile(path):
            self.skipTest("corrected report not generated")
        arm = json.loads(Path(path).read_text(encoding="utf-8"))["arms"]["agent"]
        buckets = {k: v for k, v in arm["diagnosis"].items() if isinstance(v, int)}
        self.assertEqual(sum(buckets.values()), arm["scenarios_in_set"])

    def test_no_answer_is_reported_where_the_run_produced_nothing(self):
        path = os.path.join(PROJECT_ROOT, "results", "held-out-A-corrected.json")
        if not os.path.isfile(path):
            self.skipTest("corrected report not generated")
        arm = json.loads(Path(path).read_text(encoding="utf-8"))["arms"]["agent"]
        self.assertEqual(arm["diagnosis"]["no_answer"], 1)
        self.assertEqual(arm["diagnosis"]["incorrect"], 1)


if __name__ == "__main__":
    unittest.main()


class SubgroupTotalsMustReconcile(unittest.TestCase):
    """Ashwin, 2026-12-19:

        "The corrected held-out B report still contains inconsistent subgroup
         totals. Its overall agent diagnosis reports 1 incorrect and 1
         no_answer, while the two subgroup summaries collectively report 2
         incorrect and 0 no_answer."

    The first version of this module corrected `report["arms"]` and nothing
    else, so `report["groups"][*]["arms"]` kept the uncorrected buckets. A
    correction that reaches one copy of a number and not the other is worse
    than no correction: the report now disagrees with itself and a reader
    cannot tell which half was fixed.
    """

    def _corrected(self, name):
        path = os.path.join(PROJECT_ROOT, "results", name)
        if not os.path.isfile(path):
            self.skipTest("%s has not been generated" % name)
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def _check(self, report, where):
        groups = report.get("groups") or {}
        if not groups:
            return
        members = []
        for group in groups.values():
            members.extend(group.get("scenarios") or [])
        if len(set(members)) != len(members):
            self.skipTest("%s: groups overlap, so they are not a partition" % where)
        for arm_name, arm in report["arms"].items():
            if arm.get("scenarios_in_set") != len(members):
                continue
            overall = {k: v for k, v in (arm.get("diagnosis") or {}).items()
                       if isinstance(v, int)}
            summed = {key: 0 for key in overall}
            for group in groups.values():
                counts = ((group.get("arms") or {}).get(arm_name) or {}).get("diagnosis") or {}
                for key, value in counts.items():
                    if isinstance(value, int) and key in summed:
                        summed[key] += value
            self.assertEqual(
                overall, summed,
                "%s/%s: the groups partition the set, so their diagnosis buckets "
                "must add up to the overall ones" % (where, arm_name))

    def test_held_out_b_reconciles(self):
        self._check(self._corrected("held-out-B-corrected.json"), "held-out-B-corrected")

    def test_dev_b_reconciles(self):
        self._check(self._corrected("dev-B-corrected.json"), "dev-B-corrected")

    def test_the_module_says_whether_it_reconciled(self):
        report = self._corrected("held-out-B-corrected.json")
        self.assertTrue(report["correction"]["subgroup_totals_reconcile"])
        self.assertEqual(report["correction"]["subgroup_discrepancies"], [])

    def test_the_reconciliation_check_can_fail(self):
        """A check that cannot fail is not a check (see F3)."""
        broken = {
            "arms": {"agent": {"scenarios_in_set": 2,
                               "diagnosis": {"incorrect": 1, "no_answer": 1}}},
            "groups": {
                "g1": {"scenarios": ["a"],
                       "arms": {"agent": {"diagnosis": {"incorrect": 1, "no_answer": 0}}}},
                "g2": {"scenarios": ["b"],
                       "arms": {"agent": {"diagnosis": {"incorrect": 1, "no_answer": 0}}}},
            },
        }
        problems = report_correction.partition_problems(broken)
        self.assertTrue(problems)
        self.assertTrue(any("incorrect" in p for p in problems))

    def test_overlapping_groups_are_not_summed(self):
        """Adding buckets across overlapping groups would be meaningless."""
        overlapping = {
            "arms": {"agent": {"scenarios_in_set": 2,
                               "diagnosis": {"incorrect": 1}}},
            "groups": {
                "g1": {"scenarios": ["a", "b"],
                       "arms": {"agent": {"diagnosis": {"incorrect": 1}}}},
                "g2": {"scenarios": ["b"],
                       "arms": {"agent": {"diagnosis": {"incorrect": 1}}}},
            },
        }
        self.assertEqual(report_correction.partition_problems(overlapping), [])


class TheCorrectionReachesEveryGroup(unittest.TestCase):
    def test_group_level_live_model_calls_are_scoped_to_the_group(self):
        path = os.path.join(PROJECT_ROOT, "results", "held-out-B-corrected.json")
        if not os.path.isfile(path):
            self.skipTest("corrected report not generated")
        report = json.loads(Path(path).read_text(encoding="utf-8"))
        overall = report["arms"]["agent"]["model"]["live_model_calls"]
        total = 0
        for group in report["groups"].values():
            total += group["arms"]["agent"]["model"]["live_model_calls"]
        self.assertEqual(
            total, overall,
            "the frozen harness gave every group the all-splits total, so a "
            "two-scenario group claimed 102 live model calls")

    def test_arm_containers_finds_the_groups(self):
        report = {"arms": {"agent": {}},
                  "groups": {"g": {"arms": {"agent": {}, "baseline": {}}}}}
        labels = [label for label, _arms in report_correction.arm_containers(report)]
        self.assertEqual(labels, ["", "g"])
