"""tools/check_register.py, the register's machine gate (JS5 Step 2, chapter 14): it checks REGISTER.md's shape,
never its truth. Each test feeds a fixture register (GOOD, below) with one thing broken and names the problem
the checker must report, including lesson 14:47's two wrong versions of the retention check."""

import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import check_register as reg  # noqa: E402

GOOD = """\
# REGISTER.md (fixture)

## Data

What this fixture agent keeps.

| Files | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |
|---|---|---|---|---|---|---|
| `README.md`, `docs/**` | the project's own writing | public | this repo | indefinite | git rm | listed |
| `tests/fixtures/*.json` | made-up postings | synthetic | this repo | 0 | git rm | confirmed |
| `runs/**/raw.json` | board answers, fetched | public | this repo | 30 | git rm, then history rewritten | exercised |

| Place | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |
|---|---|---|---|---|---|---|
| the fixture laptop | a copy of the queue | synthetic | ~/fixture | 7 | rm -r | verified |

## Owners and pause

Fixture owner: one person, who pauses the agent by not running it.

## Never-list

Fixture: the agent never applies.

## People: consent and contest

Fixture: nobody else's data.

## Deferral

Fixture: a case the agent defers.
"""
FILES = ["README.md", "docs/a.md", "docs/deep/b.md", "tests/fixtures/one.json", "runs/2026-12-07T00/raw.json"]
HEADER = "| Files | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |"


def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def problems(text, files=FILES):
    return reg.check(text, files)["problems"]


class TheFixture(unittest.TestCase):
    def test_the_fixture_register_is_ready_for_review_and_says_it_is_not_an_approval(self):
        report = reg.check(GOOD, FILES)
        self.assertEqual((report["problems"], report["notes"], report["personal"], report["status"]),
                         ([], [], [], "ready-for-review"))
        self.assertEqual((report["files_rows"], report["places_rows"], report["files"]), (3, 1, 5))
        self.assertEqual(reg.report_lines("REGISTER.md", report)[-1],
                         "status: ready-for-review (the register's shape only: this is not an approval)")


class Retention(unittest.TestCase):
    """Lesson 14:47: true read as one day and 0 days read as missing are the two wrong versions."""

    def test_14_47_first_wrong_version_true_is_not_one_day(self):
        self.assertEqual(problems(swap(GOOD, "| 30 |", "| true |")),
                         ["line 11: Kept (days) 'true': true or false is not a number of days"])
        self.assertEqual(reg.kept_problem(True), "true or false is not a number of days")
        self.assertEqual(reg.kept_problem(False), "true or false is not a number of days")

    def test_14_47_second_wrong_version_zero_days_is_a_retention_not_a_missing_value(self):
        self.assertIn("| 0 |", GOOD)
        self.assertEqual(problems(GOOD), [])
        self.assertIsNone(reg.kept_problem(0))
        self.assertIsNone(reg.kept_problem(reg.scalar("0")))

    def test_only_a_whole_number_of_days_or_the_bare_word_indefinite_passes(self):
        passes = {"365": None, "0": None, "indefinite": None}
        refused = {"": "missing", "null": "missing", "-1": "a negative number of days",
                   "1.5": "not a whole number of days, nor the word indefinite",
                   "1e3": "not a whole number of days, nor the word indefinite",
                   "NaN": "not a whole number of days, nor the word indefinite",
                   "30 days": "not a whole number of days, nor the word indefinite",
                   "Indefinite": "not a whole number of days, nor the word indefinite",
                   '"indefinite"': "not a whole number of days, nor the word indefinite",
                   "[30]": "not a whole number of days, nor the word indefinite"}
        for cell, why in {**passes, **refused}.items():
            with self.subTest(cell=cell):
                self.assertEqual(reg.kept_problem(reg.scalar(cell)), why)

    def test_a_retention_problem_names_the_line_and_the_cell(self):
        self.assertEqual(problems(swap(GOOD, "| 7 |", "| -7 |")),
                         ["line 15: Kept (days) '-7': a negative number of days"])


