"""Clean-copy feedback names the column of each rule (CONTRACT.md sections 8 and 11: for each rule, how many good rows
it rejected). Two columns can carry checks with the same name, such as greater_than_or_equal_to(0), so the check's
name alone doesn't say which rule rejected the rows. Still counts only, never rows. Written before the change.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import run  # noqa: E402
from datasentry.feedback import clean_flags  # noqa: E402
from test_exam import TestScorer, table  # noqa: E402


class TestEachRuleIsNamedWithItsColumn(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        df.loc[:6, "fare_amount"] *= -1                                            # 7 negative fares, labelled good
        df.loc[10:12, "tpep_dropoff_datetime"] = df.loc[10:12, "tpep_pickup_datetime"] - pd.Timedelta("5min")   # 3 drop-offs before pick-up
        df.to_parquet(self.d / "clean.parquet", index=False)
        (self.d / "checks.py").write_text(TestScorer.CHECKS)                       # ge(0) on three columns
        self.flags = clean_flags(self.d / "checks.py", self.d / "clean.parquet")

    def test_the_fare_rule_is_named_with_its_column_and_the_others_with_the_same_name_are_not_blamed(self):
        per = {(r["column"], r["check"]): r["rows"] for r in self.flags["per_rule"]}
        self.assertEqual(per.get(("fare_amount", "greater_than_or_equal_to(0)")), 7)
        self.assertNotIn(("trip_distance", "greater_than_or_equal_to(0)"), per)
        self.assertNotIn(("passenger_count", "greater_than_or_equal_to(0)"), per)

    def test_a_whole_table_rule_is_named_as_such(self):
        whole = [r for r in self.flags["per_rule"] if r["column"] == "the whole table"]
        self.assertEqual([r["rows"] for r in whole], [3])

    def test_still_counts_only(self):
        self.assertEqual(self.flags["distinct_rows_flagged"], 10)
        for r in self.flags["per_rule"]:
            self.assertEqual(sorted(r), ["check", "column", "rows"])
            self.assertIsInstance(r["rows"], int)

    def test_the_next_rounds_prompt_names_the_column(self):
        text = run.round_prompt(2, self.flags)
        self.assertIn("- fare_amount: greater_than_or_equal_to(0): 7", text)
        self.assertIn("- the whole table: ", text)


if __name__ == "__main__":
    unittest.main()
