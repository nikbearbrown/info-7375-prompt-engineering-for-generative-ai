"""The constants gap, found in yellow-v2-2 (2026-12-18), written before the fix.

A limit written as a top-level constant (DATE_LOWER = pd.Timestamp("2025-01-01"), then pa.Check.ge(DATE_LOWER)) was
not read by the headroom and date rule, the gate's warnings, or the citation check: they read only what is written
inside the check. CONTRACT.md section 12 says code examines every limit on a column except those inside custom checks,
so a constant is read as if its value were written in the check.
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from datasentry import cite, gate, limits  # noqa: E402

YELLOW_V2_2 = ROOT / "runs" / "2026-12-18_043719_yellow-v2-2" / "round1" / "checks.py"


def dev():
    t = pd.date_range("2026-09-01 00:15", "2026-09-30 23:56", periods=50)
    return pd.DataFrame({"tpep_pickup_datetime": t, "tpep_dropoff_datetime": t + pd.Timedelta(minutes=12),
                         "passenger_count": [0, 6] * 25, "trip_distance": [0.0, 46.47] * 25,
                         "fare_amount": [0.0, 300.0] * 25})


def checks(head, pickup="pa.Check.notnull()", passengers="pa.Check.ge(0)", distance="pa.Check.ge(0.0)"):
    return f'''import pandas as pd
import pandera.pandas as pa
{head}
schema = pa.DataFrameSchema({{
    # pick-up time present and plausible
    "tpep_pickup_datetime": pa.Column("datetime64[us]", checks=[{pickup}]),
    # passengers within what a taxi carries
    "passenger_count": pa.Column(int, checks=[{passengers}]),
    # distances within what a trip covers
    "trip_distance": pa.Column(float, checks=[{distance}]),
}})
'''


def kinds(found):
    return sorted((p["kind"], p["column"]) for p in found)


class TestTheRuleReadsConstants(unittest.TestCase):
    def test_a_distance_limit_in_a_constant_without_headroom_is_refused(self):
        code = checks("DISTANCE_MAX = 50.0", distance="pa.Check.le(DISTANCE_MAX)")
        self.assertEqual(kinds(limits.violations(code, dev())), [("headroom", "trip_distance")])

    def test_a_date_limit_in_a_constant_inside_the_year_is_refused(self):
        code = checks('DATE_UPPER = pd.Timestamp("2027-06-01")', pickup="pa.Check.le(DATE_UPPER)")
        self.assertEqual(kinds(limits.violations(code, dev())), [("date window", "tpep_pickup_datetime")])

    def test_a_list_of_allowed_values_in_a_constant_counts(self):
        code = checks("ALLOWED = [0, 1, 2, 3, 4, 5, 6]", passengers="pa.Check.isin(ALLOWED)")
        self.assertEqual(kinds(limits.violations(code, dev())), [("headroom", "passenger_count")])

    def test_constants_that_comply_are_allowed(self):
        code = checks('DATE_UPPER = pd.Timestamp("2028-01-01")\nDISTANCE_MAX = 100.0',
                      pickup="pa.Check.le(DATE_UPPER)", distance="pa.Check.le(DISTANCE_MAX)")
        self.assertEqual(limits.violations(code, dev()), [])

    def test_yellow_v2_2s_date_constants_are_now_seen_and_comply(self):
        code = YELLOW_V2_2.read_text()
        df = pd.read_parquet(ROOT / "data" / "v2" / "clean.parquet") if (ROOT / "data" / "v2" / "clean.parquet").exists() \
            else dev()
        self.assertEqual(limits.violations(code, df), [])
        dated = [w for w in gate.fit_warnings(code, df) if w["kind"] == "date window"]
        self.assertEqual(sorted(w["column"] for w in dated), ["tpep_dropoff_datetime", "tpep_dropoff_datetime",
                                                               "tpep_pickup_datetime", "tpep_pickup_datetime"])


class TestTheCitationCheckReadsConstants(unittest.TestCase):
    def test_a_number_in_a_constant_is_listed_as_untraced(self):
        code = checks("DISTANCE_MAX = 100.0", distance="pa.Check.le(DISTANCE_MAX)")
        found = [u["value"] for u in cite.check(code, [], {}, [])["untraced"]]
        self.assertIn(100.0, found)

    def test_yellow_v2_2_has_five_untraced_thresholds_counting_its_dates(self):
        found = [u["value"] for u in cite.check(YELLOW_V2_2.read_text(), [], {}, [])["untraced"]]
        for v in ("2025-01-01", "2027-12-31", 9, 100, 600):
            self.assertIn(v, found)


if __name__ == "__main__":
    unittest.main()
