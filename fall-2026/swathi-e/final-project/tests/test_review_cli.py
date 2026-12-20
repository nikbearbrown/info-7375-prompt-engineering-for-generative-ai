# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/GATES.md sections 2, 3, 5, 7 and 8.6 and
# packet/PLAN.md sections 4, 7.8 and 9.5, before agent/review_cli.py exists.
"""Owner review CLI: shows the exact proposal and full fingerprint, requires the typed fingerprint, records the
owner's decision with decision_source "human".

Interface these tests expect from agent/review_cli.py:

    review_cli.pending(run_dir) -> proposal dicts from run_dir/review/*.json whose gate.review_status is
        "pending", sorted by proposal_id
    review_cli.review(run_dir, proposal_id, input_fn, out) -> the saved receipt, or None if nothing was saved
        1. writes gate.render_review(proposal) to out (the full SHA-256 fingerprint, GATES section 2)
        2. input_fn(...) asks for the decision: APPROVE, REFUSE or DEFER (case-insensitive); anything else or
           blank -> nothing recorded, returns None
        3. input_fn(...) asks for the reason
        4. input_fn(...) asks the owner to type the full fingerprint; blank -> nothing recorded, returns None
        5. calls gate.record_decision(store, proposal, decision, gate.OWNER_ROLE, <typed text, stripped>, reason,
           "human") through the gate module; on gate.GateRejected it writes the rejection to out and returns None
    review_cli.main(argv, input_fn=input, out=sys.stdout) -> exit code
        --run-dir PATH lists pending proposals (exit 0); --run-dir PATH --proposal ID reviews one (exit 0 when a
        receipt was saved, 1 when nothing was saved, 2 for an unknown proposal). There is no option to set the
        role or the decision source.

Human input is simulated and receipt creation is mocked or saved as decision_source "test" (tests/_runs.py
as_test_receipt): no automated test creates a "human" receipt (PLAN.md 9.5, GATES.md 8.6). The runs are SEEDED
replay runs. Standard library only; no network.
"""

import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

from _runs import as_test_receipt, copy_run, sealed_run, tree_hashes
from _support import load, no_network_or_subprocess

review_cli, IMPORT_ERROR = load("review_cli")
gate, _ = load("gate")


class ScriptedInput:
    """Answers prompts in order and records the output shown before each prompt."""

    def __init__(self, answers, out):
        self.answers, self.out, self.seen_before_prompt, self.prompts = list(answers), out, [], []

    def __call__(self, prompt=""):
        self.prompts.append(prompt)
        self.seen_before_prompt.append(self.out.getvalue())
        if not self.answers:
            raise AssertionError(f"unexpected extra prompt: {prompt!r}")
        return self.answers.pop(0)


class ReviewCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.sealed = sealed_run(pathlib.Path(cls._tmp.name) / "runs") if review_cli is not None else None

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        if review_cli is None:
            self.fail(f"agent.review_cli is not importable: {IMPORT_ERROR}")
        self._run_tmp = tempfile.TemporaryDirectory()
        self.run_dir = copy_run(self.sealed, self._run_tmp.name)

    def tearDown(self):
        receipts = list((self.run_dir / "receipts").glob("*.json"))
        human = [p.name for p in receipts
                 if json.loads(p.read_text(encoding="utf-8")).get("decision_source") == "human"]
        self._run_tmp.cleanup()
        self.assertEqual(human, [], "an automated test created a human receipt")

    def proposal(self, input_id):
        return json.loads((self.run_dir / "review" / f"{input_id}.json").read_text(encoding="utf-8"))

    def run_review(self, input_id, answers, record=None):
        out = io.StringIO()
        scripted = ScriptedInput(answers, out)
        record = record or mock.MagicMock(side_effect=AssertionError("record_decision should not be called"))
        with no_network_or_subprocess(), mock.patch.object(gate, "record_decision", record):
            result = review_cli.review(self.run_dir, self.proposal(input_id)["proposal_id"], scripted, out)
        return result, out.getvalue(), scripted, record


