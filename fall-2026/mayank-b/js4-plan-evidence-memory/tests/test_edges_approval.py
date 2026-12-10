"""S0->S1 edge after a re-approval (found 2026-12-06 in review/run-by-mayank.txt: the day-1/day-2 runs
ran under the v0.2 approval, and the check compared them with the later v0.3 record, so it failed).

The edge must pass when the run's hashes equal an approval that is ON RECORD (current or kept, e.g.
config/plan-approval-v0.2.json), and fail when they equal none of them.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from js4 import edges, gate  # noqa: E402

V02 = {"PLAN.md": "a" * 64}
V03 = {"PLAN.md": "b" * 64}


def s0(res):
    return [e for e in res["edges"] if e["edge"] == "S0->S1"][0]


class S0EdgeAfterReapproval(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "config").mkdir()
        for f in gate.APPROVED_FILES:  # verify() also reports today's hashes of these files
            (self.root / f).write_text("x")
        (self.root / "config/plan-approval.json").write_text(json.dumps({"sha256": V03, "how": "v0.3"}))
        self.run = self.root / "runs/r"
        self.run.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def gate(self, hashes):
        (self.run / "gate.json").write_text(json.dumps({"ok": True, "hashes_at_run": hashes}))

    def test_run_under_kept_older_approval_passes_and_names_it(self):
        (self.root / "config/plan-approval-v0.2.json").write_text(json.dumps({"sha256": V02, "how": "v0.2"}))
        self.gate(V02)
        e = s0(edges.verify(self.root, self.run))
        self.assertTrue(e["pass"], e)
        self.assertIn("plan-approval-v0.2.json", e["detail"])

    def test_run_under_current_approval_passes(self):
        self.gate(V03)
        self.assertTrue(s0(edges.verify(self.root, self.run))["pass"])

    def test_run_matching_no_approval_on_record_fails(self):
        (self.root / "config/plan-approval-v0.2.json").write_text(json.dumps({"sha256": V02, "how": "v0.2"}))
        self.gate({"PLAN.md": "c" * 64})
        self.assertFalse(s0(edges.verify(self.root, self.run))["pass"])

    def test_gate_not_ok_fails_even_if_hashes_match(self):
        (self.run / "gate.json").write_text(json.dumps({"ok": False, "hashes_at_run": V03}))
        self.assertFalse(s0(edges.verify(self.root, self.run))["pass"])


if __name__ == "__main__":
    unittest.main()
