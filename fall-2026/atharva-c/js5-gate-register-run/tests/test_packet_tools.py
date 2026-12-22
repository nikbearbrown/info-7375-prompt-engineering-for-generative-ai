"""Tests for the packet tools (written after the code, 2026-12-07)."""

import json
import tempfile
import unittest
from pathlib import Path

from agent import claimgraph as CG
from agent import linkcheck as LC


class LinkCheck(unittest.TestCase):
    def run_on(self, doc: str, target: str):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "t.md").write_text(target)
            (Path(d) / "a.md").write_text(doc)
            return LC.check_file(Path(d) / "a.md")

    def test_true_claim_passes(self):
        rows = self.run_on('[t](t.md#results) <!-- says: "14 of 14 live" -->', "# Results\n14 of **14** live\n")
        self.assertTrue(all(ok for _, ok, _ in rows), rows)

    def test_false_claim_fails(self):
        rows = self.run_on('[t](t.md) <!-- says: "13 of 14 live" -->', "14 of 14 live\n")
        self.assertFalse(rows[0][1])

    def test_missing_anchor_and_missing_file_fail(self):
        self.assertFalse(self.run_on("[t](t.md#nope)", "# Results\n")[0][1])
        self.assertFalse(self.run_on("[t](gone.md)", "")[0][1])

    def test_unparsed_says_note_fails_instead_of_passing_silently(self):
        rows = self.run_on('[t](t.md) <!-- says: "a \\"quoted\\" word" -->', 'a "quoted" word\n')
        self.assertTrue(any(not ok and "parsed" in why for _, ok, why in rows), rows)


class ClaimGraph(unittest.TestCase):
    def test_untagged_registry_and_unregistered_tag(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "r.json"
            f.write_text(json.dumps({"skip": {"skip_rate": 0.5}}))
            reg = {"C1": {"claim": "half", "evidence": [{"type": "json", "file": str(f), "path": "skip.skip_rate", "equals": 0.5}]},
                   "C3": {"claim": "wrong", "evidence": [{"type": "json", "file": str(f), "path": "skip.skip_rate", "equals": 0.9}]}}
            rows = {r["id"]: r["status"] for r in CG.build("a [C1] b [C2] c [C3]", reg)}
        self.assertEqual(rows, {"C1": "supported", "C2": "UNSUPPORTED", "C3": "CONTRADICTED"})


if __name__ == "__main__":
    unittest.main()
