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