class LabelsVerbsAndFilledCells(unittest.TestCase):
    def test_a_label_must_be_exactly_one_of_the_three(self):
        for label in ("Synthetic", "private", "PERSONAL", "public, personal"):
            with self.subTest(label=label):
                self.assertEqual(problems(swap(GOOD, "| synthetic | ~/fixture |", f"| {label} | ~/fixture |")),
                                 [f"line 15: label {label!r} is not exactly one of public, synthetic, personal"])

    def test_a_personal_row_is_routed_to_review_and_is_not_a_problem(self):
        text = swap(GOOD, "| synthetic | ~/fixture |", "| personal | ~/fixture |")
        report = reg.check(text, FILES)
        self.assertEqual((report["problems"], report["personal"], report["status"]),
                         ([], [{"line": 15, "what": "the fixture laptop"}], "review-required"))
        lines = reg.report_lines("REGISTER.md", report)
        self.assertIn("routed to review, as lesson 14 routes personal data (1):", lines)
        self.assertIn("  line 15: the fixture laptop", lines)

    def test_placeholders_count_as_missing_but_unknown_is_allowed(self):
        for value in ("", "-", "\u2013", "\u2014", "TBD", "todo", "?", "N/A"):
            with self.subTest(value=value):
                self.assertEqual(problems(swap(GOOD, "| rm -r |", f"| {value} |")),
                                 ["line 15: Deleted how is missing"])
        self.assertEqual(problems(swap(GOOD, "| rm -r |", "| unknown |")), [])
        self.assertEqual(problems(swap(GOOD, "| the fixture laptop |", "| TBD |")), ["line 15: Place is missing"])
        self.assertEqual(problems(swap(GOOD, "| ~/fixture |", "| ? |")), ["line 15: Where stored is missing"])
        self.assertEqual(problems(swap(GOOD, "| a copy of the queue |", "| - |")), ["line 15: What it is is missing"])

    def test_the_verb_is_one_of_chapter_14s_four_rungs(self):
        for verb in reg.VERBS:
            with self.subTest(verb=verb):
                self.assertEqual(problems(swap(GOOD, "| verified |", f"| {verb} |")), [])
        self.assertEqual(problems(swap(GOOD, "| verified |", "| checked |")),
                         ["line 15: verb 'checked' is not one of listed, confirmed, exercised, verified"])

    def test_a_row_with_the_wrong_number_of_cells_is_named(self):
        found = problems(swap(GOOD, "| git rm, then history rewritten | exercised |", "| exercised |"))
        self.assertEqual(found, ["line 11: 6 cells, not 7", "not in the register: runs/2026-12-07T00/raw.json"])


class Sections(unittest.TestCase):
    def test_a_missing_section_is_named(self):
        text = swap(GOOD, "## People: consent and contest\n\nFixture: nobody else's data.\n\n", "")
        self.assertEqual(problems(text), ["no '## People' section"])

    def test_two_sections_with_the_same_first_word_are_named(self):
        found = problems(GOOD + "\n## Owners, again\n\nmore\n")
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith("two '## Owners' sections (lines 17 and "), found)

    def test_a_section_with_only_a_sub_heading_is_empty(self):
        text = swap(GOOD, "Fixture: a case the agent defers.\n", "### to be written\n")
        self.assertEqual(problems(text), ["the '## Deferral' section (line 29) is empty"])

    def test_a_section_with_only_fenced_code_has_content(self):
        text = swap(GOOD, "Fixture: a case the agent defers.\n", "```\n# an example, not a heading\n```\n")
        self.assertEqual(problems(text), [])

    def test_headings_and_tables_inside_fenced_code_are_examples_not_parts(self):
        example = ("```text\n~~~\n## Owners\n" + HEADER + "\n|---|---|---|---|---|---|---|\n"
                   "| `nothing/**` | example | Secret | x | true | - | maybe |\n```\n")
        text = swap(GOOD, "What this fixture agent keeps.\n", "What this fixture agent keeps.\n\n" + example)
        report = reg.check(text, FILES)
        self.assertEqual((report["problems"], report["notes"], report["files_rows"]), ([], [], 3))

    def test_no_data_section_or_no_files_table_cannot_be_read(self):
        with self.assertRaises(reg.Unreadable):
            reg.check(GOOD.replace("## Data", "## Facts"), FILES)
        with self.assertRaises(reg.Unreadable):
            reg.check(GOOD.replace(HEADER, HEADER.replace("| Files |", "| File |")), FILES)

    def test_no_table_of_places_is_a_problem(self):
        places = ("| Place | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |\n"
                  "|---|---|---|---|---|---|---|\n"
                  "| the fixture laptop | a copy of the queue | synthetic | ~/fixture | 7 | rm -r | verified |\n")
        self.assertEqual(problems(swap(GOOD, places, "")),
                         ["no table of places outside this repo, with the header "
                          "| Place | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |"])

    def test_the_line_under_a_header_may_use_single_dashes_and_colons_or_be_left_out(self):
        first = HEADER + "\n|---|---|---|---|---|---|---|\n"
        self.assertEqual(problems(swap(GOOD, first, HEADER + "\n|-|:-|-:|:-:|---|-|-|\n")), [])
        self.assertEqual(problems(swap(GOOD, first, HEADER + "\n")), [])