class ReviewTests(ReviewCase):
    def test_full_fingerprint_shown_before_any_prompt(self):
        """GATES section 2: the owner sees the exact proposal and its full fingerprint before deciding."""
        proposal = self.proposal("009")
        fp = gate.fingerprint(proposal)
        _, out, scripted, _ = self.run_review("009", [""])
        self.assertIn(gate.render_review(proposal), scripted.seen_before_prompt[0])
        self.assertIn(fp, scripted.seen_before_prompt[0])
        self.assertEqual(len(fp), 64)

    def test_typed_fingerprint_role_and_source_passed_to_gate(self):
        """GATES sections 2 and 5: the typed fingerprint (not a computed one), role owner, source human."""
        record = mock.MagicMock(return_value={"receipt_id": "0" * 32, "decision": "APPROVE"})
        typed = "  " + "ab" * 32 + "  "
        result, _, scripted, record = self.run_review("009", ["approve", "SEEDED reason", typed], record)
        self.assertEqual(len(scripted.prompts), 3)
        record.assert_called_once()
        store, proposal, decision, role, entered, reason, source = record.call_args.args
        self.assertEqual((decision, role, entered, reason, source),
                         ("APPROVE", gate.OWNER_ROLE, "ab" * 32, "SEEDED reason", "human"))
        self.assertEqual(proposal, self.proposal("009"))
        self.assertEqual(pathlib.Path(store.run_dir).resolve(), self.run_dir.resolve())
        self.assertEqual(result["receipt_id"], "0" * 32)

    def test_gate_rejection_reported_and_nothing_saved(self):
        """GATES G12: an incorrect fingerprint is rejected; the CLI reports it and saves nothing."""
        record = mock.MagicMock(side_effect=gate.GateRejected("fingerprint_mismatch: SEEDED"))
        result, out, _, _ = self.run_review("009", ["REFUSE", "SEEDED reason", "f" * 64], record)
        self.assertIsNone(result)
        self.assertIn("fingerprint_mismatch", out)
        self.assertEqual(list((self.run_dir / "receipts").glob("*.json")), [])

    def test_blank_or_unknown_decision_records_nothing(self):
        for answers in ([""], ["maybe"], ["REVOKE"], ["ESCALATE"]):
            with self.subTest(answers=answers):
                result, _, scripted, _ = self.run_review("009", answers)
                self.assertIsNone(result)
                self.assertEqual(len(scripted.prompts), 1)

    def test_blank_fingerprint_records_nothing(self):
        """The fingerprint must be typed; the CLI never fills it in."""
        result, _, _, _ = self.run_review("009", ["DEFER", "SEEDED reason", "   "])
        self.assertIsNone(result)

    def test_defer_keeps_proposal_pending(self):
        """GATES section 3: DEFER keeps the proposal in the persistent review queue (test receipt)."""
        calls = []
        fp = gate.fingerprint(self.proposal("009"))
        before = [p["proposal_id"] for p in review_cli.pending(self.run_dir)]
        result, _, _, _ = self.run_review("009", ["DEFER", "SEEDED reason", fp], as_test_receipt(calls))
        self.assertEqual((result["decision"], result["resulting_status"]), ("DEFER", "pending"))
        self.assertEqual(calls[0]["decision_source"], "human")  # what the CLI asked for
        self.assertEqual([p["proposal_id"] for p in review_cli.pending(self.run_dir)], before)

    def test_refuse_removes_from_pending_queue(self):
        calls = []
        fp = gate.fingerprint(self.proposal("002"))
        self.run_review("002", ["REFUSE", "SEEDED reason", fp], as_test_receipt(calls))
        pending_ids = [p["input_id"] for p in review_cli.pending(self.run_dir)]
        self.assertNotIn("002", pending_ids)
        self.assertIn("009", pending_ids)

    def test_sealed_evidence_and_proposals_unchanged_by_a_decision(self):
        """GATES G11 and PLAN section 4: a gate decision never changes the sealed pre-gate record."""
        before = {"evidence": tree_hashes(self.run_dir / "evidence"),
                  "review": tree_hashes(self.run_dir / "review"),
                  "state": (self.run_dir / "state" / "run-state.json").read_bytes()}
        fp = gate.fingerprint(self.proposal("009"))
        result, _, _, _ = self.run_review("009", ["APPROVE", "SEEDED reason", fp], as_test_receipt([]))
        self.assertEqual(result["decision"], "APPROVE")
        self.assertEqual(tree_hashes(self.run_dir / "evidence"), before["evidence"])
        self.assertEqual(tree_hashes(self.run_dir / "review"), before["review"])
        self.assertEqual((self.run_dir / "state" / "run-state.json").read_bytes(), before["state"])


class MainTests(ReviewCase):
    def test_lists_pending_proposals(self):
        out = io.StringIO()
        code = review_cli.main(["--run-dir", str(self.run_dir)], input_fn=ScriptedInput([], out), out=out)
        self.assertEqual(code, 0)
        for input_id in ("002", "003", "004", "005", "007", "009", "011", "012"):
            self.assertIn(self.proposal(input_id)["proposal_id"], out.getvalue())

    def test_unknown_proposal_exit_2(self):
        out = io.StringIO()
        code = review_cli.main(["--run-dir", str(self.run_dir), "--proposal", "SEEDED-RUN-1-999"],
                               input_fn=ScriptedInput([], out), out=out)
        self.assertEqual(code, 2)

    def test_role_and_source_cannot_be_overridden(self):
        """GATES section 5: only the owner decides; automated callers cannot pose as the owner or as a test."""
        for extra in (["--role", "agent"], ["--decision-source", "test"], ["--source", "test"]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                review_cli.main(["--run-dir", str(self.run_dir), "--proposal", "x"] + extra,
                                input_fn=ScriptedInput([], io.StringIO()), out=io.StringIO())
