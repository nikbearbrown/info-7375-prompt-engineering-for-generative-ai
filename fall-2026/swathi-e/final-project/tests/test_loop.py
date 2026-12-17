# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 1, 3, 4, 5 and 8,
# packet/ACTION-SURFACE.md sections 1, 2, 4 and 5 and packet/GATES.md sections 1, 2 and 8.1,
# before agent/loop.py exists. Milestone 1: SEEDED fixtures and offline replay only.
# Updated by Claude Code (Opus 5.5) on 2026-12-17 for PLAN.md sections 9.2 and 9.7, before implementation.
"""The agent loop end to end: Observe, Retrieve, Decide, Check, Record, queue for review, Stop.

Interface these tests expect from agent/loop.py:

    loop.RunRefused     raised for any refusal before a run starts (nothing is processed)
    loop.STOP_REASONS   ("all_processed", "budget_exhausted", "paused", "validation_failure")
    loop.run(config, clock=None) -> summary
        config keys (see tests/_support.loop_config): run_id, runs_root, mode ("replay"; "live" is refused
        unless config["live"] is True, section 8.9), inputs_path, inputs_sha256, slim_path, slim_sha256,
        responses_dir, responses_manifest_sha256, optional seeded_expectations_path and
        seeded_expectations_sha256, optional limits (policy overrides) and resume (bool, default False).
        Any config key containing "label" is refused (ACTION-SURFACE section 1: labels never reach the loop).
        Input IDs are the 1-based row numbers of inputs_path, three digits ("001").
        The run directory is runs_root/run_id. A new run needs a run directory that does not exist; an
        existing one may only be continued with resume=True while its state status is "paused" (section 3).
        A file named PAUSE in the run directory pauses processing between employers (section 8.8).
        clock: monotonic seconds function passed to the policy.
    summary = {"run_id", "stop_reason", "processed", "usage", "referred", "blocked", "conflicts"}
    The loop imports its steps as modules (from agent import checks, model, ...) and calls model.decide and
    checks.check_run through them, so these tests can wrap those two functions.

    Files written (ACTION-SURFACE section 2):
      evidence/<input_id>.json  sealed pre-gate record: "input", "retrieve", "decide", "check",
                                "model_classification", "pre_gate_classification", "pre_gate_reason",
                                "referred". pre_gate_reason is "invalid_model_response" when the response
                                is still invalid after the retry (section 9.2), else None or a check reason.
      review/<input_id>.json    review proposal with the GATES.md section 2 fields (as in tests/test_gates.py),
                                plus "input_id" and "evidence_sha256" (SHA-256 of the sealed evidence file)
      logs/conflicts.json       end-of-run duplicate attributions (section 8.7)
      logs/stop.json            "run_id", "status", "stop_reason", "processed_count", "usage",
                                "outstanding_reviews", "conflicts" (PLAN section 5, Stop)

Section 8.4/8.5: ambiguous classifications and failed checks are referred; a failed check is scored ambiguous
while the original model classification and failure reason are kept. Section 9.2: a response still invalid
after the retry becomes ambiguous with reason invalid_model_response and is referred. Section 9.7: a no-match
on truncated candidate evidence fails the check, becomes ambiguous and is referred. Failure case 4
(occupation mismatch, input 006) has no automated detection rule (sections 9.4 and 9.6):
test_known_limitation_occupation_mismatch_not_detected documents that undetected failure for the Gap Account.

All data is SEEDED; responses are FIXTURE responses, not Claude output. Standard library only; every socket
and subprocess call fails these tests.
"""

import builtins
import json
import pathlib
import tempfile
import unittest
from unittest import mock

from _support import (AGENT_DIR, FIXTURE_PROVENANCE, FIXTURES, INPUT_IDS, INPUTS, RESPONSES, SEEDED_EXPECTATIONS,
                      SLIM, imported_modules, load, loop_config, names_used, no_network_or_subprocess,
                      sha256_file, write_inputs_prefix)

loop, IMPORT_ERROR = load("loop")
gate, _ = load("gate")
model, _ = load("model")
checks, _ = load("checks")

GATE_FIELDS = {"run_id", "proposal_id", "employer", "posting_title", "classification", "explanation",
               "candidate_entities", "filing_counts", "case_numbers", "filings", "validation", "uncertainty",
               "referral_reasons", "dataset_sha256", "intended_action"}