class TrackedFiles(unittest.TestCase):
    def test_a_tracked_file_in_no_row_is_a_problem(self):
        self.assertEqual(problems(GOOD, FILES + ["notes.txt"]), ["not in the register: notes.txt"])

    def test_a_tracked_file_in_two_rows_is_a_problem(self):
        row = "| `docs/a.md` | the same file again | public | this repo | indefinite | git rm | listed |\n"
        text = swap(GOOD, "| exercised |\n", "| exercised |\n" + row)
        self.assertEqual(problems(text), ["in more than one row (lines 9, 12): docs/a.md"])

    def test_a_pattern_that_matches_no_tracked_file_yet_is_only_a_note(self):
        report = reg.check(GOOD, FILES[:-1])
        self.assertEqual((report["problems"], report["notes"]),
                         ([], ["line 11: `runs/**/raw.json` matches no tracked file yet"]))

    def test_the_files_cell_holds_only_patterns_in_backticks(self):
        found = problems(swap(GOOD, "| `README.md`, `docs/**` |", "| README.md, `docs/**` |"))
        self.assertEqual(found, ["line 9: the Files cell must hold only patterns in backticks, separated by commas",
                                 "not in the register: README.md"])

    def test_a_refused_pattern_is_named_and_its_files_stay_unmatched(self):
        found = problems(swap(GOOD, "`docs/**`", "`docs/[ab].md`"))
        self.assertEqual(found, ["line 9: pattern `docs/[ab].md`: [ ] and { } are not pattern characters here",
                                 "not in the register: docs/a.md", "not in the register: docs/deep/b.md"])

    def test_long_lists_are_cut_after_forty_with_a_count(self):
        report = reg.check(GOOD, FILES + [f"extra-{n:02}.txt" for n in range(45)])
        lines = reg.report_lines("REGISTER.md", report)
        self.assertIn("problems (45):", lines)
        self.assertIn("  and 5 more", lines)


