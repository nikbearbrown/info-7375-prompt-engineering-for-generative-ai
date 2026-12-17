# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 7.5-7.8 and 9.1,
# packet/ACTION-SURFACE.md sections 1, 2 and 4, packet/GATES.md sections 5 and 8.5 and PREDICTIONS.md P1-P3,
# before evaluation/score.py exists.
"""Separate scorer: scores sealed pre-gate classifications against labels and writes only its results folder.

Interface these tests expect from evaluation/score.py:

    score.ScoreRefused       raised when scoring is refused; nothing is written
    score.load_labels(path, sha256) -> {(company, title): "match" | "no match" | "ambiguous"}
        CSV columns company, title, label; label compared case-insensitively; ScoreRefused on a hash mismatch or
        an unknown label value
    score.score_run(run_dir, labels_path, labels_sha256, results_root) -> result, also written (exclusive create)
        to results_root/<run_id>/score.json. Refused (ScoreRefused) when the run is not sealed: the run state is
        not "stopped", logs/stop.json is missing, a processed input has no evidence file, or a review proposal's
        evidence_sha256 differs from its evidence file. Also refused when a processed input has no label, or
        when results_root/<run_id>/score.json already exists (completed results are never modified).
    result = {"run_id", "inputs_scored", "p1_correct", "p2_incorrect_matches", "p3_model_ambiguous",
              "referrals": {"model_ambiguous", "check_failed", "invalid_model_response"},
              "not_processed": [...], "per_input": [{"input_id", "pre_gate_classification",
              "model_classification", "label", "correct"}], ...}
        P1: pre-gate classification equal to the label. P2: pre-gate "match" where the label is not "match".
        P3: the model's original "ambiguous" answers only (PLAN.md 9.1); referrals caused by failed checks and by
        invalid responses are counted separately. Scores use pre-gate classifications; gate receipts are never
        read (PLAN.md 7.7, GATES section 5).

Labels are SEEDED (evaluation/fixtures/synthetic_labels.csv), not reference labels. evaluation/score.py does not
import the matcher (agent.retrieve, agent.model, agent.loop). Standard library only; no network.
"""

import hashlib
import importlib
import json
import pathlib
import tempfile
import unittest

from _runs import as_test_receipt, copy_run, paused_run, sealed_run, tree_hashes
from _support import PROJECT_ROOT, imported_modules, load, no_network_or_subprocess

try:
    score, IMPORT_ERROR = importlib.import_module("evaluation.score"), None
except ImportError as error:
    score, IMPORT_ERROR = None, error
gate, _ = load("gate")

LABELS = PROJECT_ROOT / "evaluation" / "fixtures" / "synthetic_labels.csv"
LABELS_SHA256 = "f61d31f58a593731f430357a10b2bc34cf481df49e8b4c79dfff423df452d77e"
EXTRA_LABEL_COMPANY = "Seeded Extra Employer Not In Run"


class ScoreCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(cls._tmp.name)
        cls.sealed = cls.paused = None
        if score is not None:
            cls.sealed = sealed_run(root / "runs")
            cls.paused = paused_run(root / "runs", root)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        if score is None:
            self.fail(f"evaluation.score is not importable: {IMPORT_ERROR}")
        self._case_tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._case_tmp.name)
        self.results = self.root / "evaluation-results"

    def tearDown(self):
        self._case_tmp.cleanup()

    def score(self, run_dir, results=None, labels=LABELS, labels_sha256=LABELS_SHA256):
        with no_network_or_subprocess():
            return score.score_run(run_dir, labels, labels_sha256, results or self.results)


