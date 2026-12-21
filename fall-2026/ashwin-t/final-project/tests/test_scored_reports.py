"""The scored reports, and the two mistakes that nearly shipped in them.

C-027.  ``scripts/make_scored_reports.py`` regenerates each frozen report from
the preserved run records and the *current* human labels, then applies the
C-023 correction.  No model is called.  Two defects were caught by hand while
building it, and both are pinned here because neither was visible in the
script's own output:

1. ``eval/report_correction.py`` does not correct in place.  ``corrected_path``
   appends ``-corrected`` to the name it is given and writes a sibling.  The
   first build read back the path it had passed in -- the *uncorrected*
   harness output -- so the scored reports carried ``live_model_calls`` of 108
   where the corrected companions said 42, and carried no ``correction`` block
   at all.  The script exited 0.

2. The harness echoes its ``--labels`` argument into every per-scenario
   ``decided_by``.  Passing an absolute path put the operator's home directory,
   and their name, into a committed report.  ``scripts/privacy_check.py`` would
   not have caught it: ``results/`` is exempt from the home-path scan under
   C-017.3.

The third group asserts the thing the whole exercise is for: the frozen
originals and their corrected companions are preserved evidence, and this
script writes beside them, never over them.
"""

import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ("dev-A", "dev-B", "held-out-A", "held-out-B")


def _load(name, suffix=""):
    path = os.path.join(ROOT, "results", "%s%s.json" % (name, suffix))
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class EveryScoredReportIsActuallyCorrected(unittest.TestCase):
    """Defect 1: reading back the uncorrected file instead of the sibling."""

    def test_each_one_carries_a_correction_block(self):
        for name in NAMES:
            scored = _load(name, "-scored")
            if scored is None:
                self.skipTest("scored reports not built")
            self.assertIn(
                "correction", scored,
                "%s-scored.json has no correction block, so C-023 was never "
                "applied to it. report_correction.py writes a -corrected "
                "sibling; it does not correct in place." % name,
            )
            self.assertEqual("C-023", scored["correction"]["contract_change"])

    def test_model_calls_match_the_corrected_companion(self):
        # The symptom that exposed defect 1. The frozen harness summed
        # live_model_calls over every run on disk rather than the split, so
        # 108 is the uncorrected number and 42 is the true one for held-out A.
        for name in NAMES:
            scored, corrected = _load(name, "-scored"), _load(name, "-corrected")
            if scored is None or corrected is None:
                self.skipTest("reports not built")
            for arm in ("agent", "baseline"):
                self.assertEqual(
                    (corrected["arms"][arm].get("model") or {}).get("live_model_calls"),
                    (scored["arms"][arm].get("model") or {}).get("live_model_calls"),
                    "%s/%s: the scored report's model-call count does not "
                    "match its corrected companion, so it is uncorrected "
                    "output." % (name, arm),
                )

    def test_each_one_says_how_it_was_made(self):
        for name in NAMES:
            scored = _load(name, "-scored")
            if scored is None:
                self.skipTest("scored reports not built")
            block = scored.get("scoring") or {}
            self.assertEqual("results/%s.json" % name, block.get("corrects"))
            self.assertIn("no model was called", block.get("what_is_new", ""))


class NoScoredReportLeaksAPathFromTheMachineThatBuiltIt(unittest.TestCase):
    """Defect 2, which privacy_check.py is structurally unable to catch."""

    def test_no_absolute_path_appears_anywhere_in_a_scored_report(self):
        for name in NAMES:
            path = os.path.join(ROOT, "results", "%s-scored.json" % name)
            if not os.path.exists(path):
                self.skipTest("scored reports not built")
            with open(path, encoding="utf-8") as handle:
                body = handle.read()
            self.assertNotIn(
                ROOT, body,
                "%s-scored.json embeds the absolute project path. The harness "
                "echoes --labels and --runs into decided_by, so they must be "
                "relative with cwd=ROOT. results/ is exempt from "
                "privacy_check.py's home-path scan (C-017.3), so nothing else "
                "will catch this." % name,
            )
            self.assertNotIn(os.path.expanduser("~"), body)

    def test_decided_by_names_a_repository_relative_label_file(self):
        for name in NAMES:
            scored = _load(name, "-scored")
            if scored is None:
                self.skipTest("scored reports not built")
            for arm in scored["arms"].values():
                for row in arm.get("per_scenario", []):
                    decided = row["diagnosis"].get("decided_by") or ""
                    if "eval/labels" in decided:
                        self.assertIn("in eval/labels/", decided)
                        self.assertNotIn("/Users/", decided)


class TheFrozenReportsAreUntouched(unittest.TestCase):
    """Three versions, never merged, and the oldest two are evidence."""

    def test_a_frozen_report_still_records_what_was_unscored_on_the_day(self):
        # The frozen held-out reports were emitted before any held-out claim
        # had been judged. If they ever show 0 unscored, something has written
        # over a preserved record of what was known on 2026-12-18.
        frozen = _load("held-out-A")
        if frozen is None:
            self.skipTest("no frozen report")
        self.assertGreater(
            frozen["arms"]["agent"]["diagnosis"]["unscored"], 0,
            "results/held-out-A.json is the frozen original and must still "
            "report the verdicts that were outstanding when it was emitted.",
        )

    def test_the_scored_report_resolves_them_and_the_frozen_one_does_not(self):
        frozen, scored = _load("held-out-A"), _load("held-out-A", "-scored")
        if scored is None:
            self.skipTest("scored reports not built")
        self.assertEqual(0, scored["arms"]["agent"]["diagnosis"]["unscored"])
        self.assertGreater(frozen["arms"]["agent"]["diagnosis"]["unscored"], 0)

    def test_all_three_versions_exist_for_every_report(self):
        for name in NAMES:
            if _load(name, "-scored") is None:
                self.skipTest("scored reports not built")
            for suffix in ("", "-corrected", "-scored"):
                self.assertIsNotNone(
                    _load(name, suffix), "results/%s%s.json is missing" % (name, suffix)
                )


class NoHumanJudgementIsOutstandingInAnyScoredReport(unittest.TestCase):
    def test_zero_unscored_across_both_arms_of_every_scored_report(self):
        total = 0
        for name in NAMES:
            scored = _load(name, "-scored")
            if scored is None:
                self.skipTest("scored reports not built")
            for arm_name, arm in scored["arms"].items():
                for field in ("claim_support", "diagnosis"):
                    unscored = (arm.get(field) or {}).get("unscored", 0)
                    self.assertEqual(
                        0, unscored,
                        "%s/%s/%s still has %d unscored; unscored is not a "
                        "pass." % (name, arm_name, field, unscored),
                    )
                    total += unscored
        self.assertEqual(0, total)

    def test_group_totals_reconcile_with_the_split_totals(self):
        for name in NAMES:
            scored = _load(name, "-scored")
            if scored is None:
                self.skipTest("scored reports not built")
            self.assertTrue(
                scored["correction"]["subgroup_totals_reconcile"],
                "%s: %s" % (name, scored["correction"]["subgroup_discrepancies"]),
            )


if __name__ == "__main__":
    unittest.main()
