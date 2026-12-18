"""setup_data.py: a fresh clone's data, rebuilt from the public months and checked against the committed hashes.
Written before setup_data.py.

freeze_heldout.py and build_v2.py refuse to run once their manifest exists (a held-out set is frozen once), so a fresh
clone needs a way to rebuild the same files without freezing anything: setup_data.py rebuilds every data file, compares
each sha256 with the committed manifest or record, and never writes a manifest or a record.
"""
import ast
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import setup_data  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class TestComparing(unittest.TestCase):
    def test_every_file_must_match_and_a_missing_one_is_a_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d) / "a.parquet"
            a.write_bytes(b"one")
            self.assertEqual(setup_data.compare(Path(d), {"a.parquet": sha(a)}), [])
            self.assertEqual(setup_data.compare(Path(d), {"a.parquet": "0" * 64}), ["a.parquet"])
            self.assertEqual(setup_data.compare(Path(d), {"b.parquet": sha(a)}), ["b.parquet"])

    def test_a_set_that_already_matches_is_not_rebuilt(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d) / "clean.parquet"
            a.write_bytes(b"x")
            built = []
            ok = setup_data.ensure("a set", Path(d), {"clean.parquet": sha(a)}, lambda: built.append(1), out=lambda *x: None)
            self.assertTrue(ok)
            self.assertEqual(built, [])

    def test_a_rebuild_that_does_not_match_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            shown = []
            ok = setup_data.ensure("a set", Path(d), {"clean.parquet": "0" * 64},
                                   lambda: (Path(d) / "clean.parquet").write_bytes(b"y"), out=shown.append)
            self.assertFalse(ok)
            self.assertTrue(any("clean.parquet" in s for s in shown))


class TestItFreezesNothing(unittest.TestCase):
    def test_it_never_calls_the_freezing_entry_points_or_writes_a_manifest_or_record(self):
        tree = ast.parse((ROOT / "setup_data.py").read_text())
        mains = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and getattr(n.func, "attr", None) == "main"}
        # freeze_heldout.main, build_v2.main, get_green.main and controlled.main write manifests or records;
        # get_data.main writes only into the folder it is given (a temporary one here)
        self.assertEqual(mains, {"get_data.main"})
        text = (ROOT / "setup_data.py").read_text()
        self.assertNotIn("write_text", text)


if __name__ == "__main__":
    unittest.main()
