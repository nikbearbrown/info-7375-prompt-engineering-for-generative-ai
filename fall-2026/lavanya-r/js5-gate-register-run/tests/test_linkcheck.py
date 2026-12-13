"""agent/linkcheck.py on temp-dir fixtures only (no real packet)."""

import contextlib
import io
import os
import pathlib
import tempfile
import unittest

from agent import linkcheck as lc


class LinkCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = pathlib.Path(self.tmp.name)
        self.packet = self.base / "packet"
        self.packet.mkdir()
        (self.base / "GATE.md").write_text(
            "# GATE — Job-Search Agent 2\n\n## 1. Exits\n\n## 5. Permission §5\n"
            "\n## Notes\n\n## Notes\n\n```\n## Not a heading\n```\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text, name="01-brief.md"):
        p = self.packet / name
        p.write_text(text)
        return p

    def results(self):
        return {(r[3]): (r[4], r[5]) for r in lc.check_dir(self.packet)}

    def test_ok_file_and_anchor(self):
        self.write("[exits](../GATE.md#1-exits)\n")
        self.assertEqual(self.results()["../GATE.md#1-exits"][0], "OK")

    def test_missing_file(self):
        self.write("[x](../NOPE.md)\n")
        self.assertEqual(self.results()["../NOPE.md"],
                         ("BROKEN", "file not found"))

    def test_bad_anchor(self):
        self.write("[x](../GATE.md#2-budgets)\n")
        self.assertEqual(self.results()["../GATE.md#2-budgets"][0], "BROKEN")

    def test_em_dash_and_section_sign(self):
        self.write("[a](../GATE.md#gate--job-search-agent-2) "
                   "[b](../GATE.md#5-permission-5)\n")
        r = self.results()
        self.assertEqual(r["../GATE.md#gate--job-search-agent-2"][0], "OK")
        self.assertEqual(r["../GATE.md#5-permission-5"][0], "OK")

    def test_duplicate_headings_get_suffix(self):
        self.write("[a](../GATE.md#notes) [b](../GATE.md#notes-1) "
                   "[c](../GATE.md#notes-2)\n")
        r = self.results()
        self.assertEqual(r["../GATE.md#notes"][0], "OK")
        self.assertEqual(r["../GATE.md#notes-1"][0], "OK")
        self.assertEqual(r["../GATE.md#notes-2"][0], "BROKEN")

    def test_heading_inside_code_fence_ignored(self):
        self.write("[x](../GATE.md#not-a-heading)\n")
        self.assertEqual(self.results()["../GATE.md#not-a-heading"][0],
                         "BROKEN")

    def test_external_not_checked(self):
        self.write("[v](https://youtu.be/8Ut0Cdl6vMw) [m](mailto:a@b.c)\n")
        r = self.results()
        self.assertEqual(r["https://youtu.be/8Ut0Cdl6vMw"][0], "EXTERNAL")
        self.assertEqual(r["mailto:a@b.c"][0], "EXTERNAL")

    def test_links_in_code_ignored(self):
        self.write("`[x](../NOPE.md)`\n```\n[y](../NOPE2.md)\n```\n")
        self.assertEqual(self.results(), {})

    def test_same_file_anchor(self):
        self.write("# Brief\n\n[self](#brief) [bad](#nothing)\n")
        r = self.results()
        self.assertEqual(r["#brief"][0], "OK")
        self.assertEqual(r["#nothing"][0], "BROKEN")

    @unittest.skipUnless(hasattr(os, "symlink"), "no symlinks")
    def test_symlinks_refused(self):
        os.symlink(self.base / "GATE.md", self.packet / "link-target.md")
        self.write("[x](link-target.md)\n")
        rows = lc.check_dir(self.packet)
        statuses = {(r[0], r[3]): r[4] for r in rows}
        self.assertEqual(statuses[("01-brief.md", "link-target.md")], "BROKEN")
        self.assertEqual(statuses[("link-target.md", "")], "BROKEN")

    def test_main_writes_report_and_exit_code(self):
        self.write("[ok](../GATE.md) [bad](../NOPE.md)\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(lc.main(["--dir", str(self.packet)]), 1)
        report = (self.packet / "LINKCHECK.md").read_text()
        self.assertIn("Broken: 1", report)
        (self.packet / "01-brief.md").write_text("[ok](../GATE.md)\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(lc.main(["--dir", str(self.packet)]), 0)

    def test_slug_rules(self):
        self.assertEqual(lc.slug("2. Budgets & `limits`"), "2-budgets--limits")
        self.assertEqual(lc.slug("Not_checked [x](y.md)"), "not_checked-x")


if __name__ == "__main__":
    unittest.main()
