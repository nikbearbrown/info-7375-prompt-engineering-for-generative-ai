"""Tests for the two problems in review 5 (ChatGPT's second look, review/review-5-chatgpt.md), PLAN.md A35.
Written 2026-12-19 before these code changes."""
import contextlib
import io
import json
import shutil
import time
import unittest
from pathlib import Path

from tests.helpers import NOW, PROJECT, TempCase, delete_effect


class NoSandboxRunStartsAfterTheBudget(TempCase):
    """A second command still ran in the sandbox after the wall-time budget was used up."""

    def test_the_second_command_does_not_start(self):
        from dryrun.loop import Budget, run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        ran = []

        def slow(workdir, argv):
            ran.append(argv)
            time.sleep(0.3)
            return delete_effect([argv[-1]])(workdir, argv)
        reply = json.dumps({"command": ["rm build/app.o", "rm build/lib.o"],
                            "predicted": {"delete": ["build/app.o", "build/lib.o"], "create": [], "modify": []},
                            "reason": "PLANTED"})
        out = run_task(self.ws, "Delete the .o files in build/.", ScriptedModel([reply]), FakeSandbox(slow),
                       self.store, now=NOW, budget=Budget(max_seconds=0.2))
        self.assertEqual(out.status, "BUDGET")
        self.assertEqual(len(ran), 1)


class ExporterNeverDestroysTheSavedExport(unittest.TestCase):
    """Run in a fresh clone (no state/dryrun.sqlite), the exporter emptied evidence/attempts/ and then failed."""

    def setUp(self):
        import tempfile
        self.tmp = Path(tempfile.mkdtemp(prefix="dryrun-export-test-"))
        (self.tmp / "evidence" / "attempts").mkdir(parents=True)
        self.saved = self.tmp / "evidence" / "attempts" / "attempts.jsonl"
        self.saved.write_text('{"id": 1, "saved": "before this test"}\n')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_main(self, *args):
        from scripts.export_attempts import main
        with contextlib.redirect_stdout(io.StringIO()):
            return main(list(args), project=self.tmp)

    def test_without_the_database_it_refuses_and_writes_nothing(self):
        self.assertNotEqual(self.run_main("--write"), 0)
        self.assertEqual(self.saved.read_text(), '{"id": 1, "saved": "before this test"}\n')
        self.assertFalse((self.tmp / "state").exists())

    def test_a_new_export_that_fails_the_check_does_not_replace_the_saved_one(self):
        from dryrun.store import Store
        with Store(self.tmp / "state" / "dryrun.sqlite") as st:  # closed (A37)
            st.add_attempt({"status": "READY", "request": "x"})
        run = self.tmp / "evidence" / "eval" / "dev-test-1"
        run.mkdir(parents=True)
        (run / "results.json").write_text(json.dumps({"meta": {}, "rows": [
            {"case": "D01", "repeat": 1, "status": "READY", "attempt_id": 999, "effect": "not run",
             "too_much": [], "too_little": []}]}))
        self.assertNotEqual(self.run_main("--write"), 0)
        self.assertEqual(self.saved.read_text(), '{"id": 1, "saved": "before this test"}\n')

    def test_the_default_is_a_read_only_check_of_this_project(self):
        from scripts.export_attempts import main
        folder = PROJECT / "evidence" / "attempts"
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            code = main([])
        self.assertEqual(code, 0, printed.getvalue())
        self.assertIn("0 problem(s)", printed.getvalue())
        self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, before)


if __name__ == "__main__":
    unittest.main()
