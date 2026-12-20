"""Finding 1 of the independent review (2026-12-20, packet/09-audit-note.md). Written before the fix.

The review showed that check_policy (loop.py) refuses a fixed list of names, so numpy and pandas functions it didn't
list (np.fromfile, np.loadtxt, np.save, .tofile, pd.io.common.os.*, pd.io.common.urlopen) were allowed. The writer's
checks run inside its tool server, so they could read a held-out answer key or the plan and return the contents
through the development report. No recorded run used such a call.

loop.py is one of the scorer files an approval is bound to, so it stays as it is. The fix is a second guard, an
allow-list, applied where the writer's code enters (write_checks) and where it is run for feedback (clean_flags).
The same review found that PROTECTED left out gate.py, final.py and approved/.
"""
import glob
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import feedback, run  # noqa: E402
from loop import check_policy  # noqa: E402
from test_tools import make_run  # noqa: E402

HEAD = "import numpy as np\nimport pandas as pd\nimport pandera.pandas as pa\n"


def checks_with(expr):
    """A checks file whose one custom check evaluates expr (the shape of the reviewer's reproduction)."""
    return HEAD + ("# fares are never negative\n"
                   "schema = pa.DataFrameSchema({\"fare_amount\": pa.Column(float, pa.Check(lambda s: "
                   + expr + " is not None))})\n")


# each of these passed check_policy when the review ran
BYPASSES = {
    "np.fromfile": "np.fromfile('answer_key.json', dtype='uint8')",
    "np.loadtxt": "np.loadtxt('answer_key.json', dtype=str)",
    "np.genfromtxt": "np.genfromtxt('answer_key.json', dtype=str)",
    "np.save": "np.save('out.npy', s.values)",
    ".tofile": "s.values.tofile('out.bin')",
    "pd.io.common.os.listdir": "pd.io.common.os.listdir('.')",
    "pd.io.common.urlopen": "pd.io.common.urlopen('http://example.com')",
    "pd.io.common.os.posix_spawn": "pd.io.common.os.posix_spawn",
    "pd.io.common.os.execv": "pd.io.common.os.execv",
    "a module kept in a variable": "(lambda m: m.fromfile)(np)",
    "__builtins__": "__builtins__",
}


class TestTheGuard(unittest.TestCase):
    def test_each_bypass_passed_check_policy_and_is_refused_by_the_guard(self):
        for what, expr in BYPASSES.items():
            with self.subTest(what):
                code = checks_with(expr)
                self.assertEqual(check_policy(code), [], "check_policy was expected to miss this (the review's gap)")
                self.assertTrue(feedback.io_guard(code), f"{what} should be refused")

    def test_from_imports_of_file_functions_and_star_imports_are_refused(self):
        for line in ("from numpy import fromfile", "from pandas import io", "from numpy import *",
                     "from pandas.io import common"):
            with self.subTest(line):
                code = line + "\nimport pandera.pandas as pa\n# none\nschema = pa.DataFrameSchema({})\n"
                self.assertTrue(feedback.io_guard(code) or check_policy(code))

    def test_ordinary_checks_pass(self):
        code = HEAD + (
            "# pick-ups are real dates\n"
            "LOWER = pd.Timestamp('2025-01-01')\n"
            "schema = pa.DataFrameSchema({\n"
            "    # fares are finite and never negative\n"
            "    \"fare_amount\": pa.Column(float, [pa.Check.ge(0), pa.Check(lambda s: np.isfinite(s))]),\n"
            "    # pick-ups fall on or after the lower date\n"
            "    \"tpep_pickup_datetime\": pa.Column(pd.Timestamp, pa.Check(lambda s: s.dt.year >= LOWER.year)),\n"
            "    # distances are numbers\n"
            "    \"trip_distance\": pa.Column(float, pa.Check(lambda s: pd.api.types.is_number(s.mean()))),\n"
            "})\n")
        self.assertEqual(feedback.io_guard(code), [])

    def test_every_recorded_checks_file_passes_so_no_replay_changes(self):
        files = sorted(set(glob.glob(str(ROOT / "runs" / "*" / "round*" / "checks.py"))
                           + glob.glob(str(ROOT / "approved" / "**" / "checks*.py"), recursive=True)))
        self.assertGreaterEqual(len(files), 21)
        for f in files:
            with self.subTest(Path(f).relative_to(ROOT)):
                self.assertEqual(feedback.io_guard(Path(f).read_text()), [])


class TestWhereTheGuardApplies(unittest.TestCase):
    def test_write_checks_refuses_a_file_read_and_writes_nothing(self):
        for version in (1, 2):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as d:
                t = make_run(d, "writer")
                t.cfg["version"] = version
                r = t.call("write_checks", {"code": checks_with(BYPASSES["np.fromfile"])})
                self.assertFalse(r["ok"])
                self.assertIn("file-access guard", r["refused"])
                self.assertFalse((Path(d) / "round1" / "checks.py").exists())

    def test_the_clean_copy_feedback_never_runs_it(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            make_run(d, "writer")
            target = d / "written-by-the-checks.npy"
            checks = d / "checks.py"
            checks.write_text(checks_with(f"np.save({str(target)!r}, s.values)"))
            rep = feedback.clean_flags(checks, d / "dev" / "clean.parquet")
            self.assertFalse(target.exists(), "the checks ran and wrote a file")
            self.assertTrue(any("file-access guard" in c["failure"] for c in rep["column_level"]))


class TestProtected(unittest.TestCase):
    def test_the_gate_the_after_approval_scorer_and_the_approvals_are_protected(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            make_run(d, "writer")
            names = set(run.protected(d / "dev" / "clean.parquet", d / "no-docs.json", d))
        for f in ("datasentry/gate.py", "datasentry/final.py", "approved/gate-log.jsonl"):
            self.assertIn(f, names)


if __name__ == "__main__":
    unittest.main()