class Patterns(unittest.TestCase):
    def matches(self, pattern, path):
        return reg.glob_regex(pattern).match(path) is not None

    def test_double_star_as_a_whole_part_matches_any_number_of_folders(self):
        self.assertTrue(self.matches("**", "a/b/c.txt"))
        self.assertTrue(self.matches("docs/**", "docs/x.md"))
        self.assertTrue(self.matches("docs/**", "docs/x/y.md"))
        self.assertFalse(self.matches("docs/**", "docs"))
        self.assertTrue(self.matches("**/x.md", "x.md"))
        self.assertTrue(self.matches("**/x.md", "a/b/x.md"))
        self.assertTrue(self.matches("a/**/b.md", "a/b.md"))
        self.assertTrue(self.matches("a/**/b.md", "a/x/y/b.md"))
        self.assertFalse(self.matches("a/**/b.md", "ab.md"))

    def test_star_and_question_mark_stay_inside_one_name_and_match_whole_paths(self):
        self.assertTrue(self.matches("*.md", "a.md"))
        self.assertTrue(self.matches("*", ".gitignore"))
        self.assertFalse(self.matches("*.md", "docs/a.md"))
        self.assertFalse(self.matches("*.md", "a.md.bak"))
        self.assertTrue(self.matches("queue.v?.json", "queue.v1.json"))
        self.assertFalse(self.matches("queue.v?.json", "queue.v10.json"))
        self.assertFalse(self.matches("queue.v?.json", "queue.v/.json"))
        self.assertTrue(self.matches("a+b (1).md", "a+b (1).md"))
        self.assertFalse(self.matches("a.md", "aXmd"))

    def test_patterns_the_checker_cannot_read_exactly_are_refused(self):
        for pattern in ("", "/a", "a/", "a//b", "a\\b", "a**", "**a", "a/***", "[ab].md", "{a,b}.md"):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                reg.glob_regex(pattern)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.files = self.root / "files.txt"
        self.files.write_text("\n".join(FILES) + "\n", encoding="utf-8")

    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = reg.main([str(arg) for arg in argv])
        return code, out.getvalue()

    def register(self, text, folder=None):
        path = (folder or self.root) / "REGISTER.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_exit_0_when_there_are_no_problems_1_when_there_are(self):
        code, out = self.run_main(self.register(GOOD), "--files-from", self.files)
        self.assertEqual(code, 0, out)
        self.assertTrue(out.rstrip().endswith("status: ready-for-review (the register's shape only: "
                                              "this is not an approval)"), out)
        code, out = self.run_main(self.register(swap(GOOD, "| 30 |", "| true |")), "--files-from", self.files)
        self.assertEqual(code, 1, out)
        self.assertIn("line 11: Kept (days) 'true': true or false is not a number of days", out)

    def test_exit_0_with_a_personal_row_because_it_is_routed_to_review(self):
        text = swap(GOOD, "| synthetic | ~/fixture |", "| personal | ~/fixture |")
        code, out = self.run_main(self.register(text), "--files-from", self.files)
        self.assertEqual(code, 0, out)
        self.assertIn("status: review-required", out)

    def test_exit_2_when_the_register_cannot_be_read(self):
        code, out = self.run_main(self.root / "missing.md", "--files-from", self.files)
        self.assertEqual(code, 2)
        self.assertTrue(out.startswith("the register cannot be read: cannot read the register"), out)
        latin = self.root / "latin.md"
        latin.write_bytes(GOOD.replace("fixture agent", "fixture café agent").encode("latin-1"))
        code, out = self.run_main(latin, "--files-from", self.files)
        self.assertEqual((code, "is not UTF-8" in out), (2, True), out)
        code, out = self.run_main(self.register(GOOD.replace("## Data", "## Facts")), "--files-from", self.files)
        self.assertEqual(code, 2, out)

    @unittest.skipIf(shutil.which("git") is None, "git is not installed")
    def test_without_a_list_it_reads_the_tracked_files_of_the_work_tree_whose_top_holds_the_register(self):
        text = swap(GOOD, "`README.md`, `docs/**`", "`README.md`, `REGISTER.md`, `docs/**`")
        register = self.register(text)
        for name in FILES:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text("fixture\n", encoding="utf-8")
        (self.root / "untracked.txt").write_text("not added, so not checked\n", encoding="utf-8")
        git = ["git", "-c", "core.hooksPath=/dev/null"]
        subprocess.run(git + ["init", "-q"], cwd=self.root, check=True)
        subprocess.run(git + ["add", "-f", "--", "REGISTER.md", *FILES], cwd=self.root, check=True)
        code, out = self.run_main(register)
        self.assertEqual(code, 0, out)
        self.assertIn("; 6 tracked files", out)
        nested = self.register(text, self.root / "sub")
        code, out = self.run_main(nested)
        self.assertEqual(code, 2, out)
        self.assertIn("is not the top of its git work tree", out)


if __name__ == "__main__":
    unittest.main()
