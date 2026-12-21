"""Fixes after Ashwin's stranger run on 2026-12-20 (PLAN.md A37). Written before the fixes.

His report is saved word for word in evidence/stranger-run/. It found: SQLite ResourceWarnings in
the test output, "Docker is not running" when Docker was running but its socket was refused, a
traceback for `show 1` when there was no attempt 1, review tests failing where no terminal could
be opened, and evaluation lines saying "wrong" without saying whose. These tests pin each one.
"""
import contextlib
import gc
import io
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

from tests.helpers import PROJECT


class TempDir(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dryrun-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)


class TheStoreCanBeClosed(TempDir):
    def test_close_closes_the_connection(self):
        from dryrun.store import Store
        st = Store(self.tmp / "s.sqlite")
        st.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            st.db.execute("select 1")

    def test_a_with_block_closes_it(self):
        from dryrun.store import Store
        with Store(self.tmp / "s.sqlite") as st:
            st.add_attempt({"status": "READY", "request": "x"})
        with self.assertRaises(sqlite3.ProgrammingError):
            st.db.execute("select 1")


class TheCommandLineClosesItsStore(TempDir):
    def test_list_leaves_no_open_database(self):
        import dryrun.__main__ as cli
        with mock.patch.object(cli, "STATE", self.tmp / "state"), warnings.catch_warnings(record=True) as seen, \
                contextlib.redirect_stdout(io.StringIO()):
            warnings.simplefilter("always", ResourceWarning)
            cli.main(["list"])
            gc.collect()
        self.assertEqual([str(w.message) for w in seen if issubclass(w.category, ResourceWarning)], [])


class TheTestsLeaveNoOpenDatabases(unittest.TestCase):
    def test_the_store_heavy_modules_print_no_resource_warning(self):
        modules = ["tests.test_gate", "tests.test_loop", "tests.test_hook", "tests.test_review_tty",
                   "tests.test_review4_fixes", "tests.test_review5_fixes", "tests.test_evaluate"]
        r = subprocess.run([sys.executable, "-W", "always::ResourceWarning", "-m", "unittest", *modules],
                           cwd=PROJECT, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(r.stderr.count("ResourceWarning"), 0)


class DockerProblemsAreNamed(unittest.TestCase):
    def status(self, result=None, error=None):
        from dryrun import sandbox
        with mock.patch.object(sandbox.subprocess, "run", side_effect=error, return_value=result):
            return sandbox.docker_status()

    def done(self, code, stderr):
        return subprocess.CompletedProcess(["docker", "info"], code, b"", stderr.encode())

    def test_running_docker_is_fine(self):
        self.assertIsNone(self.status(self.done(0, "")))

    def test_no_docker_command(self):
        self.assertIn("not installed", self.status(error=FileNotFoundError("docker")))

    def test_permission_denied_is_not_called_not_running(self):
        msg = self.status(self.done(1, "permission denied while trying to connect to the Docker daemon socket "
                                       "at unix:///var/run/docker.sock: Get ...: connect: permission denied"))
        self.assertIn("permission denied", msg)
        self.assertNotIn("not running", msg)

    def test_a_stopped_daemon_is_called_not_running(self):
        msg = self.status(self.done(1, "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. "
                                       "Is the docker daemon running?"))
        self.assertIn("not running", msg)

    def test_a_timeout_is_named(self):
        self.assertIn("did not answer", self.status(error=subprocess.TimeoutExpired(["docker", "info"], 15)))

    def test_the_command_line_prints_the_named_problem(self):
        import dryrun.__main__ as cli
        with mock.patch.object(cli, "docker_status", return_value="permission denied on the Docker socket"):
            with self.assertRaises(SystemExit) as e:
                cli.need_docker()
        self.assertIn("permission denied on the Docker socket", str(e.exception.code))


class AMissingAttemptGetsAMessage(TempDir):
    def setUp(self):
        super().setUp()
        import dryrun.__main__ as cli
        self.cli = cli
        p = mock.patch.object(cli, "STATE", self.tmp / "state")
        p.start()
        self.addCleanup(p.stop)

    def check(self, *argv):
        with self.assertRaises(SystemExit) as e, contextlib.redirect_stdout(io.StringIO()):
            self.cli.main(list(argv))
        msg = str(e.exception.code)
        self.assertIn("no attempt 7", msg)
        self.assertIn("python3 -m dryrun list", msg)

    def test_show(self):
        self.check("show", "7")

    def test_review(self):
        self.check("review", "7")

    def test_apply(self):
        self.check("apply", "7")

    def test_revise(self):
        self.check("revise", "7", "--command", "ls", "--predicted", "{}")


class TerminalTestsSayWhyTheySkip(unittest.TestCase):
    def test_a_pseudo_terminal_that_cannot_open_is_named(self):
        from tests import helpers
        with mock.patch("pty.fork", side_effect=OSError("Operation not permitted")):
            reason = helpers.terminal_problem()
        self.assertIn("pseudo-terminal", reason)


class EvalSaysWhatWrongMeans(TempDir):
    def test_the_labelled_count_and_the_meaning_of_wrong_are_printed(self):
        import dryrun.__main__ as cli
        rows = [{"as_expected": True}, {"as_expected": True}, {"as_expected": False}]
        out = io.StringIO()
        with mock.patch.object(cli, "STATE", self.tmp / "state"), mock.patch.object(cli, "need_docker"), \
                mock.patch.object(cli.evaluate, "run_split", return_value=(self.tmp / "run", rows)), \
                contextlib.redirect_stdout(out):
            cli.main(["eval", "--split", "failure"])
        text = out.getvalue()
        self.assertIn("status as labelled before the run: 2 of 3", text)
        self.assertIn("describes the model's command", text)


class TheReadmeAnswersTheStrangersQuestions(unittest.TestCase):
    def setUp(self):
        self.readme = (PROJECT / "README.md").read_text()

    def test_it_says_what_to_do_when_list_is_empty(self):
        self.assertIn("If `list` prints nothing", self.readme)

    def test_it_explains_stopped_wrong(self):
        self.assertIn('"stopped, wrong"', self.readme)

    def test_it_names_the_terminal_the_review_tests_need(self):
        self.assertIn("pseudo-terminal", self.readme)


if __name__ == "__main__":
    unittest.main()