# input_id: (model classification, check error code expected among the errors or None, pre-gate, referred)
EXPECTED = {
    "001": ("match", None, "match", False),
    "002": ("match", "SEEDED_UNEXPECTED_ENTITY", "ambiguous", True),   # failure case 1
    "003": ("match", "DUPLICATE_ATTRIBUTION", "ambiguous", True),      # section 8.7, during processing
    "004": ("match", "NOT_CERTIFIED", "ambiguous", True),              # failure case 2
    "005": ("match", "CASE_NOT_FOUND", "ambiguous", True),             # failure case 3
    "007": ("match", "NOT_RETRIEVED", "ambiguous", True),              # failure case 5
    "008": ("match", None, "match", False),
    "009": ("ambiguous", None, "ambiguous", True),
    "010": ("match", None, "match", False),
    "011": (None, None, "ambiguous", True),                            # section 9.2, invalid after retry
    "012": ("no match", "TRUNCATED_NO_MATCH", "ambiguous", True),      # section 9.7
}


def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def tree_hashes(root, skip=None):
    return {str(p.relative_to(root)): sha256_file(p) for p in sorted(pathlib.Path(root).rglob("*"))
            if p.is_file() and (skip is None or skip not in p.parents)}


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def require_loop(case):
    if loop is None:
        case.fail(f"agent.loop is not importable: {IMPORT_ERROR}")


