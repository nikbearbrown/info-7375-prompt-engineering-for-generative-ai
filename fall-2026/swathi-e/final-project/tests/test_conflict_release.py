# Written by Claude Code (Opus 5.5) on 2026-12-18 from packet/PLAN.md section 8.7, the independent audit
# (finding 2) and the owner's decisions of 2026-12-18 (1-5), before the fix. Existing tests are unchanged.
"""PLAN.md 8.7: inputs in an end-of-run duplicate conflict are blocked from release.

Owner decisions (2026-12-18):
    2. A standalone ReceiptStore (no managed run state) keeps its behaviour; a managed run's proposal cannot be
       authorized before the run has stopped and written its end-of-run conflict check.
    3. At the end of the run, every blocked input without a review proposal receives one with referral reason
       "end_of_run_conflict".
    4. A blocked input is never authorized for use, even with an APPROVE receipt.
    5. Sealed evidence, pre-gate classifications and scorer results stay unchanged.

Expected reason texts in authorized_for_use(...)["reasons"] (substrings):
    "duplicate_conflict"       the proposal's input is listed in logs/conflicts.json
    "conflict_check_pending"   managed run without a completed end-of-run conflict check (paused, unfinished)
    "conflict_log_unreadable"  logs/conflicts.json exists but cannot be read

SEEDED run with hand-written answers (FIXTURE, not Claude output), no seeded expectations, inputs 001-005:
    001 match,     cites SYN-BWR-0035   first citer: check passed, not referred, in a conflict
    002 ambiguous, cites SYN-NSG-0001   check passed, referred, in a conflict
    003 match,     cites SYN-NSG-0001   DUPLICATE_ATTRIBUTION, referred, in a conflict
    004 match,     cites SYN-BWR-0035   NOT_RETRIEVED and DUPLICATE_ATTRIBUTION, referred, in a conflict
    005 ambiguous, cites SYN-QSM-0001   check passed, referred, not in a conflict
Approvals use decision_source "test" only (GATES.md 8.6). SEEDED data only; no network or subprocess.
"""

import hashlib
import importlib
import json
import pathlib
import shutil
import tempfile
import unittest
from unittest import mock

from _support import (FIXTURE_PROVENANCE, INPUTS, PROJECT_ROOT, load, loop_config, no_network_or_subprocess,
                      write_inputs_prefix)

loop, IMPORT_ERROR = load("loop")
model, _ = load("model")
gate, _ = load("gate")
review_cli, _ = load("review_cli")
try:
    score = importlib.import_module("evaluation.score")
except ImportError:
    score = None

ANSWERS = {"001": ("match", ["SYN-BWR-0035"]),
           "002": ("ambiguous", ["SYN-NSG-0001"]),
           "003": ("match", ["SYN-NSG-0001"]),
           "004": ("match", ["SYN-BWR-0035"]),
           "005": ("ambiguous", ["SYN-QSM-0001"])}
CONFLICTS = [{"case_number": "SYN-BWR-0035", "input_ids": ["001", "004"]},
             {"case_number": "SYN-NSG-0001", "input_ids": ["002", "003"]}]
BLOCKED = ["001", "002", "003", "004"]
LABELS = PROJECT_ROOT / "evaluation" / "fixtures" / "synthetic_dev_labels.csv"
LABELS_SHA256 = "cda84f067fa31b2ecf251c59ec61854f568d72b669d2754df08e2754b863f7a7"


def fixture_decide(source, input_id, employer, posting_title, retrieval, authorize_model_call):
    authorize_model_call()
    classification, cases = ANSWERS[input_id]
    return {"execution_mode": "replay", "provenance": FIXTURE_PROVENANCE, "prompt_sha256": "0" * 64,
            "attempts": 1, "retry_count": 0, "valid": True, "classification": classification,
            "reasoning": "SEEDED conflict case", "case_numbers": cases, "errors": []}


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


