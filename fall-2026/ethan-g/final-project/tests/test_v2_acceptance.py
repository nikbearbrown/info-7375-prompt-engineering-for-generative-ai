"""Version 2 acceptance tests for the headroom and date rule, written by Claude on 2026-12-18 from Ethan's decision
(packet/version-2-decisions.md, section 2, "Against version 1"), before datasentry/limits.py was built.

limits.violations(code, dev_clean) returns the problems in a checks file: [] means the checks are allowed. Each problem
has a "kind" ("headroom" or "date window") and a "column", one per rule.
- headroom: an upper limit on a column, including the largest value in a list of allowed values, less than 25% above
  the largest value in the development clean copy;
- date window: a date limit less than 365 days before the earliest date, or less than 365 days after the latest date,
  in the development clean copy.
The version 1 cases use version 1's own development copies, the data each run was made on.
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from datasentry import limits  # noqa: E402  (built after these tests)

YELLOW_DEV = ROOT / "data" / "clean.parquet"            # version 1's yellow development copy
GREEN_DEV = ROOT / "data" / "green" / "clean.parquet"   # version 1's green development copy


def final_checks(run, rnd):
    return (ROOT / "runs" / run / f"round{rnd}" / "checks.py").read_text()


def kinds(found):
    return sorted((p["kind"], p["column"]) for p in found)


def checks(pickup="pa.Check.notnull()", passengers="pa.Check.ge(0)"):
    return f'''import pandas as pd
import pandera.pandas as pa
schema = pa.DataFrameSchema({{
    # pick-up time present and plausible
    "tpep_pickup_datetime": pa.Column("datetime64[us]", checks=[{pickup}]),
    # passengers within what a taxi carries
    "passenger_count": pa.Column(int, checks=[{passengers}]),
}})
'''


class AgainstVersion1(unittest.TestCase):
    def setUp(self):
        if not (YELLOW_DEV.exists() and GREEN_DEV.exists()):
            self.skipTest("the development copies are not on this machine (run get_data.py and get_green.py)")
        self.yellow = pd.read_parquet(YELLOW_DEV)
        self.green = pd.read_parquet(GREEN_DEV)

    def test_1_the_approved_rerun_passes(self):
        found = limits.violations(final_checks("2026-12-17_202751_controlled-failure-rerun", 1), self.yellow)
        self.assertEqual(found, [])

    def test_2_final_3_passes(self):
        self.assertEqual(limits.violations(final_checks("2026-12-17_214842_final-3", 1), self.yellow), [])

    def test_3_final_2_fails_every_limit_and_its_dates(self):
        found = limits.violations(final_checks("2026-12-17_214710_final-2", 1), self.yellow)
        self.assertEqual(kinds(found), [("date window", "tpep_dropoff_datetime"), ("date window", "tpep_pickup_datetime"),
                                        ("headroom", "fare_amount"), ("headroom", "passenger_count"),
                                        ("headroom", "trip_distance")])

    def test_4_green_is_refused(self):
        found = limits.violations(final_checks("2026-12-17_224210_green", 2), self.green)
        self.assertEqual(kinds(found), [("date window", "lpep_dropoff_datetime"), ("date window", "lpep_pickup_datetime"),
                                        ("headroom", "passenger_count")])

    def test_5_a_wide_date_window_is_allowed(self):
        code = checks(pickup='pa.Check.ge(pd.Timestamp("2025-01-01")), pa.Check.le(pd.Timestamp("2028-01-01"))')
        self.assertEqual(limits.violations(code, self.yellow), [])          # 608 days before, 457 days after

    def test_6_a_window_ending_under_a_year_after_is_refused(self):
        code = checks(pickup='pa.Check.le(pd.Timestamp("2027-06-01"))')     # 243 days after the latest drop-off
        self.assertEqual(kinds(limits.violations(code, self.yellow)), [("date window", "tpep_pickup_datetime")])

    def test_7_a_list_of_allowed_values_is_an_upper_limit(self):
        code = checks(passengers="pa.Check.isin([0, 1, 2, 3, 4, 5, 6])")    # 6 is below 6 x 1.25 = 7.5
        self.assertEqual(kinds(limits.violations(code, self.yellow)), [("headroom", "passenger_count")])

    def test_8_a_list_with_headroom_is_allowed(self):
        code = checks(passengers="pa.Check.isin([0, 1, 2, 3, 4, 5, 6, 7, 8])")   # 8 is at least 7.5
        self.assertEqual(limits.violations(code, self.yellow), [])


if __name__ == "__main__":
    unittest.main()