class FullRunTests(unittest.TestCase):
    """One full replay run over the 12 SEEDED inputs, observed from outside."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = pathlib.Path(cls._tmp.name).resolve()
        cls.runs_root = cls.root / "runs"
        cls.run_dir = cls.runs_root / "SEEDED-RUN-1"
        cls.decoy = cls.root / "notes" / "LABELS.csv"
        cls.decoy.parent.mkdir()
        cls.decoy.write_text("company,label\nSEEDED decoy,match\n", encoding="utf-8")
        cls.summary = cls.error = None
        if loop is None:
            return
        cls.fixtures_before = tree_hashes(FIXTURES)
        cls.outside_before = tree_hashes(cls.root, skip=cls.runs_root)
        cls.opened, cls.evidence_at_end_check = [], None
        real_open, real_check_run = builtins.open, checks.check_run

        def tracking_open(file, mode="r", *args, **kwargs):
            if isinstance(file, (str, bytes, pathlib.PurePath)):
                cls.opened.append((pathlib.Path(file).resolve(), mode))
            return real_open(file, mode, *args, **kwargs)

        def snapshot_check_run(*args, **kwargs):
            cls.evidence_at_end_check = tree_hashes(cls.run_dir / "evidence")
            return real_check_run(*args, **kwargs)

        cls.record_decision = mock.MagicMock(side_effect=AssertionError("the loop called record_decision"))
        try:
            with no_network_or_subprocess(), \
                    mock.patch("builtins.open", tracking_open), mock.patch("io.open", tracking_open), \
                    mock.patch.object(gate, "record_decision", cls.record_decision), \
                    mock.patch.object(checks, "check_run", snapshot_check_run):
                cls.summary = loop.run(loop_config(cls.runs_root))
        except Exception as error:  # reported by every test below
            cls.error = error

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        require_loop(self)
        if self.error is not None:
            self.fail(f"loop.run raised {self.error!r}")

    def evidence(self, input_id):
        return read_json(self.run_dir / "evidence" / f"{input_id}.json")

    def proposals(self):
        return {p["input_id"]: p for p in map(read_json, sorted((self.run_dir / "review").glob("*.json")))}

    def test_all_employers_processed_in_order(self):
        """PLAN section 1 Stop: all employers processed."""
        self.assertEqual(self.summary["stop_reason"], "all_processed")
        self.assertEqual(self.summary["processed"], list(INPUT_IDS))
        self.assertEqual(sorted(p.stem for p in (self.run_dir / "evidence").glob("*.json")), list(INPUT_IDS))

    def test_pre_gate_classifications_and_check_results(self):
        """Sections 8.4 and 8.5, and failure cases 1, 2, 3 and 5 (P4b: the independent check catches them)."""
        for input_id, (model_cls, code, pre_gate, referred) in EXPECTED.items():
            with self.subTest(input_id=input_id):
                ev = self.evidence(input_id)
                codes = [e["code"] for e in ev["check"]["errors"]]
                self.assertEqual(ev["model_classification"], model_cls)
                self.assertEqual(ev["pre_gate_classification"], pre_gate)
                self.assertEqual(ev["referred"], referred)
                if code is None and model_cls is not None:
                    self.assertTrue(ev["check"]["passed"], codes)
                elif code is None:
                    pass  # no valid answer to check (input 011)
                else:
                    self.assertFalse(ev["check"]["passed"])
                    self.assertIn(code, codes)

    def test_failed_check_keeps_original_model_answer(self):
        """Section 8.5: the original model classification and failure reason are preserved."""
        ev = self.evidence("002")
        self.assertEqual(ev["decide"]["classification"], "match")
        self.assertEqual(ev["decide"]["case_numbers"], ["SYN-NSG-0001"])
        self.assertTrue(ev["check"]["errors"][0]["detail"])

    def test_invalid_after_retry_becomes_ambiguous_and_is_referred(self):
        """Section 9.2: still invalid after one retry -> ambiguous, reason invalid_model_response, queued."""
        ev = self.evidence("011")
        self.assertEqual((ev["decide"]["valid"], ev["decide"]["attempts"], ev["decide"]["retry_count"]),
                         (False, 2, 1))
        self.assertEqual((ev["pre_gate_classification"], ev["pre_gate_reason"], ev["referred"]),
                         ("ambiguous", "invalid_model_response", True))
        self.assertIsNone(ev["model_classification"])
        self.assertIn("invalid_model_response", self.proposals()["011"]["referral_reasons"])
        self.assertEqual(self.evidence("010")["decide"]["retry_count"], 1)
        self.assertIsNone(self.evidence("010")["pre_gate_reason"])

    def test_known_limitation_occupation_mismatch_not_detected(self):
        """Documents an UNDETECTED failure, not desired behaviour (PLAN.md sections 9.4 and 9.6; Gap Account).

        Input 006 (failure case 4) is a deliberate wrong "match": Food Scientist filings for a Machine Learning
        Engineer posting. Occupational relevance is assessed by the model (9.4) and the independent checker
        cannot judge it (9.6), so the wrong answer passes the check and stays "match" before the gate.
        """
        ev = self.evidence("006")
        self.assertEqual(ev["model_classification"], "match")
        self.assertEqual(ev["decide"]["classification"], "match")
        self.assertEqual(ev["decide"]["case_numbers"], ["SYN-OHF-0001"])
        self.assertTrue(ev["check"]["passed"], ev["check"]["errors"])
        self.assertEqual(ev["pre_gate_classification"], "match")

    def test_truncated_no_match_becomes_ambiguous_and_is_referred(self):
        """Section 9.7 and PLAN section 2: absence in a truncated sample alone is not a no-match."""
        ev = self.evidence("012")
        self.assertTrue(ev["retrieve"]["candidates"][0]["certified_truncated"])
        self.assertEqual((ev["model_classification"], ev["pre_gate_classification"], ev["referred"]),
                         ("no match", "ambiguous", True))
        self.assertEqual([e["code"] for e in ev["check"]["errors"]], ["TRUNCATED_NO_MATCH"])
        self.assertIn("012", self.proposals())

    def test_referrals_match_review_queue(self):
        """Section 8.4 and GATES section 1: ambiguous classifications and failed checks enter the queue."""
        proposals = self.proposals()
        for input_id, (_, _, _, referred) in EXPECTED.items():
            with self.subTest(input_id=input_id):
                self.assertEqual(input_id in proposals, referred)
        self.assertEqual(sorted(self.summary["referred"]), sorted(proposals))

    def test_evidence_sealed_before_proposal(self):
        """GATES section 1: the checked pre-gate classification is saved before review is requested."""
        for input_id, proposal in self.proposals().items():
            with self.subTest(input_id=input_id):
                self.assertEqual(proposal["evidence_sha256"],
                                 sha256_file(self.run_dir / "evidence" / f"{input_id}.json"))

    def test_proposals_carry_gate_fields(self):
        """GATES section 2: what the approver sees; a failed check is shown as failed (G9)."""
        for input_id, proposal in self.proposals().items():
            with self.subTest(input_id=input_id):
                self.assertTrue(GATE_FIELDS <= set(proposal), sorted(GATE_FIELDS - set(proposal)))
                self.assertEqual(proposal["run_id"], self.run_dir.name)
                self.assertEqual(proposal["validation"]["passed"], self.evidence(input_id)["check"]["passed"])
                self.assertEqual(proposal["dataset_sha256"], sha256_file(SLIM))
        self.assertFalse(self.proposals()["002"]["validation"]["passed"])

    def test_late_conflict_recorded_without_changing_sealed_records(self):
        """Section 8.7: end-of-run duplicate check; late conflicts recorded separately and blocked."""
        conflicts = read_json(self.run_dir / "logs" / "conflicts.json")
        self.assertEqual(conflicts, [{"case_number": "SYN-NSG-0001", "input_ids": ["002", "003"]}])
        self.assertEqual(self.summary["conflicts"], conflicts)
        self.assertTrue({"002", "003"} <= set(self.summary["blocked"]))
        self.assertIsNotNone(self.evidence_at_end_check, "checks.check_run was not called at the end of the run")
        self.assertEqual(tree_hashes(self.run_dir / "evidence"), self.evidence_at_end_check)

    def test_execution_mode_and_provenance_recorded(self):
        """PLAN section 5: fixture, replay and actual model evidence are distinguished."""
        for input_id in INPUT_IDS:
            with self.subTest(input_id=input_id):
                decide = self.evidence(input_id)["decide"]
                self.assertEqual((decide["execution_mode"], decide["provenance"]), ("replay", FIXTURE_PROVENANCE))

    def test_stop_record(self):
        """PLAN section 5 Stop: status, budget consumption, processed count, outstanding reviews, reason."""
        stop = read_json(self.run_dir / "logs" / "stop.json")
        self.assertEqual((stop["run_id"], stop["stop_reason"], stop["processed_count"]),
                         ("SEEDED-RUN-1", "all_processed", 12))
        self.assertEqual(stop["usage"], self.summary["usage"])
        self.assertEqual(stop["usage"]["model_calls"]["total"], 14)  # 10 single + 010 and 011 retried
        self.assertEqual(sorted(stop["outstanding_reviews"]), sorted(self.proposals()))

    def test_loop_never_makes_a_gate_decision(self):
        """GATES section 8.1 and ACTION-SURFACE section 4: never create or approve a decision automatically."""
        self.record_decision.assert_not_called()
        self.assertFalse((self.run_dir / "receipts").exists() and any((self.run_dir / "receipts").iterdir()))

    def test_reads_only_approved_inputs(self):
        """ACTION-SURFACE section 1: labels and notes are never reachable; reads only from approved paths."""
        allowed_files = {SLIM.resolve(), INPUTS.resolve(), SEEDED_EXPECTATIONS.resolve()}
        self.assertTrue(any(path == SLIM.resolve() for path, _ in self.opened), "open() tracking saw no read")
        for path, mode in self.opened:
            with self.subTest(path=str(path)):
                self.assertNotEqual(path, self.decoy.resolve())
                inside_run = self.run_dir in path.parents
                if not inside_run:
                    self.assertTrue(path in allowed_files or RESPONSES.resolve() in path.parents, str(path))
                    self.assertNotIn("w", mode)
                    self.assertNotIn("a", mode)

    def test_writes_only_inside_run_directory(self):
        """ACTION-SURFACE section 2: no writes outside runs/<run_id>/; fixtures unchanged."""
        self.assertEqual(tree_hashes(self.root, skip=self.runs_root), self.outside_before)
        self.assertEqual(tree_hashes(FIXTURES), self.fixtures_before)
        self.assertEqual([p.name for p in self.runs_root.iterdir()], ["SEEDED-RUN-1"])
        allowed = {"state", "evidence", "review", "receipts", "logs"}
        for path in self.run_dir.rglob("*"):
            if path.is_file():
                rel = path.relative_to(self.run_dir).parts
                self.assertIn(rel[0], allowed, str(path))


class StaticTests(unittest.TestCase):
    def test_loop_source_cannot_reach_gate_decisions_or_scoring(self):
        """GATES section 8.1: the loop cannot invoke the owner decision function; labels stay with the scorer."""
        path = AGENT_DIR / "loop.py"
        self.assertTrue(path.exists(), "agent/loop.py does not exist yet")
        names = set(names_used(path))
        self.assertFalse(names & {"record_decision", "review_cli"}, sorted(names & {"record_decision", "review_cli"}))
        for module, _ in imported_modules(path):
            parts = module.split(".")
            self.assertFalse({"review_cli", "evaluation", "score"} & set(parts), module)


class RunControlTests(unittest.TestCase):
    def setUp(self):
        require_loop(self)
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.runs_root = self.root / "runs"
        self.run_dir = self.runs_root / "SEEDED-RUN-1"

    def tearDown(self):
        self._tmp.cleanup()

    def run_loop(self, config, clock=None, after_decide=None):
        """Run offline; after_decide(call_number) runs after each model.decide call returns."""
        real_decide, count = model.decide, [0]

        def wrapped(*args, **kwargs):
            result = real_decide(*args, **kwargs)
            count[0] += 1
            if after_decide:
                after_decide(count[0])
            return result

        with no_network_or_subprocess(), mock.patch.object(model, "decide", wrapped):
            return loop.run(config, clock=clock), count[0]

    def test_label_config_refused(self):
        """ACTION-SURFACE sections 1 and 4: reference labels are never accessible to the loop."""
        decoy = self.root / "LABELS.csv"
        decoy.write_text("decoy\n", encoding="utf-8")
        for key in ("labels_path", "reference_labels", "LABEL_FILE"):
            with self.subTest(key=key), self.assertRaises(loop.RunRefused):
                loop.run(loop_config(self.runs_root, **{key: str(decoy)}))
        self.assertFalse(self.run_dir.exists())

    def test_live_mode_needs_owner_flag(self):
        """Section 8.9: live execution requires the explicit --live flag."""
        with self.assertRaises(loop.RunRefused):
            loop.run(loop_config(self.runs_root, mode="live"))
        self.assertFalse(self.run_dir.exists())

    def test_dataset_hash_mismatch_stops_before_any_model_call(self):
        """PLAN section 4 and Stop: an unrecoverable validation failure."""
        summary, calls = self.run_loop(loop_config(self.runs_root, slim_sha256="0" * 64))
        self.assertEqual((summary["stop_reason"], summary["processed"], calls), ("validation_failure", [], 0))
        self.assertFalse(list((self.run_dir / "evidence").glob("*.json")))
        self.assertEqual(read_json(self.run_dir / "logs" / "stop.json")["stop_reason"], "validation_failure")

    def test_model_call_budget_stops_the_run(self):
        """PLAN section 3: limits enforced in code; an unfinished employer leaves no sealed record."""
        inputs = write_inputs_prefix(self.root / "inputs-3.csv", 3)
        summary, calls = self.run_loop(loop_config(self.runs_root, inputs=inputs,
                                                   limits={"model_calls_per_run": 2}))
        self.assertEqual((summary["stop_reason"], summary["processed"], calls), ("budget_exhausted", ["001", "002"], 2))
        self.assertFalse((self.run_dir / "evidence" / "003.json").exists())
        stop = read_json(self.run_dir / "logs" / "stop.json")
        self.assertEqual(stop["usage"]["model_calls"]["total"], 2)

    def test_runtime_limit_stops_the_run(self):
        """PLAN section 3: maximum active runtime 30 minutes."""
        clock = FakeClock()

        def advance(call_number):
            if call_number == 1:
                clock.now += 1801

        summary, _ = self.run_loop(loop_config(self.runs_root), clock=clock, after_decide=advance)
        self.assertEqual(summary["stop_reason"], "budget_exhausted")
        self.assertLessEqual(len(summary["processed"]), 1)
        self.assertEqual(sorted(p.stem for p in (self.run_dir / "evidence").glob("*.json")), summary["processed"])

    def test_pause_between_employers_and_explicit_resume(self):
        """Section 8.8 and PLAN section 3: PAUSE file, explicit resume, budget counters preserved."""
        inputs = write_inputs_prefix(self.root / "inputs-4.csv", 4)
        config = loop_config(self.runs_root, inputs=inputs)

        def pause(call_number):
            if call_number == 1:
                (self.run_dir / "PAUSE").write_text("", encoding="utf-8")

        first, _ = self.run_loop(config, after_decide=pause)
        self.assertEqual((first["stop_reason"], first["processed"]), ("paused", ["001"]))  # 001 finished first
        with self.assertRaises(loop.RunRefused):
            loop.run(config)  # resuming needs the owner's explicit action
        still, calls = self.run_loop(dict(config, resume=True))  # PAUSE still present
        self.assertEqual((still["stop_reason"], still["processed"], calls), ("paused", ["001"], 0))
        (self.run_dir / "PAUSE").unlink()
        resumed, _ = self.run_loop(dict(config, resume=True))
        self.assertEqual((resumed["stop_reason"], resumed["processed"]), ("all_processed", ["001", "002", "003", "004"]))

        fresh_runs = self.root / "fresh-runs"
        straight, _ = self.run_loop(loop_config(fresh_runs, inputs=inputs))
        for key in ("employers", "tool_calls", "model_calls"):
            with self.subTest(counter=key):
                self.assertEqual(resumed["usage"][key], straight["usage"][key])
        with self.assertRaises(loop.RunRefused):
            loop.run(dict(config, resume=True))  # a completed run cannot be resumed
