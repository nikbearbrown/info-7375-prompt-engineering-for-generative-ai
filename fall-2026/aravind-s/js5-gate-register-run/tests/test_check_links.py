"""tools/check_links.py catches a missing file and a missing heading, and passes a good link."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_links", REPO / "tools" / "check_links.py")
cl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cl)


class CheckLinksTests(unittest.TestCase):
    def problems(self, text: str) -> list:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "target.md").write_text("# Title\n\n## The gate, in short\n\n```\n# not a heading\n```\n")
            (root / "page.md").write_text(text)
            saved = cl.REPO
            cl.REPO = root
            try:
                return cl.check(root / "page.md")[0]
            finally:
                cl.REPO = saved

    def test_a_good_link_and_a_good_heading_pass(self):
        self.assertEqual(self.problems("[a](target.md) [b](target.md#the-gate-in-short) [c](https://example.com)"), [])

    def test_a_missing_file_fails(self):
        self.assertIn("no such file", self.problems("[a](gone.md)")[0])

    def test_a_missing_heading_fails_and_a_fenced_line_is_no_heading(self):
        self.assertIn("no heading", self.problems("[a](target.md#not-a-heading)")[0])

    def test_a_link_inside_inline_code_is_skipped(self):
        self.assertEqual(self.problems("`[a](gone.md)`"), [])


if __name__ == "__main__":
    unittest.main()


class NoGitTests(unittest.TestCase):
    def test_without_git_every_markdown_file_is_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "a.md").write_text("[b](sub/b.md)\n")
            (root / "sub").mkdir()
            (root / "sub" / "b.md").write_text("# B\n")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "c.md").write_text("[gone](nowhere.md)\n")
            saved_repo, saved_run = cl.REPO, cl.subprocess.run

            def no_git(*args, **kwargs):
                raise cl.subprocess.CalledProcessError(128, args[0])

            cl.REPO, cl.subprocess.run = root, no_git
            try:
                found = [p.relative_to(root).as_posix() for p in cl.tracked_markdown([])]
            finally:
                cl.REPO, cl.subprocess.run = saved_repo, saved_run
            self.assertEqual(found, ["a.md", "sub/b.md"])
