"""The run report (step 10; CONTRACT.md section 15: never "report a number that isn't in a recorded file").
Written before datasentry/report.py.

The report is built only from recorded files: run folders, approved/, the failure-case summary and the recall results.
Every row names its source files, and every number in a row must appear in one of them. No totals or other computed
numbers. Every run folder is listed, interrupted ones too. The committed report is what the generator makes now.
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NUM = re.compile(r"\d+(?:\.\d+)?")


def report():
    from datasentry import report as r
    return r


class TestEveryNumberIsInARecordedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sections = report().build()

    def rows(self):
        for sec in self.sections:
            for row in sec["rows"]:
                yield sec, row

    def test_every_row_names_recorded_files_that_exist(self):
        for sec, row in self.rows():
            self.assertTrue(row["sources"], (sec["title"], row))
            for s in row["sources"]:
                self.assertTrue((ROOT / s).is_file(), (sec["title"], s))

    def test_every_number_in_a_row_appears_in_one_of_its_source_files(self):
        for sec, row in self.rows():
            text = "".join((ROOT / s).read_text() for s in row["sources"])
            for cell in row["cells"][1:]:                       # the first cell names the row (a run id, a case)
                for n in NUM.findall(str(cell)):
                    self.assertIn(n, text, (sec["title"], row["cells"][0], cell))

    def test_every_run_folder_is_in_the_report(self):
        listed = {row["cells"][0] for sec, row in self.rows() if sec.get("kind") == "runs"}
        folders = {d.name for d in (ROOT / "runs").iterdir() if (d / "state.json").exists()}
        self.assertEqual(listed, folders)

    def test_an_interrupted_run_is_labelled_as_interrupted(self):
        rows = {row["cells"][0]: row for sec, row in self.rows() if sec.get("kind") == "runs"}
        self.assertIn("interrupted", " ".join(map(str, rows["2026-12-17_214645_final-2"]["cells"])))
        self.assertIn("interrupted", " ".join(map(str, rows["2026-12-17_222151_green"]["cells"])))

    def test_it_has_the_sections_the_write_up_needs(self):
        titles = " | ".join(sec["title"] for sec in self.sections)
        for t in ("Live runs", "After approval", "Gate decisions", "Failure cases", "Search recall"):
            self.assertIn(t, titles)

    def test_february_and_its_diagnosis_are_reported_as_recorded(self):
        after = next(sec for sec in self.sections if sec["title"].startswith("After approval"))
        text = json.dumps(after["rows"])
        self.assertIn("1702.33", text)
        self.assertIn("yellow-2025-02", text)


class TestTheCommittedReport(unittest.TestCase):
    def test_the_committed_report_is_what_the_generator_makes_now(self):
        self.assertEqual((ROOT / "results" / "run-report.md").read_text(), report().render(report().build()))

    def test_it_says_where_its_numbers_come_from_and_that_it_has_no_totals(self):
        text = (ROOT / "results" / "run-report.md").read_text()
        self.assertIn("recorded file", text)
        self.assertIn("no totals", text.lower())
        self.assertNotIn(str(Path.home()), text)


if __name__ == "__main__":
    unittest.main()
