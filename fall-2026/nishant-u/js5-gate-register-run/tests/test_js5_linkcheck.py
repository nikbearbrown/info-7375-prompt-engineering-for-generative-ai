"""The packet link checker (agent5/linkcheck.py), decided 2026-12-12: "a link is a claim; open each target".

check(folder, root) reads every *.md in `folder` (except LINK-CHECK.md, its own output) and returns one row
per Markdown link [text](target), skipping links inside code fences and inline code. Each row is
{"source": "<file>:<line>", "target", "ok": bool, "why"}. A link is ok only if:
  - it is relative (http, https and mailto links are "external: not opened", not ok);
  - its target resolves inside `root` and is an existing file;
  - a "#L12" or "#L12-L20" fragment names lines that exist;
  - any other fragment on a .md target is the GitHub slug of a heading in that file
    (lowercase; drop characters other than letters, digits, spaces, "-" and "_"; spaces -> "-";
    a repeated slug gets "-1", "-2", ...);
  - every quoted part of the link text ("..." or “...”, e.g. 'DOC: "the words"') appears in the linked section (heading
    to the next heading of the same or higher level), the linked lines, or, with no fragment, the file.
    Whitespace runs, "**" and backticks are ignored on both sides.
Every test builds its own temporary folder; nothing touches the network.
"""
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.js5_helpers import mod


def lc():
    return mod("linkcheck")


class Folder(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="js5-links-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "packet").mkdir()
        (self.root / "DOC.md").write_text(
            "# DOC — Agent 5 (x)\n\nintro\n\n## Results (written after the run)\n\nThe gate **refused** the\n"
            "batch with `fingerprint`.\n\n### Detail\n\ndetail words\n\n## Other\n\nother words\n\n## Other\n\nsecond\n",
            encoding="utf-8")
        (self.root / "data.json").write_text('{\n  "skipped": 7\n}\n', encoding="utf-8")

    def rows(self, text):
        (self.root / "packet" / "p.md").write_text(text, encoding="utf-8")
        return lc().check(self.root / "packet", self.root)

    def one(self, text):
        rows = self.rows(text)
        self.assertEqual(len(rows), 1, rows)
        return rows[0]


class Targets(Folder):
    def test_an_existing_file_is_ok(self):
        r = self.one("See [doc](../DOC.md).\n")
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["source"], "p.md:1")

    def test_a_missing_file_is_broken(self):
        r = self.one("See [x](../NOPE.md).\n")
        self.assertFalse(r["ok"])
        self.assertIn("missing", r["why"])

    def test_a_target_outside_the_root_is_broken(self):
        r = self.one("See [x](../../outside.md).\n")
        self.assertFalse(r["ok"])
        self.assertIn("outside", r["why"])

    def test_an_external_link_is_not_opened_and_not_ok(self):
        r = self.one("See [x](https://example.com/a).\n")
        self.assertFalse(r["ok"])
        self.assertIn("external", r["why"])

    def test_links_in_code_are_ignored(self):
        rows = self.rows("```text\n[x](../NOPE.md)\n```\nand `[y](../NOPE.md)` here\n")
        self.assertEqual(rows, [])

    def test_the_checkers_own_output_file_is_not_read(self):
        (self.root / "packet" / "LINK-CHECK.md").write_text("[x](../NOPE.md)\n", encoding="utf-8")
        self.assertEqual(self.rows("no links\n"), [])


class Anchors(Folder):
    def test_a_heading_slug_is_ok(self):
        self.assertTrue(self.one("[r](../DOC.md#results-written-after-the-run)\n")["ok"])

    def test_an_em_dash_heading_slug(self):
        self.assertTrue(self.one("[d](../DOC.md#doc--agent-5-x)\n")["ok"])

    def test_a_repeated_heading_gets_a_suffix(self):
        self.assertTrue(self.one("[o](../DOC.md#other-1)\n")["ok"])
        self.assertFalse(self.one("[o](../DOC.md#other-2)\n")["ok"])

    def test_an_unknown_anchor_is_broken(self):
        r = self.one("[r](../DOC.md#results)\n")
        self.assertFalse(r["ok"])
        self.assertIn("heading", r["why"])

    def test_line_anchors_must_exist(self):
        self.assertTrue(self.one("[j](../data.json#L2)\n")["ok"])
        self.assertTrue(self.one("[j](../data.json#L1-L3)\n")["ok"])
        r = self.one("[j](../data.json#L9)\n")
        self.assertFalse(r["ok"])
        self.assertIn("line", r["why"])


class QuotedText(Folder):
    def test_quoted_text_in_the_section_is_ok_ignoring_bold_code_and_spacing(self):
        r = self.one('[“The gate refused the batch with fingerprint”](../DOC.md#results-written-after-the-run)\n')
        self.assertTrue(r["ok"], r)

    def test_a_subsection_is_part_of_its_section(self):
        self.assertTrue(self.one('["detail words"](../DOC.md#results-written-after-the-run)\n')["ok"])

    def test_quoted_text_only_outside_the_section_is_broken(self):
        r = self.one('["other words"](../DOC.md#results-written-after-the-run)\n')
        self.assertFalse(r["ok"])
        self.assertIn("text", r["why"])

    def test_quoted_text_on_the_linked_line(self):
        self.assertTrue(self.one('["skipped"](../data.json#L2)\n')["ok"])
        self.assertFalse(self.one('["skipped"](../data.json#L1)\n')["ok"])

    def test_quoted_text_anywhere_in_a_file_without_fragment(self):
        self.assertTrue(self.one('["second"](../DOC.md)\n')["ok"])
        self.assertFalse(self.one('["not in the file"](../DOC.md)\n')["ok"])


class QuotedPartOfALabel(Folder):
    """Added 2026-12-12 while writing the packet: its links read 'DOC: "words"', not '"words"'."""

    def test_a_quoted_part_after_a_prefix_is_checked(self):
        self.assertTrue(self.one('[DOC: "detail words"](../DOC.md#results-written-after-the-run)\n')["ok"])
        r = self.one('[DOC: "other words"](../DOC.md#results-written-after-the-run)\n')
        self.assertFalse(r["ok"])
        self.assertIn("text", r["why"])

    def test_every_quoted_part_must_be_there(self):
        self.assertFalse(self.one('[DOC: "detail words" and "missing words"](../DOC.md)\n')["ok"])
        self.assertTrue(self.one('[DOC: “detail words” and “second”](../DOC.md)\n')["ok"])

    def test_a_label_without_quotes_checks_no_text(self):
        r = self.one("[DOC: Results](../DOC.md#results-written-after-the-run)\n")
        self.assertTrue(r["ok"])
        self.assertNotIn("quoted", r["why"])


class Report(Folder):
    def test_render_counts_ok_and_broken(self):
        rows = self.rows("[a](../DOC.md) and [b](../NOPE.md)\n")
        text = lc().render(rows)
        self.assertIn("2 links", text)
        self.assertIn("1 ok", text)
        self.assertIn("1 broken", text)
        self.assertIn("../NOPE.md", text)

    def test_main_exits_nonzero_on_a_broken_link(self):
        (self.root / "packet" / "p.md").write_text("[b](../NOPE.md)\n", encoding="utf-8")
        self.assertEqual(lc().main([str(self.root / "packet"), "--root", str(self.root)]), 1)
        (self.root / "packet" / "p.md").write_text("[a](../DOC.md)\n", encoding="utf-8")
        self.assertEqual(lc().main([str(self.root / "packet"), "--root", str(self.root)]), 0)
