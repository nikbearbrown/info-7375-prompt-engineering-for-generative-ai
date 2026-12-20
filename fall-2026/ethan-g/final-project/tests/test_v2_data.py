"""Version 2 data (packet/version-2-decisions.md: the cleaning rules and section 1). Written before
datasentry/cleaning.py and build_v2.py.

The cleaning rules: version 1's three (no missing value in the five columns, fare_amount >= 0, drop-off at or after
pick-up), then pick-up outside the file's month, trips longer than 24 hours, trips over 200 miles, average speed over
100 mph (only when the duration is above zero), and exact duplicate rows on the five columns (the first is kept).
Kept as good: zero distance, zero passengers, trips under a minute, zero fares, and zero duration with a distance.
The rules run on the whole month; the 10,000-row sample (seed 7375) is drawn afterwards.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build_v2  # noqa: E402
from datasentry import cleaning  # noqa: E402

P, D = "tpep_pickup_datetime", "tpep_dropoff_datetime"
T = pd.Timestamp


def month():
    """One row per rule, in June 2026 (the indexes are the row numbers used below)."""
    rows = [
        (T("2026-06-10 10:00"), T("2026-06-10 10:20"), 1.0, 3.0, 15.0),     # 0 good
        (T("2026-06-10 10:00"), T("2026-06-10 10:20"), 1.0, 3.0, 15.0),     # 1 a copy of 0: removed, 0 kept
        (T("2026-05-31 23:50"), T("2026-06-01 00:10"), 1.0, 3.0, 15.0),     # 2 pick-up in May: removed
        (T("2026-06-11 00:00"), T("2026-06-12 00:01"), 1.0, 10.0, 90.0),    # 3 24 h 1 min: removed
        (T("2026-06-11 01:00"), T("2026-06-12 01:00"), 1.0, 10.0, 90.0),    # 4 exactly 24 h: kept
        (T("2026-06-12 10:00"), T("2026-06-12 14:00"), 1.0, 200.5, 400.0),  # 5 200.5 miles: removed
        (T("2026-06-12 11:00"), T("2026-06-12 15:00"), 1.0, 200.0, 400.0),  # 6 exactly 200 miles: kept
        (T("2026-06-13 10:00"), T("2026-06-13 10:30"), 1.0, 60.0, 150.0),   # 7 120 mph: removed
        (T("2026-06-13 11:00"), T("2026-06-13 11:30"), 1.0, 50.0, 150.0),   # 8 exactly 100 mph: kept
        (T("2026-06-14 10:00"), T("2026-06-14 10:00"), 1.0, 2.0, 10.0),     # 9 zero duration, a distance: kept
        (T("2026-06-14 11:00"), T("2026-06-14 11:05"), 1.0, 0.0, 3.0),      # 10 zero distance: kept
        (T("2026-06-14 12:00"), T("2026-06-14 12:20"), 0.0, 3.0, 15.0),     # 11 zero passengers: kept
        (T("2026-06-14 13:00"), T("2026-06-14 13:20"), 1.0, 3.0, 0.0),      # 12 zero fare: kept
        (T("2026-06-14 14:00"), T("2026-06-14 14:20"), 1.0, 3.0, -5.0),     # 13 negative fare: removed (version 1)
        (T("2026-06-14 15:00"), T("2026-06-14 14:50"), 1.0, 3.0, 15.0),     # 14 drop-off first: removed (version 1)
        (T("2026-06-14 16:00"), T("2026-06-14 16:20"), np.nan, 3.0, 15.0),  # 15 missing: removed (version 1)
    ]
    df = pd.DataFrame(rows, columns=[P, D, "passenger_count", "trip_distance", "fare_amount"])
    return df.astype({P: "datetime64[us]", D: "datetime64[us]"})


class TestTheCleaningRules(unittest.TestCase):
    def test_each_rule_removes_its_row_and_the_boundaries_and_judgment_calls_are_kept(self):
        clean, removed = cleaning.clean_v2(month(), P, D, "2026-06")
        self.assertEqual(sorted(clean.index), [0, 4, 6, 8, 9, 10, 11, 12])
        self.assertEqual(removed, {"a missing value": 1, "fare_amount below 0": 1, "drop-off before pick-up": 1,
                                   "pick-up outside the file's month": 1, "longer than 24 hours": 1,
                                   "over 200 miles": 1, "over 100 mph (duration above zero)": 1,
                                   "exact duplicate rows (copies after the first)": 1})

    def test_the_month_comes_from_the_file_not_the_data(self):
        df = month()
        clean, _ = cleaning.clean_v2(df, P, D, "2026-05")
        self.assertEqual(list(clean.index), [2])               # only the May pick-up belongs to a May file

    def test_the_sample_is_drawn_after_the_rules_with_seed_7375(self):
        df = pd.concat([month()] * 1, ignore_index=True)
        clean, _ = cleaning.clean_v2(df, P, D, "2026-06")
        s = cleaning.sample(clean, n=5)
        self.assertEqual(len(s), 5)
        self.assertEqual(list(s.index), list(range(5)))
        self.assertEqual(s["passenger_count"].dtype, "int64")
        pd.testing.assert_frame_equal(s, cleaning.sample(clean, n=5))   # the same every time
        self.assertEqual(cleaning.SEED, 7375)


def fake_month(path, period, prefix, rows=400, seed=0):
    rng = np.random.default_rng(seed)
    start = T(f"{period}-01")
    pick = start + pd.to_timedelta(rng.integers(0, 27 * 24 * 60, rows), unit="m")
    df = pd.DataFrame({f"{prefix}_pickup_datetime": pick,
                       f"{prefix}_dropoff_datetime": pick + pd.to_timedelta(rng.integers(3, 60, rows), unit="m"),
                       "passenger_count": rng.integers(0, 5, rows).astype(float),
                       "trip_distance": rng.uniform(0.1, 20, rows).round(2),
                       "fare_amount": rng.uniform(3, 80, rows).round(2)})
    df.loc[0, "trip_distance"] = 900.0                       # impossible: removed by version 2
    df = pd.concat([df, df.iloc[[5]]], ignore_index=True)    # an exact duplicate: removed by version 2
    path.parent.mkdir(parents=True, exist_ok=True)
    df.astype({f"{prefix}_pickup_datetime": "datetime64[us]", f"{prefix}_dropoff_datetime": "datetime64[us]"}) \
        .to_parquet(path, index=False)
    return path


class TestTheBuild(unittest.TestCase):
    def test_the_three_version_2_sets_and_their_seeds(self):
        self.assertEqual([s["name"] for s in build_v2.SETS], ["yellow-2026-10-v2", "yellow-2026-06-v2",
                                                              "green-2026-10-v2"])
        self.assertEqual([s["plant_seed"] for s in build_v2.SETS], [3026, 3006, 3610])
        v1 = {s["plant_seed"] for s in json.loads((ROOT / "heldout" / "MANIFEST.json").read_text())["sets"]}
        self.assertFalse(v1 & {s["plant_seed"] for s in build_v2.SETS})   # a seed decides the answer key

    def test_a_set_is_cleaned_sampled_planted_and_hashed(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            raw = fake_month(d / "raw" / "yellow_tripdata_2026-06.parquet", "2026-06", "tpep")
            spec = {"name": "yellow-2026-06-v2", "file": raw.name, "prefix": "tpep", "period": "2026-06",
                    "plant_seed": 3006, "role": "test"}
            rec = build_v2.build_set(spec, raw, d / "out", n=100)
            out = d / "out" / "yellow-2026-06-v2"
            clean = pd.read_parquet(out / "clean.parquet")
            self.assertEqual(len(clean), 100)
            self.assertFalse(clean.duplicated().any())
            self.assertLessEqual(clean.trip_distance.max(), 200)
            self.assertEqual(rec["removed_by_cleaning_rules"]["over 200 miles"], 1)
            self.assertEqual(rec["removed_by_cleaning_rules"]["exact duplicate rows (copies after the first)"], 1)
            self.assertEqual(set(rec["sha256"]), {"raw/" + raw.name, "clean.parquet", "planted/answer_key.json",
                                                  *(f"planted/{t}.parquet" for t in build_v2.TYPES)})
            self.assertEqual(json.loads((out / "planted" / "answer_key.json").read_text())["seed"], 3006)

    def test_a_development_copy_is_cleaned_and_sampled_the_same_way(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            raw = fake_month(d / "green_tripdata_2026-09.parquet", "2026-09", "lpep")
            rec = build_v2.build_dev({"table": "green", "prefix": "lpep", "period": "2026-09"}, raw,
                                     d / "v2" / "green" / "clean.parquet", n=100)
            clean = pd.read_parquet(d / "v2" / "green" / "clean.parquet")
            self.assertEqual(len(clean), 100)
            self.assertEqual(rec["sample_seed"], 7375)
            self.assertIn("packet/version-2-decisions.md", rec["clean_rules"])

    def test_the_version_2_manifest_is_frozen_once(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "MANIFEST-v2.json"
            m.write_text("{}")
            with self.assertRaises(SystemExit):
                build_v2.main(manifest=m)


if __name__ == "__main__":
    unittest.main()
