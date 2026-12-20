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


V2_RUN = "2026-12-18_043719_yellow-v2-2"
HAS_V2_DATA = (ROOT / "data" / "v2" / "clean.parquet").exists()


class TestApprovedRunsPlantedCopies(unittest.TestCase):
    """Added after the fresh-clone check (2026-12-19). An approval is bound to its run's planted development copies,
    runs/<run>/exam/planted-25 and planted-99. They are data, so git ignores them, and a fresh clone did not have
    them: gate --verify, and so run_demo.sh's step 2, said the approval no longer counts. setup_data.py rebuilds them
    from the run's committed plan, with the code the run used, and checks every file against the approval's hashes."""

    def test_every_approval_is_listed_with_its_seeds_and_recorded_hashes(self):
        got = {(r.name, seed): want for r, seed, want in setup_data.approved_planted()}
        for seed in (25, 99):
            self.assertIn((V2_RUN, seed), got)
            want = got[(V2_RUN, seed)]
            self.assertEqual(len(want), 19)  # 18 planted copies and the answer key
            self.assertIn("answer_key.json", want)

    @unittest.skipUnless(HAS_V2_DATA, "needs data/ (setup_data.py)")
    def test_a_rebuild_matches_the_approval_byte_for_byte(self):
        run_dir, seed, want = next(x for x in setup_data.approved_planted() if x[0].name == V2_RUN and x[1] == 25)
        with tempfile.TemporaryDirectory() as d:
            setup_data.plant_copies(run_dir, seed, Path(d))
            self.assertEqual(setup_data.compare(Path(d), want), [])

    @unittest.skipUnless(HAS_V2_DATA, "needs data/ (setup_data.py)")
    def test_a_rebuild_never_replaces_a_file_already_there(self):
        """The answer key is committed; a rebuild must not overwrite it (a difference is reported, not hidden)."""
        run_dir = ROOT / "runs" / V2_RUN
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "answer_key.json").write_bytes(b"committed")
            setup_data.plant_copies(run_dir, 25, Path(d))
            self.assertEqual((Path(d) / "answer_key.json").read_bytes(), b"committed")
            self.assertTrue((Path(d) / "p01_negative_value__passenger_count.parquet").is_file())


if __name__ == "__main__":
    unittest.main()
