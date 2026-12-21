"""scripts/scoring_progress.py had no tests, and that is how it missed four.

C-026.  The script's one job is to say what a person still has to score.  On
2026-12-19 it reported the held-out passes complete while four baseline
diagnoses in ``results/held-out-B-corrected.json`` sat at
``outcome: unscored``.  Ashwin found them by reading the report.  The script
did not find them because of two independent holes:

1. ``collect()`` walked ``eval/labels/*.json`` and nothing else.  A run with
   no label file was not reported as outstanding -- it was not reported at
   all.  ``eval/RUN-MANIFEST.json`` declared all 83 runs the whole time; the
   script never asked it.

2. ``abstained()`` looked for a baseline run record in ``results/baseline``
   and ``results/baseline-B``, which are the *development* baselines.  The
   held-out ones are in ``results/heldout-2`` and ``results/heldout-2-B``, so
   it returned None for every held-out baseline and fell through to False.

Both are fixed.  These tests exist because an uncovered reporting script is
indistinguishable from a correct one right up until someone reads the data
behind it by hand.
"""

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import scoring_progress  # noqa: E402


def _write(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle)


class _Fixture(unittest.TestCase):
    """A tiny project tree, so these tests do not move when the real one does."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="scoring-progress-")
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)

        self.saved = (
            scoring_progress.PROJECT_ROOT,
            scoring_progress.LABELS,
            scoring_progress.MANIFEST,
            scoring_progress.CATALOGUE,
        )
        scoring_progress.PROJECT_ROOT = self.tmp
        scoring_progress.LABELS = os.path.join(self.tmp, "eval", "labels")
        scoring_progress.MANIFEST = os.path.join(self.tmp, "eval", "RUN-MANIFEST.json")
        scoring_progress.CATALOGUE = os.path.join(self.tmp, "faults", "catalogue.json")
        os.makedirs(scoring_progress.LABELS)

        def restore():
            (
                scoring_progress.PROJECT_ROOT,
                scoring_progress.LABELS,
                scoring_progress.MANIFEST,
                scoring_progress.CATALOGUE,
            ) = self.saved

        self.addCleanup(restore)

    def declare(self, entries):
        _write(scoring_progress.MANIFEST, {"entries": entries})

    def catalogue(self, scenarios):
        _write(scoring_progress.CATALOGUE, scenarios)


class AMissingLabelFileIsOutstandingWork(_Fixture):
    """The hole that hid four baseline diagnoses for a day."""

    def setUp(self):
        super().setUp()
        self.declare([
            {"run_id": "answerable-baseline-b", "scenario_id": "s-answerable",
             "experiment": "B", "arm": "baseline"},
            {"run_id": "unanswerable-baseline-b", "scenario_id": "s-unanswerable",
             "experiment": "B", "arm": "baseline"},
        ])
        self.catalogue([
            {"scenario_id": "s-answerable", "answerable": True},
            {"scenario_id": "s-unanswerable", "answerable": False},
        ])

    def test_a_declared_run_with_no_label_file_is_reported_at_all(self):
        rows = {r["run_id"]: r for r in scoring_progress.collect()}
        self.assertIn(
            "answerable-baseline-b",
            rows,
            "A run the manifest declares vanished from the report because no "
            "label file existed for it. This is C-026 reopening.",
        )
        self.assertTrue(rows["answerable-baseline-b"]["missing_label"])

    def test_it_counts_as_needing_a_verdict(self):
        rows = {r["run_id"]: r for r in scoring_progress.collect()}
        self.assertTrue(
            scoring_progress.needs_a_verdict(rows["answerable-baseline-b"]),
            "'We have not looked at it' must never report the same as "
            "'there is nothing to do'.",
        )

    def test_an_unanswerable_scenario_is_still_not_outstanding(self):
        # Decided in code by rubric D4 whether or not a label file exists, so
        # the fix must not invent work for a person.
        rows = {r["run_id"]: r for r in scoring_progress.collect()}
        self.assertFalse(
            scoring_progress.needs_a_verdict(rows["unanswerable-baseline-b"]),
        )

    def test_a_label_file_that_appears_replaces_the_missing_row(self):
        _write(
            os.path.join(scoring_progress.LABELS, "answerable-baseline-b.json"),
            {"claims": [], "diagnosis_text": "something", "diagnosis_verdict": None},
        )
        rows = {r["run_id"]: r for r in scoring_progress.collect()}
        self.assertNotIn("missing_label", rows["answerable-baseline-b"])
        self.assertEqual(
            1,
            [r["run_id"] for r in scoring_progress.collect()].count(
                "answerable-baseline-b"
            ),
            "A run must appear once, not once from the manifest and once from "
            "the labels directory.",
        )


class ABaselineRecordIsFoundWhereverItWasWritten(_Fixture):
    """The second hole: only two of the four results folders were searched."""

    def setUp(self):
        super().setUp()
        self.declare([])
        self.catalogue([])

    def test_a_held_out_baseline_record_is_found(self):
        _write(
            os.path.join(self.tmp, "results", "heldout-2-B", "qb-02-baseline-b.json"),
            {"abstained": True},
        )
        self.assertTrue(
            scoring_progress.abstained("qb-02-baseline-b", "baseline"),
            "results/heldout-2-B was invisible to abstained() until C-026. A "
            "held-out baseline that abstained was reported as outstanding "
            "work that nobody could complete.",
        )

    def test_a_development_baseline_record_still_works(self):
        _write(
            os.path.join(self.tmp, "results", "baseline", "sc-01-baseline.json"),
            {"abstained": False},
        )
        self.assertFalse(scoring_progress.abstained("sc-01-baseline", "baseline"))

    def test_a_record_in_a_folder_invented_tomorrow_is_found_too(self):
        # The point of walking results/ rather than naming folders: the bug
        # was a hard-coded list going stale, so the fix must not be a longer
        # hard-coded list.
        _write(
            os.path.join(self.tmp, "results", "heldout-3-C", "new-baseline.json"),
            {"abstained": True},
        )
        self.assertTrue(scoring_progress.abstained("new-baseline", "baseline"))

    def test_an_absent_record_is_not_an_abstention(self):
        self.assertFalse(scoring_progress.abstained("nothing-here", "baseline"))


class TheRealRepositoryHasALabelFileForEveryDeclaredRun(unittest.TestCase):
    """The tripwire, against the real tree rather than a fixture.

    If a future run is declared in the manifest and never gets a label file,
    this fails here rather than being discovered by someone reading a report.
    """

    def test_every_manifest_entry_has_a_label_file(self):
        with open(os.path.join(ROOT, "eval", "RUN-MANIFEST.json")) as handle:
            entries = json.load(handle)["entries"]
        labels = {
            name[:-5]
            for name in os.listdir(os.path.join(ROOT, "eval", "labels"))
            if name.endswith(".json")
        }
        missing = sorted(e["run_id"] for e in entries if e["run_id"] not in labels)
        self.assertEqual(
            [],
            missing,
            "Declared in eval/RUN-MANIFEST.json with no file in eval/labels/: "
            "%s. Emit them with "
            "'python3 eval/harness.py --runs evidence/runs --baseline "
            "<the right results dir> --emit-labels eval/labels'. Note that "
            "--baseline defaults to results/baseline, the development one; "
            "passing no --baseline is how the held-out baselines were missed."
            % missing,
        )


if __name__ == "__main__":
    unittest.main()
