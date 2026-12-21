"""A diagnosis after a held-out set was scored (Ethan's decision, 2026-12-17, after February showed 1 good row flagged).
Which rule flagged which good row, so the finding can be judged. It is not a new score: it runs only after the set
was scored once, only with the same approved checks, and it writes its own file. Written before the code.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import final  # noqa: E402
from test_gate import Env, sha  # noqa: E402
from test_must_never import dt_table, fake_set  # noqa: E402


class TestDiagnosis(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.root = self.e.d / "data-heldout"
        df = dt_table(seed=3)
        df.loc[7, "trip_distance"] = -1.5                    # one row the checks reject but the clean rules allow
        self.manifests = {"yellow-2025-02": fake_set(self.root, "yellow-2025-02", df)}
        self.e.decide("approve", "ok", sha(self.e.run / "round1" / "checks.py")[:8])
        self.a = self.e.approved / self.e.state["run_id"] / "approval.json"
        self.kw = dict(heldout_root=self.root, out=lambda *a, **k: None, approved_dir=self.e.approved)

    def score(self):
        return final.score_after_approval(self.a, "yellow-2025-02", manifests=self.manifests, **self.kw,
                                          **{k: v for k, v in self.e.kw().items() if k != "approved_dir"})

    def test_only_after_the_set_was_scored(self):
        with self.assertRaises(final.Refused) as r:
            final.diagnose(self.a, "yellow-2025-02", **self.kw)
        self.assertIn("scored", str(r.exception))

    def test_it_names_the_rule_the_column_and_the_row(self):
        self.assertEqual(self.score()["clean"]["flagged_rows"], 1)
        d = final.diagnose(self.a, "yellow-2025-02", **self.kw)
        self.assertEqual(len(d["flagged"]), 1)
        f = d["flagged"][0]
        self.assertEqual(f["row"], 7)
        self.assertEqual(f["rules"], [{"column": "trip_distance", "check": "greater_than_or_equal_to(0)",
                                       "value": "-1.5"}])
        self.assertEqual(f["values"]["trip_distance"], -1.5)
        self.assertEqual(sorted(f["values"]), sorted(dt_table().columns))

    def test_it_is_labelled_as_a_diagnosis_and_leaves_the_score_alone(self):
        self.score()
        result = self.e.approved / self.e.state["run_id"] / "heldout-yellow-2025-02.json"
        before = result.read_bytes()
        d = final.diagnose(self.a, "yellow-2025-02", **self.kw)
        saved = json.loads((result.parent / "diagnosis-yellow-2025-02.json").read_text())
        self.assertEqual(saved, d)
        self.assertIn("not a new score", d["what"])
        self.assertEqual(d["checks_sha256"], json.loads(before)["checks_sha256"])
        self.assertEqual(result.read_bytes(), before)

    def test_it_refuses_checks_other_than_the_ones_scored(self):
        self.score()
        c = self.a.parent / "checks.py"
        c.write_text(c.read_text() + " ")
        with self.assertRaises(final.Refused):
            final.diagnose(self.a, "yellow-2025-02", **self.kw)


if __name__ == "__main__":
    unittest.main()
