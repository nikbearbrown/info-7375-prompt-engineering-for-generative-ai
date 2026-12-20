"""js4.demo_premortem in a temporary root with a fake git (no processes)."""

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from js4 import demo_premortem as demo

REAL_ROOT = Path(__file__).resolve().parent.parent


class DemoTests(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        shutil.copytree(REAL_ROOT / "config", self.root / "config")
        (self.root / "data").mkdir()
        shutil.copy(REAL_ROOT / "data" / "target.example.json",
                    self.root / "data")
        self.git = lambda args, root: (0, "")

    def tearDown(self):
        self._tmp.cleanup()

    def run_demo(self):
        with redirect_stdout(io.StringIO()) as out:
            result = demo.run_demo(self.root, self.git)
        return result, out.getvalue()

    def test_all_four_outcomes_as_predicted(self):
        result, _ = self.run_demo()
        self.assertEqual({k: result[k] for k in "abcd"},
                         {"a": True, "b": True, "c": True, "d": True})

    def test_interleaving_with_and_without_check(self):
        a = demo.interleaving(True)
        stale = [e for e in a["events"] if e["event"] == "notes_stale"]
        self.assertEqual((stale[0]["expected_version"],
                          stale[0]["found_version"]), (1, 2))
        self.assertEqual(a["final_version"], 3)
        self.assertIn(("A", 2), a["final_owners"])
        b = demo.interleaving(False)
        self.assertEqual(b["final_owners"], [("A", 900), ("B", 1)])

    def test_files_labeled_and_write_once(self):
        result, _ = self.run_demo()
        self.assertEqual(result["written"],
                         ["out/evidence/premortem-trigger.txt",
                          "out/evidence/planted-error.txt"])
        pre = (self.root / "out/evidence/premortem-trigger.txt").read_text()
        err = (self.root / "out/evidence/planted-error.txt").read_text()
        self.assertTrue(pre.startswith("SIMULATED / PLANTED"))
        self.assertTrue(err.startswith("PLANTED ERROR"))
        self.assertIn("NOT Claude", pre)
        self.assertIn("NOT Claude", err)
        self.assertIn("claim says 99, trace new = 42", err)
        result, out = self.run_demo()
        self.assertEqual(result["written"], [])
        self.assertIn("NOT WRITTEN", out)
        self.assertEqual(
            (self.root / "out/evidence/premortem-trigger.txt").read_text(),
            pre)

    def test_project_state_untouched(self):
        self.run_demo()
        self.assertFalse((self.root / "out" / "state").exists())

    def test_dirty_config_makes_c_a_surprise(self):
        self.git = lambda args, root: (0, " M config/budgets.json\n")
        result, out = self.run_demo()
        self.assertFalse(result["c"])
        self.assertIn("SURPRISE", out)


if __name__ == "__main__":
    unittest.main()