class ConflictCase(unittest.TestCase):
    def setUp(self):
        if loop is None:
            self.fail(f"agent.loop is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._tmp.name)
        self.config = loop_config(self.tmp / "runs", run_id="SEEDED-CONFLICT",
                                  inputs=write_inputs_prefix(self.tmp / "inputs-5.csv", 5))
        del self.config["seeded_expectations_path"], self.config["seeded_expectations_sha256"]
        self.run_dir = self.tmp / "runs" / "SEEDED-CONFLICT"

    def tearDown(self):
        self._tmp.cleanup()

    def run_loop(self, config=None, decide=fixture_decide):
        with no_network_or_subprocess(), mock.patch.object(model, "decide", decide):
            return loop.run(config or self.config)

    def proposal(self, input_id):
        return read_json(self.run_dir / "review" / f"{input_id}.json")

    def try_approve(self, proposal, store=None):
        """Record a "test" APPROVE; the gate may also refuse it outright (that is not authorization either)."""
        try:
            gate.record_decision(store or gate.ReceiptStore(self.run_dir), proposal, gate.APPROVE,
                                 gate.OWNER_ROLE, gate.fingerprint(proposal), "SEEDED test approval", "test")
        except gate.GateRejected:
            pass
        return proposal

    def authorization(self, proposal, store=None, real_run=False):
        return gate.authorized_for_use(store or gate.ReceiptStore(self.run_dir), proposal, real_run=real_run)

    def assertReason(self, result, text):
        self.assertFalse(result["authorized"], result)
        self.assertTrue(any(text in r for r in result["reasons"]), result["reasons"])


class CompletedRunTests(ConflictCase):
    def setUp(self):
        super().setUp()
        self.summary = self.run_loop()

    def test_setup_conflicts_blocked_and_first_citer_passed_without_referral(self):
        self.assertEqual(self.summary["stop_reason"], "all_processed")
        self.assertEqual(self.summary["conflicts"], CONFLICTS)
        self.assertEqual(self.summary["blocked"], BLOCKED)
        first = read_json(self.run_dir / "evidence" / "001.json")
        self.assertTrue(first["check"]["passed"])
        self.assertEqual((first["pre_gate_classification"], first["referred"]), ("match", False))

    def test_blocked_first_citer_gets_an_end_of_run_conflict_proposal(self):
        """Decision 3: 001 passed as a match and was not referred, but is blocked by the conflict."""
        path = self.run_dir / "review" / "001.json"
        self.assertTrue(path.exists(), "no review proposal for the blocked first citer 001")
        proposal = read_json(path)
        self.assertEqual(proposal["referral_reasons"], ["end_of_run_conflict"])
        self.assertEqual((proposal["run_id"], proposal["proposal_id"], proposal["input_id"]),
                         ("SEEDED-CONFLICT", "SEEDED-CONFLICT-001", "001"))
        self.assertIn("SYN-BWR-0035", proposal["case_numbers"])

    def test_every_blocked_input_has_a_review_proposal(self):
        missing = [i for i in BLOCKED if not (self.run_dir / "review" / f"{i}.json").exists()]
        self.assertEqual(missing, [])

    def test_end_of_run_proposal_keeps_sealed_evidence_and_pre_gate_classification(self):
        """Decision 5: the proposal points at the unchanged sealed evidence; the pre-gate result stays a match."""
        evidence = self.run_dir / "evidence" / "001.json"
        self.assertTrue((self.run_dir / "review" / "001.json").exists(), "no proposal for 001")
        proposal = self.proposal("001")
        self.assertEqual(proposal["evidence_sha256"], sha(evidence))
        self.assertEqual(proposal["classification"], "match")
        record = read_json(evidence)
        self.assertEqual((record["pre_gate_classification"], record["referred"], record["pre_gate_reason"]),
                         ("match", False, None))
        for path in sorted((self.run_dir / "review").glob("*.json")):  # every proposal matches its evidence
            with self.subTest(proposal=path.name):
                self.assertEqual(read_json(path)["evidence_sha256"], sha(self.run_dir / "evidence" / path.name))

    def test_end_of_run_proposal_is_pending_in_the_review_queue(self):
        pending = [p["input_id"] for p in review_cli.pending(self.run_dir)]
        self.assertIn("001", pending)

    def test_blocked_input_with_passed_check_not_authorized_after_approve(self):
        """Decision 4 (the audit finding): 002 passed its check and was approved, but is blocked."""
        self.assertIs(self.proposal("002")["validation"]["passed"], True)
        self.assertReason(self.authorization(self.try_approve(self.proposal("002"))), "duplicate_conflict")

    def test_blocked_first_citer_not_authorized_after_approve(self):
        self.assertTrue((self.run_dir / "review" / "001.json").exists(), "no proposal for 001")
        self.assertReason(self.authorization(self.try_approve(self.proposal("001"))), "duplicate_conflict")

    def test_blocked_also_in_a_real_run_check(self):
        result = self.authorization(self.try_approve(self.proposal("002")), real_run=True)
        self.assertReason(result, "duplicate_conflict")

    def test_input_outside_the_conflicts_is_still_authorized(self):
        """The block is per input, not for the whole run."""
        self.assertTrue(self.authorization(self.try_approve(self.proposal("005")))["authorized"])

    def test_unreadable_conflict_log_blocks_release(self):
        proposal = self.try_approve(self.proposal("005"))
        (self.run_dir / "logs" / "conflicts.json").write_text("not json", encoding="utf-8")
        self.assertReason(self.authorization(proposal), "conflict_log_unreadable")

    def test_standalone_store_without_run_state_keeps_its_behaviour(self):
        """Decision 2: a ReceiptStore outside a managed run (no state/run-state.json) is unchanged."""
        standalone = self.tmp / "standalone" / "SEEDED-CONFLICT"
        standalone.mkdir(parents=True)
        store = gate.ReceiptStore(standalone)
        proposal = self.try_approve(self.proposal("005"), store)
        self.assertTrue(self.authorization(proposal, store)["authorized"])


class PausedRunTests(ConflictCase):
    """Decision 2: no authorization in a managed run before its end-of-run conflict check."""

    def setUp(self):
        super().setUp()
        pause = self.run_dir / "PAUSE"

        def decide_then_pause_after_002(*args, **kwargs):
            result = fixture_decide(*args, **kwargs)
            if args[1] == "002":
                pause.write_text("", encoding="utf-8")
            return result

        self.summary = self.run_loop(decide=decide_then_pause_after_002)
        self.pause = pause

    def test_setup_paused_after_002_without_conflict_log(self):
        self.assertEqual((self.summary["stop_reason"], self.summary["processed"]), ("paused", ["001", "002"]))
        self.assertFalse((self.run_dir / "logs" / "conflicts.json").exists())

    def test_not_authorized_while_the_run_is_paused(self):
        self.assertIs(self.proposal("002")["validation"]["passed"], True)
        self.assertReason(self.authorization(self.try_approve(self.proposal("002"))), "conflict_check_pending")

    def test_approval_made_while_paused_stays_blocked_after_the_conflict_appears(self):
        proposal = self.try_approve(self.proposal("002"))
        self.pause.unlink()
        resumed = self.run_loop(dict(self.config, resume=True))
        self.assertEqual(resumed["stop_reason"], "all_processed")
        self.assertIn("002", resumed["blocked"])
        self.assertReason(self.authorization(proposal), "duplicate_conflict")


class ScorerUnchangedTests(unittest.TestCase):
    """Decision 5: an end-of-run conflict proposal does not change the score (all 12 SEEDED inputs)."""

    def setUp(self):
        if loop is None or score is None:
            self.fail(f"agent.loop or evaluation.score is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._tmp.name)
        real_decide = model.decide

        def decide_008_cites_001s_case(*args, **kwargs):  # 001 stays a passed match and becomes blocked
            result = real_decide(*args, **kwargs)
            if args[1] == "008":
                result.update(classification="match", case_numbers=["SYN-BWR-0035"])
            return result

        with no_network_or_subprocess(), mock.patch.object(model, "decide", decide_008_cites_001s_case):
            self.summary = loop.run(loop_config(self.tmp / "runs", run_id="SEEDED-CONFLICT-12"))
        self.run_dir = self.tmp / "runs" / "SEEDED-CONFLICT-12"

    def tearDown(self):
        self._tmp.cleanup()

    def scored(self, run_dir, results):
        result = score.score_run(run_dir, INPUTS, LABELS, LABELS_SHA256, results)
        result.pop("scored_at")
        return result

    def test_score_is_the_same_with_and_without_end_of_run_proposals(self):
        self.assertIn("001", self.summary["blocked"])
        with_proposals = self.scored(self.run_dir, self.tmp / "results-a")
        bare = self.tmp / "copy" / self.run_dir.name
        shutil.copytree(self.run_dir, bare)
        for input_id in self.summary["blocked"]:  # drop proposals that exist only because of the conflict
            if not read_json(bare / "evidence" / f"{input_id}.json")["referred"]:
                (bare / "review" / f"{input_id}.json").unlink(missing_ok=True)
        self.assertEqual(with_proposals, self.scored(bare, self.tmp / "results-b"))
        first = [row for row in with_proposals["per_input"] if row["input_id"] == "001"][0]
        self.assertEqual(first["pre_gate_classification"], "match")


if __name__ == "__main__":
    unittest.main()
