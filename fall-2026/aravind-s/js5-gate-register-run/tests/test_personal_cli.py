"""PERSONAL.md, Commands: `python3 -m job_agent private ...`, offline. Everything here is CONSTRUCTED."""

import io
import json
import shutil
import tempfile
import unittest
import uuid
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from job_agent import __main__ as cli

from .personal_helpers import PROFILE, make_xlsx
from .test_personal_applications import ROWS
from .test_personal_boards import RANKED


def call(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as stop:  # argparse
            code = stop.code
    return code, out.getvalue(), err.getvalue()


class PrivateCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dir = self.tmp / "private"

    def test_every_action_needs_the_private_folder(self):
        for action in ("init", "check", "run", "digest"):
            with self.subTest(action=action):
                code, _, err = call("private", action)
                self.assertEqual(code, 2)
                self.assertIn("--private-dir", err)

    def test_the_folder_must_be_outside_the_repo(self):
        code, _, err = call("private", "check", "--private-dir", str(Path(cli.REPO) / "state"))
        self.assertEqual(code, 3)
        self.assertIn("inside this repo", err)

    def test_set_up_import_and_check_without_the_network(self):
        code, out, _ = call("private", "init", "--private-dir", str(self.dir))
        self.assertEqual(code, 0)
        self.assertTrue((self.dir / "runs").is_dir() and (self.dir / "README.txt").is_file())
        (self.dir / "profile.json").write_text(json.dumps(PROFILE), encoding="utf-8")
        ranked = self.tmp / "ranked.md"
        ranked.write_text(RANKED, encoding="utf-8")
        code, out, _ = call("private", "build-boards", "--private-dir", str(self.dir), "--ranked", str(ranked))
        self.assertEqual(code, 0)
        self.assertIn("drafted 3 boards (1 ashby, 1 greenhouse, 1 lever)", out)
        self.assertIn("2 names set aside", out)
        code, _, err = call("private", "check", "--private-dir", str(self.dir))
        self.assertEqual(code, 3)
        self.assertIn("no approval yet", err)
        code, _, err = call("private", "run", "--private-dir", str(self.dir))  # refused before any request
        self.assertEqual(code, 3)
        code, out, _ = call("private", "approve-boards", "--private-dir", str(self.dir), "--by", "test",
                            "--words", "yes, these boards")
        self.assertEqual(code, 0)
        self.assertIn("approved 3 boards", out)
        # Links made at run time: the check's leak scan would rightly flag a link that a repo file also holds.
        links = {"D2": f"https://jobs.ashbyhq.com/example/{uuid.uuid4()}",
                 "D3": f"https://job-boards.greenhouse.io/otherlabs/jobs/{uuid.uuid4().int % 10**10}",
                 "D5": f"https://careers.example.com/jobs/listing?gh_jid={uuid.uuid4().int % 10**9}"}
        tracker = make_xlsx(self.tmp / "tracker.xlsx", ROWS, links)
        code, out, _ = call("private", "import-applications", "--private-dir", str(self.dir), "--tracker",
                            str(tracker))
        self.assertEqual(code, 0)
        self.assertIn("imported 3 applications (2 with a date) from 4 rows", out)
        code, out, err = call("private", "check", "--private-dir", str(self.dir))
        self.assertEqual(code, 0, err)
        self.assertIn("boards.json: 3 boards, approved on", out)
        self.assertIn("privacy: no file in the repo holds", out)
        code, _, err = call("private", "digest", "--private-dir", str(self.dir))
        self.assertEqual(code, 2)
        self.assertIn("no private run has written a digest yet", err)

    def test_raising_a_budget_is_refused(self):
        call("private", "init", "--private-dir", str(self.dir))
        code, _, err = call("private", "run", "--private-dir", str(self.dir), "--max-boards", "999")
        self.assertEqual(code, 3)
        self.assertIn("would raise the budget", err)


if __name__ == "__main__":
    unittest.main()
