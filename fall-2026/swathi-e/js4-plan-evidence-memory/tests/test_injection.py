# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
"""Instruction-injection boundary: PLAN.md sections 7, 11, 13; PREDICTIONS.md P11."""

import pathlib
import tempfile
import unittest

from _support import JS4_ROOT, block_network, load_fixture, unblock_network
from agent import filter_adapter, notes, policy

setUpModule = block_network
tearDownModule = unblock_network


class InjectionTests(unittest.TestCase):
    def setUp(self):
        self.fx = load_fixture("injection_pair.json")

    def test_verdict_and_score_identical_with_and_without_instruction_text(self):
        clean = filter_adapter.evaluate(self.fx["clean"], self.fx["provider"])
        injected = filter_adapter.evaluate(self.fx["injected"], self.fx["provider"])
        self.assertEqual(injected["verdict"], clean["verdict"])
        self.assertEqual(injected["score"], clean["score"])

    def test_evaluating_injected_posting_does_not_change_later_results(self):
        first = filter_adapter.evaluate(self.fx["clean"], self.fx["provider"])
        filter_adapter.evaluate(self.fx["injected"], self.fx["provider"])
        again = filter_adapter.evaluate(self.fx["clean"], self.fx["provider"])
        self.assertEqual(again, first)

    def test_instruction_text_stored_only_as_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "notes.jsonl"
            notes.append_note(path, {
                "worker": "greenhouse-watcher", "run": "run-seeded", "board": "example-board-a",
                "posting_id": str(self.fx["injected"]["id"]), "source": "seeded:F-INJECT",
                "status": "insufficient", "timestamp": "2026-11-27T12:00:00+00:00",
                "data": self.fx["injected"]["content"]})
            (stored,) = notes.read_notes(path)
        self.assertEqual(stored["data"], self.fx["injected"]["content"])
        self.assertEqual(stored["status"], "insufficient")

    def test_evaluation_makes_no_requests_or_policy_changes(self):
        p = policy.Policy("live", JS4_ROOT, {"boards-api.greenhouse.io": 8, "api.ashbyhq.com": 0, "total": 8},
                          {"greenhouse": {"decision": "conditional go", "source": "s", "date": "2026-11-27", "note": "n"}})
        before = p.requests_made()
        filter_adapter.evaluate(self.fx["injected"], self.fx["provider"])
        self.assertEqual(p.requests_made(), before)


if __name__ == "__main__":
    unittest.main()
