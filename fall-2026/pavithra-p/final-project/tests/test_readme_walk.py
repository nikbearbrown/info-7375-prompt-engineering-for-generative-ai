"""A problem found by walking the README from a clean copy of the commit (PLAN.md A36). Written 2026-12-19
before the change. After README step 4 (a new failure run), the read-only export check compared the new run's
rows with the saved export, whose attempt numbers belong to the original runs, and reported 26 false problems."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path


class ExportCheckSkipsRunsMadeAfterTheExport(unittest.TestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dryrun-walk-test-"))
        att = self.tmp / "evidence" / "attempts"
        att.mkdir(parents=True)
        (att / "attempts.jsonl").write_text(json.dumps({"id": 5, "status": "DECLINED", "changes": None}) + "\n")
        (att / "covers.json").write_text(json.dumps({"runs": ["failure-planted-old"]}))
        row = {"case": "X05", "repeat": 1, "status": "DECLINED", "attempt_id": 5, "effect": "not run",
               "too_much": [], "too_little": []}
        for name, status in (("failure-planted-old", "DECLINED"), ("failure-planted-new", "READY")):
            run = self.tmp / "evidence" / "eval" / name
            run.mkdir(parents=True)
            (run / "results.json").write_text(json.dumps({"meta": {}, "rows": [dict(row, status=status)]}))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_run_folder_newer_than_the_export_is_skipped_and_named(self):
        from scripts.export_attempts import main
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            code = main([], project=self.tmp)
        self.assertEqual(code, 0, printed.getvalue())
        self.assertIn("failure-planted-new", printed.getvalue())
        self.assertIn("re-derived 1 saved", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
