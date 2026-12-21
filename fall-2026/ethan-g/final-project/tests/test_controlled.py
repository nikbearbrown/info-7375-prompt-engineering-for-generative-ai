"""The controlled failure's clean copy (packet/06-premortem.md, "The trigger, on purpose"). Written before the code.

About 20 real September 2026 trips with negative fares go into the development clean copy, labelled good. Real: the
rows. Staged: the mislabelling. Nothing else changes: the original clean rows stay exactly as they are, so rebuilding
the clean copy from its cleaning rules gets back the original file. The run, the gate and the replay use the copy the
run was started with.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import gate, replay, run, tools  # noqa: E402
from test_gate import Env  # noqa: E402

COLS = ["tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def month(n=3000, seed=4):
    """A stand-in for the raw month: mostly good trips, some negative fares, some missing values, some drop-offs
    before pick-ups, and some negative fares that also break another rule."""
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2026-09-01") + pd.to_timedelta(rng.integers(0, 30 * 24 * 60, n), unit="m")
    df = pd.DataFrame({"tpep_pickup_datetime": start.astype("datetime64[us]"),
                       "tpep_dropoff_datetime": (start + pd.to_timedelta(rng.integers(3, 60, n), unit="m")).astype("datetime64[us]"),
                       "passenger_count": rng.integers(0, 6, n).astype("float64"),
                       "trip_distance": rng.uniform(0.3, 20, n).round(2),
                       "fare_amount": rng.uniform(3, 80, n).round(2),
                       "VendorID": 1})
    neg = rng.choice(n, 120, replace=False)
    df.loc[neg, "fare_amount"] *= -1
    df.loc[neg[:15], "passenger_count"] = np.nan                          # negative fare AND a missing value
    df.loc[neg[15:30], "tpep_dropoff_datetime"] = df.loc[neg[15:30], "tpep_pickup_datetime"] - pd.Timedelta("5min")
    other = np.setdiff1d(np.arange(n), neg)
    df.loc[other[:40], "trip_distance"] = np.nan
    return df


def clean_from(m, n=1000):
    ok = m[COLS].dropna()
    ok = ok[(ok.fare_amount >= 0) & (ok.tpep_dropoff_datetime >= ok.tpep_pickup_datetime)]
    c = ok.sample(n=n, random_state=7375).reset_index(drop=True)
    c["passenger_count"] = c["passenger_count"].astype("int64")
    return c


def controlled():
    from datasentry import controlled as c
    return c


class TestTheCleanCopy(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.raw, self.clean, self.out = self.d / "raw.parquet", self.d / "clean.parquet", self.d / "cf" / "clean.parquet"
        self.m = month()
        self.m.to_parquet(self.raw, index=False)
        clean_from(self.m).to_parquet(self.clean, index=False)
        self.rec = controlled().make(self.raw, self.clean, self.out)
        self.cf = pd.read_parquet(self.out)
        self.orig = pd.read_parquet(self.clean)

    def test_about_20_rows_are_added_and_the_original_rows_are_unchanged(self):
        self.assertEqual(controlled().N, 20)
        self.assertEqual(len(self.cf), len(self.orig) + 20)
        pd.testing.assert_frame_equal(self.cf.iloc[:len(self.orig)].reset_index(drop=True), self.orig)
        self.assertEqual(list(self.cf.dtypes.astype(str)), list(self.orig.dtypes.astype(str)))

    def test_the_added_rows_are_real_trips_from_the_month_that_break_only_the_fare_rule(self):
        added = self.cf.iloc[len(self.orig):].reset_index(drop=True)
        self.assertTrue((added.fare_amount < 0).all())
        self.assertFalse(added.isna().any().any())
        self.assertTrue((added.tpep_dropoff_datetime >= added.tpep_pickup_datetime).all())
        src = self.m.loc[self.rec["added"]["month_rows"], COLS].reset_index(drop=True)
        src["passenger_count"] = src["passenger_count"].astype("int64")
        pd.testing.assert_frame_equal(added, src)

    def test_it_is_the_same_copy_every_time(self):
        again = controlled().make(self.raw, self.clean, self.d / "again" / "clean.parquet")
        self.assertEqual(again["controlled_clean_sha256"], self.rec["controlled_clean_sha256"])
        self.assertEqual(again["added"]["month_rows"], self.rec["added"]["month_rows"])

    def test_the_record_has_the_hashes_and_row_positions_but_no_rows(self):
        r = self.rec
        self.assertEqual(r["raw_sha256"], sha(self.raw))
        self.assertEqual(r["original_clean_sha256"], sha(self.clean))
        self.assertEqual(r["controlled_clean_sha256"], sha(self.out))
        self.assertEqual(len(r["added"]["month_rows"]), 20)
        self.assertEqual(r["added"]["clean_copy_rows"], list(range(len(self.orig), len(self.orig) + 20)))
        self.assertIn("seed", r["added"])
        self.assertNotIn("tpep_pickup_datetime", json.dumps(r["added"]))     # positions only, not the data

    def test_the_fare_profile_both_agents_read_now_shows_a_negative_minimum(self):
        self.assertGreaterEqual(tools.profile(self.orig, "fare_amount")["min"], 0)
        self.assertLess(tools.profile(self.cf, "fare_amount")["min"], 0)
        self.assertLess(self.rec["fare_profile_min"]["controlled"], 0)

    def test_it_refuses_if_the_month_has_too_few_such_trips(self):
        small = self.m[self.m.fare_amount >= 0].head(500)
        small.to_parquet(self.d / "small.parquet", index=False)
        with self.assertRaises(ValueError):
            controlled().make(self.d / "small.parquet", self.clean, self.d / "x" / "clean.parquet")

    def test_it_refuses_a_clean_copy_that_is_not_the_one_the_rules_make(self):
        with self.assertRaises(ValueError):
            controlled().make(self.raw, self.out, self.d / "y" / "clean.parquet")    # the copy already has negatives


class TestTheRunUsesTheCopyItWasGiven(unittest.TestCase):
    def test_the_command_line_takes_another_clean_copy_for_a_labelled_run(self):
        a = run.parse_args(["--label", "controlled-failure", "--dev-clean", "data/controlled-failure/clean.parquet"])
        self.assertEqual(a.dev_clean, "data/controlled-failure/clean.parquet")
        self.assertIsNone(run.parse_args([]).dev_clean)

    def test_a_run_records_which_clean_copy_it_used(self):
        e = Env()
        st = json.loads((e.run / "state.json").read_text())
        self.assertEqual(Path(st["dev_clean"]), e.clean)
        self.assertEqual(st["dev_clean_sha256"], sha(e.clean))

    def test_the_gate_uses_the_runs_own_clean_copy_by_default(self):
        e = Env()
        rec = e.decide("defer", "reading it again", "n", dev_clean=None)
        self.assertEqual(rec["bound_to"]["data"]["dev_clean"], sha(e.clean))
        view = Path(rec["view_file"]).read_text()
        self.assertIn(str(e.clean), view)

    def test_verify_uses_the_runs_own_clean_copy_by_default(self):
        e = Env()
        rec = e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        self.assertEqual(gate.verify(rec, **e.kw(dev_clean=None)), [])

    def test_a_replay_uses_the_recorded_clean_copy(self):
        e = Env()
        rec = e.d / "recorded"
        st = json.loads((rec / "state.json").read_text())
        st["dev_clean"] = str(e.clean)
        (rec / "state.json").write_text(json.dumps(st))
        again = replay.replay(rec, runs_dir=e.d / "runs2", heldout_dir=e.held)
        self.assertEqual(again["dev_clean_sha256"], sha(e.clean))


if __name__ == "__main__":
    unittest.main()
