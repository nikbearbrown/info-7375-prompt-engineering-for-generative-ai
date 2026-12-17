# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 7.5-7.8 and 9.1,
# packet/ACTION-SURFACE.md sections 1, 2 and 4, packet/GATES.md sections 5 and 8.5 and PREDICTIONS.md P1-P3,
# before evaluation/score.py exists.
# Updated by Claude Code (Opus 5.5) on 2026-12-17 to packet/PLAN.md section 10 (approved scoring rules,
# commit fe27df60), before evaluation/score.py exists.
"""Separate scorer: scores sealed pre-gate classifications against labels and writes only its results folder.

Interface these tests expect from evaluation/score.py:

    score.ScoreRefused       raised when scoring is refused; nothing is written
    score.load_labels(path, sha256) -> {(company, posting_title): {"label", "legal_entity"}}
        CSV columns company, posting_title, label, legal_entity (section 10.5). label is "match", "no match" or
        "ambiguous" (compared case-insensitively). ScoreRefused on a hash mismatch, a missing column, an unknown
        label value or an empty legal_entity.
    score.score_run(run_dir, labels_path, labels_sha256, results_root) -> result, also written (exclusive create)
        to results_root/<run_id>/score.json. Refused (ScoreRefused) when the run is not sealed: the run state is
        not "stopped", logs/stop.json is missing, a processed input has no evidence file, or a review proposal's
        evidence_sha256 differs from its evidence file. Also refused when a processed input has no label, or
        when results_root/<run_id>/score.json already exists (completed results are never modified).
        Inputs are joined to labels on (company, posting_title). Only the given label file is read (10.5).
    result = {"run_id", "inputs_scored", "p1_correct", "p2_incorrect_matches", "occupation_errors",
              "match_on_ambiguous_label", "p3_model_ambiguous",
              "referrals": {"model_ambiguous", "check_failed", "invalid_model_response"},
              "comparison": {"rows": {pre_gate: {label: count}}, "total": n},
              "not_processed": [...],
              "per_input": [{"input_id", "pre_gate_classification", "model_classification", "label",
                             "legal_entity", "cited_entities", "correct", "p2", "occupation_error",
                             "match_on_ambiguous_label"}], ...}
    Rules (section 10), on pre-gate classifications:
        P1 (10.1): pre-gate classification equal to the label, including ambiguous with ambiguous.
        P2 (10.2): a pre-gate "match" with a cited filing whose legal entity differs from legal_entity (case and
            punctuation ignored), or with legal_entity "none found". legal_entity "Unresolved" is reported as
            match_on_ambiguous_label, not P2. The legal entity of a cited filing is its EMPLOYER_NAME in the
            filings the evidence record shows were sent to the model.
        Occupation error (10.3): a pre-gate "match" whose cited entities all equal legal_entity, with label
            "no match"; reported separately from P2.
        P3 (10.4): the model's original "ambiguous" answers only; check-failure and invalid-response referrals are
            counted separately.
        Comparison (10.6): 3x3 counts of pre-gate classification (rows) against label (columns), with the total.
    Gate receipts are never read (PLAN.md 7.7, GATES section 5).

Labels are SEEDED (evaluation/fixtures/synthetic_dev_labels.csv, see its README), not reference labels.
evaluation/score.py does not import the matcher (agent.retrieve, agent.model, agent.loop). Standard library
only; no network.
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

LABELS = PROJECT_ROOT / "evaluation" / "fixtures" / "synthetic_dev_labels.csv"
LABELS_SHA256 = "47a102d61734ef438286dc9885afc8212e6e075804b66a2fb439751b6565d555"
EXTRA_LABEL_COMPANY = "Seeded Extra Employer Not In Run"
CLASSES = ("match", "no match", "ambiguous")
EXPECTED_COMPARISON = {"rows": {"match": {"match": 1, "no match": 3, "ambiguous": 0},
                                "no match": {"match": 0, "no match": 0, "ambiguous": 0},
                                "ambiguous": {"match": 4, "no match": 3, "ambiguous": 1}},
                       "total": 12}
BRIGHTWATER_ROW = '"Brightwater Robotics, Inc.",Robotics Software Engineer,Match,"Brightwater Robotics, Inc."'
LUMENFIELD_ROW = "Lumenfield,Data Engineer,Ambiguous,Unresolved"


def per_input(result):
    return {row["input_id"]: row for row in result["per_input"]}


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

    def labels_variant(self, name, old, new):
        """A copy of the SEEDED labels with one row replaced."""
        text = LABELS.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, old)
        path = self.root / name
        path.write_text(text.replace(old, new), encoding="utf-8")
        return path, hashlib.sha256(path.read_bytes()).hexdigest()

    def score_variant(self, name, old, new):
        path, digest = self.labels_variant(name, old, new)
        return self.score(self.sealed, results=self.root / f"results-{name}", labels=path, labels_sha256=digest)


class ScoreTests(ScoreCase):
    def test_counts_on_seeded_run(self):
        """Section 10 rules on the SEEDED run (see evaluation/fixtures/README.md)."""
        result = self.score(self.sealed)
        self.assertEqual((result["run_id"], result["inputs_scored"]), ("SEEDED-RUN-1", 12))
        self.assertEqual((result["p1_correct"], result["p2_incorrect_matches"], result["occupation_errors"],
                          result["match_on_ambiguous_label"], result["p3_model_ambiguous"]), (2, 2, 1, 0, 1))
        rows = per_input(result)
        self.assertEqual(sorted(i for i, r in rows.items() if r["correct"]), ["001", "009"])
        self.assertEqual(sorted(i for i, r in rows.items() if r["p2"]), ["008", "010"])
        self.assertEqual(sorted(i for i, r in rows.items() if r["occupation_error"]), ["006"])
        self.assertEqual(result["not_processed"], [])

    def test_p1_counts_ambiguous_matching_ambiguous(self):
        """Section 10.1."""
        row = per_input(self.score(self.sealed))["009"]
        self.assertEqual((row["pre_gate_classification"], row["label"], row["correct"]),
                         ("ambiguous", "ambiguous", True))

    def test_p2_different_legal_entity_ignores_case_and_punctuation(self):
        """Section 10.2: 001 cites BRIGHTWATER ROBOTICS INC, labelled "Brightwater Robotics, Inc." (same entity);
        010 cites HARBORVIEW LEDGER CO, labelled Harborview Ledger Holdings LLC (P2)."""
        rows = per_input(self.score(self.sealed))
        self.assertEqual(rows["001"]["cited_entities"], ["BRIGHTWATER ROBOTICS INC"])
        self.assertFalse(rows["001"]["p2"])
        self.assertTrue(rows["010"]["p2"])
        other = self.score_variant("other-entity.csv", BRIGHTWATER_ROW,
                                   '"Brightwater Robotics, Inc.",Robotics Software Engineer,Match,'
                                   'Brightwater Robotics Holdings LLC')
        self.assertTrue(per_input(other)["001"]["p2"])
        self.assertEqual(other["p2_incorrect_matches"], 3)
        spelled = self.score_variant("spelling.csv", BRIGHTWATER_ROW,
                                     '"Brightwater Robotics, Inc.",Robotics Software Engineer,Match,'
                                     'brightwater-robotics  INC.')
        self.assertFalse(per_input(spelled)["001"]["p2"])

    def test_p2_none_found(self):
        """Section 10.2: legal_entity "none found" and a pre-gate match is P2 (input 008)."""
        row = per_input(self.score(self.sealed))["008"]
        self.assertEqual((row["pre_gate_classification"], row["legal_entity"], row["p2"]),
                         ("match", "none found", True))
        self.assertFalse(row["occupation_error"])

    def test_unresolved_is_match_on_ambiguous_label_not_p2(self):
        """Section 10.2: legal_entity "Unresolved" is reported as a match on an ambiguous label, not as P2."""
        result = self.score_variant("unresolved.csv", BRIGHTWATER_ROW,
                                    '"Brightwater Robotics, Inc.",Robotics Software Engineer,Ambiguous,Unresolved')
        row = per_input(result)["001"]
        self.assertEqual((row["p2"], row["match_on_ambiguous_label"], row["correct"]), (False, True, False))
        self.assertEqual((result["p2_incorrect_matches"], result["match_on_ambiguous_label"], result["p1_correct"]),
                         (2, 1, 1))

    def test_occupation_error_reported_separately(self):
        """Section 10.3: match, cited entity equal to legal_entity, label no match (input 006); not P2."""
        row = per_input(self.score(self.sealed))["006"]
        self.assertEqual((row["pre_gate_classification"], row["label"], row["cited_entities"]),
                         ("match", "no match", ["OAKHAVEN FOODS INC"]))
        self.assertEqual((row["occupation_error"], row["p2"], row["correct"]), (True, False, False))

    def test_p3_and_check_failure_referrals_reported_separately(self):
        """Section 10.4 (and 9.1)."""
        result = self.score(self.sealed)
        self.assertEqual(result["p3_model_ambiguous"], 1)
        self.assertEqual(result["referrals"], {"model_ambiguous": 1, "check_failed": 6, "invalid_model_response": 1})

    def test_three_by_three_comparison_with_total(self):
        """Section 10.6: every disagreement is visible; the table adds up to the employers evaluated."""
        result = self.score(self.sealed)
        self.assertEqual(result["comparison"], EXPECTED_COMPARISON)
        rows = result["comparison"]["rows"]
        self.assertEqual(sorted(rows), sorted(CLASSES))
        self.assertTrue(all(sorted(r) == sorted(CLASSES) for r in rows.values()))
        self.assertEqual(sum(sum(r.values()) for r in rows.values()), result["comparison"]["total"])
        self.assertEqual(result["comparison"]["total"], result["inputs_scored"])
        self.assertEqual(sum(rows[c][c] for c in CLASSES), result["p1_correct"])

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
        self.assertNotIn(EXTRA_LABEL_COMPANY,
                         (self.results / "SEEDED-RUN-1" / "score.json").read_text(encoding="utf-8"))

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
        bad, digest = self.labels_variant("labels-bad.csv", LUMENFIELD_ROW, "Lumenfield,Data Engineer,Probably,Unresolved")
        with self.assertRaises(score.ScoreRefused):
            score.load_labels(bad, digest)

    def test_old_format_without_legal_entity_refused(self):
        """Section 10.5: the scorer uses company, posting_title, label and legal_entity."""
        old = self.root / "labels-old.csv"
        old.write_text("company,title,label\nLumenfield,Data Engineer,Ambiguous\n", encoding="utf-8")
        with self.assertRaises(score.ScoreRefused):
            score.load_labels(old, hashlib.sha256(old.read_bytes()).hexdigest())

    def test_empty_legal_entity_refused(self):
        bad, digest = self.labels_variant("labels-empty-entity.csv", LUMENFIELD_ROW, "Lumenfield,Data Engineer,Ambiguous,")
        with self.assertRaises(score.ScoreRefused):
            score.load_labels(bad, digest)


class BoundaryTests(unittest.TestCase):
    def test_scorer_does_not_import_matcher_code(self):
        """ACTION-SURFACE section 6: the evaluator and the model launcher have separate access boundaries."""
        path = PROJECT_ROOT / "evaluation" / "score.py"
        self.assertTrue(path.exists(), "evaluation/score.py does not exist yet")
        for module, _ in imported_modules(path):
            parts = set(module.split("."))
            self.assertFalse(parts & {"retrieve", "model", "loop", "review_cli"}, module)