class ScoreTests(ScoreCase):
    def test_known_p1_p2_p3_on_seeded_run(self):
        """PREDICTIONS P1-P3 counted on the SEEDED run; P3 = the model's own ambiguous answers (PLAN.md 9.1)."""
        result = self.score(self.sealed)
        self.assertEqual((result["run_id"], result["inputs_scored"]), ("SEEDED-RUN-1", 12))
        self.assertEqual((result["p1_correct"], result["p2_incorrect_matches"], result["p3_model_ambiguous"]),
                         (4, 1, 1))
        correct = sorted(r["input_id"] for r in result["per_input"] if r["correct"])
        self.assertEqual(correct, ["001", "008", "009", "010"])
        self.assertEqual(result["not_processed"], [])

    def test_check_failure_referrals_reported_separately(self):
        """PLAN.md 9.1: referrals caused by failed checks are reported separately from P3."""
        result = self.score(self.sealed)
        self.assertEqual(result["referrals"], {"model_ambiguous": 1, "check_failed": 6, "invalid_model_response": 1})

    def test_result_written_only_to_results_run_folder(self):
        """ACTION-SURFACE section 2: evaluation results go to evaluation-results/<run_id>/ only."""
        run_before, labels_before = tree_hashes(self.sealed), LABELS.read_bytes()
        result = self.score(self.sealed)
        written = json.loads((self.results / "SEEDED-RUN-1" / "score.json").read_text(encoding="utf-8"))
        self.assertEqual(written, result)
        self.assertEqual([p.relative_to(self.results).as_posix() for p in sorted(self.results.rglob("*"))],
                         ["SEEDED-RUN-1", "SEEDED-RUN-1/score.json"])
        self.assertEqual(tree_hashes(self.sealed), run_before)
        self.assertEqual(LABELS.read_bytes(), labels_before)

    def test_labels_for_other_inputs_are_not_copied(self):
        """Only labels of this run's inputs appear in its results."""
        self.score(self.sealed)
        self.assertNotIn(EXTRA_LABEL_COMPANY, (self.results / "SEEDED-RUN-1" / "score.json").read_text(encoding="utf-8"))

    def test_completed_results_are_never_overwritten(self):
        self.score(self.sealed)
        path = self.results / "SEEDED-RUN-1" / "score.json"
        before = path.read_bytes()
        with self.assertRaises(score.ScoreRefused):
            self.score(self.sealed)
        self.assertEqual(path.read_bytes(), before)

    def test_gate_decisions_do_not_change_the_score(self):
        """GATES 8.5 and PLAN.md 7.7: human decisions must not change the scored predictions (test receipts)."""
        first = self.score(self.sealed, results=self.root / "results-before")
        run_dir = copy_run(self.sealed, self.root / "copy")
        store = gate.ReceiptStore(run_dir)
        record = as_test_receipt([])
        for input_id, decision in (("009", gate.APPROVE), ("002", gate.REFUSE), ("012", gate.DEFER)):
            proposal = json.loads((run_dir / "review" / f"{input_id}.json").read_text(encoding="utf-8"))
            record(store, proposal, decision, gate.OWNER_ROLE, gate.fingerprint(proposal), "SEEDED reason", "test")
        self.assertEqual(len(list((run_dir / "receipts").glob("*.json"))), 3)
        evidence_before = tree_hashes(run_dir / "evidence")
        second = self.score(run_dir, results=self.root / "results-after")
        drop = ("scored_at",)
        self.assertEqual({k: v for k, v in second.items() if k not in drop},
                         {k: v for k, v in first.items() if k not in drop})
        self.assertEqual(tree_hashes(run_dir / "evidence"), evidence_before)


class RefusalTests(ScoreCase):
    def assertRefused(self, run_dir, **kwargs):
        with self.assertRaises(score.ScoreRefused):
            self.score(run_dir, **kwargs)
        self.assertFalse((self.results / pathlib.Path(run_dir).name).exists())

    def test_paused_run_refused(self):
        """ACTION-SURFACE section 1: labels are read only after the pre-gate results are saved and sealed."""
        self.assertRefused(self.paused)

    def test_missing_stop_record_refused(self):
        run_dir = copy_run(self.sealed, self.root / "copy")
        (run_dir / "logs" / "stop.json").unlink()
        self.assertRefused(run_dir)

    def test_changed_evidence_refused(self):
        run_dir = copy_run(self.sealed, self.root / "copy")
        path = run_dir / "evidence" / "009.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"ambiguous"', '"match"'), encoding="utf-8")
        self.assertRefused(run_dir)

    def test_missing_evidence_refused(self):
        run_dir = copy_run(self.sealed, self.root / "copy")
        (run_dir / "evidence" / "001.json").unlink()
        self.assertRefused(run_dir)

    def test_label_hash_mismatch_refused(self):
        self.assertRefused(self.sealed, labels_sha256="0" * 64)

    def test_missing_label_refused(self):
        partial = self.root / "labels-partial.csv"
        partial.write_text("".join(LABELS.read_text(encoding="utf-8").splitlines(keepends=True)[:-2]),
                           encoding="utf-8")
        self.assertRefused(self.sealed, labels=partial,
                           labels_sha256=hashlib.sha256(partial.read_bytes()).hexdigest())

    def test_unknown_label_value_refused(self):
        bad = self.root / "labels-bad.csv"
        bad.write_text(LABELS.read_text(encoding="utf-8").replace("Ambiguous", "Probably"), encoding="utf-8")
        with self.assertRaises(score.ScoreRefused):
            score.load_labels(bad, hashlib.sha256(bad.read_bytes()).hexdigest())


class BoundaryTests(unittest.TestCase):
    def test_scorer_does_not_import_matcher_code(self):
        """ACTION-SURFACE section 6: the evaluator and the model launcher have separate access boundaries."""
        path = PROJECT_ROOT / "evaluation" / "score.py"
        self.assertTrue(path.exists(), "evaluation/score.py does not exist yet")
        for module, _ in imported_modules(path):
            parts = set(module.split("."))
            self.assertFalse(parts & {"retrieve", "model", "loop", "review_cli"}, module)
