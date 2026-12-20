"""The writer is told the kinds of data problems to guard against: the fixed defect library, in plain words (Ethan's
decision on 2026-12-17, after the controlled-failure run). Never the plan: not which kinds were chosen, not which
columns, not how many rows, nothing marked not applicable. Written before the change.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from datasentry import exam, run  # noqa: E402

SCHEMA = {"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]",
          "passenger_count": "int64", "trip_distance": "float64", "fare_amount": "float64"}


class TestTheWriterIsToldTheCategories(unittest.TestCase):
    def setUp(self):
        self.p = run.writer_prompt(SCHEMA)

    def test_one_plain_description_for_each_operation_in_the_library(self):
        self.assertEqual(sorted(run.WRITER_CATEGORIES), sorted(exam.LIBRARY))
        for text in run.WRITER_CATEGORIES.values():
            self.assertIn(text, self.p)

    def test_the_categories_name_no_column_no_count_and_no_operation_identifier(self):
        block = "\n".join(run.WRITER_CATEGORIES.values())
        for c in SCHEMA:
            self.assertNotIn(c, block)
        for op in exam.LIBRARY:
            self.assertNotIn(op, self.p)
        self.assertIsNone(re.search(r"\d", block))

    def test_still_nothing_of_the_plan_or_the_exam(self):
        low = self.p.lower()
        for leak in ("planted", "not applicable", "not_applicable", "answer key", "exam", "plan ", "25 "):
            self.assertNotIn(leak, low)

    def test_it_says_these_are_kinds_to_guard_against_where_they_apply_not_a_list_of_tests(self):
        self.assertIn("wherever they can occur in this table", self.p)

    def test_the_ablation_writer_gets_the_same_categories(self):
        self.assertEqual(run.writer_prompt(SCHEMA), self.p)


if __name__ == "__main__":
    unittest.main()
