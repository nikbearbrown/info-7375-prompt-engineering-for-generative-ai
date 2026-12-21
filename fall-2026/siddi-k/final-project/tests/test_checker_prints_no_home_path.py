"""Privacy (review finding 14 is documentation only; this is a related fix found by Claude on 2026-12-20, see
evidence 32): the independent checker printed its default file paths as absolute paths, which contain the account
name. Its output is shown in the demo and saved as evidence, so it now prints paths inside the project folder
relative to it. Written before the fix.  Run: python -m unittest discover -s tests -v"""
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "check"))
import fingerprint_check as fc  # noqa: E402


class TheCheckerPrintsNoHomeFolder(unittest.TestCase):
    def test_default_paths_are_printed_relative_to_the_project(self):
        out = io.StringIO()
        out.reconfigure = lambda **kw: None
        with redirect_stdout(out):
            fc.main(["runs/2026-12-20T02-52-00Z/js5/proposal.json"])
        text = out.getvalue()
        for spelling in (str(Path.home()), Path.home().as_posix(), str(PROJECT), PROJECT.as_posix()):
            self.assertNotIn(spelling, text)
        self.assertIn("evidence/approvals/approvals.jsonl", text)
        self.assertIn("config/allowed_signers", text)


if __name__ == "__main__":
    unittest.main()
