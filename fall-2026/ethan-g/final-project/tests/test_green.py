"""The green-taxi transfer test (CONTRACT.md section 16). Written before the code.

"The whole system runs once, untuned, on green. It develops on a separate green development sample, never on the
frozen October set. The green run's gate shows its development results only. After approval, its checks are scored
once on the frozen green October 2026 planting, and the result is reported as it is."

  - the green development sample: green September 2026, the five lpep columns, the same cleaning rules and sample seed
    as the frozen green October set;
  - a green run uses that sample and the green docs, and scores no held-out set before the gate;
  - its gate shows development results only, binds no held-out hashes, and asks nothing about October;
  - after approval, the existing after-approval scoring scores green October once.
"""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import exam, final, gate, replay, run  # noqa: E402
from test_exam import TestScorer, full_plan  # noqa: E402
from test_must_never import dt_table, fake_set  # noqa: E402
from test_replay import make_recorded  # noqa: E402

LPEP = ["lpep_pickup_datetime", "lpep_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"]
GREEN_CHECKS = TestScorer.CHECKS.replace("tpep_", "lpep_")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def green_df(seed=1):
    return dt_table(seed).rename(columns=lambda c: c.replace("tpep_", "lpep_"))


def green_plan():
    p = json.loads(json.dumps(full_plan()).replace("tpep_", "lpep_"))
    p["spec"] = {c: {"meaning": "m", "invalid": "i", "reason": "r"} for c in LPEP}
    return p


def green():
    import get_green as g            # data setup, like get_data.py: it downloads, so it lives outside datasentry/
    return g


def raw_month(n=3000, seed=9):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2026-09-01") + pd.to_timedelta(rng.integers(0, 30 * 24 * 60, n), unit="m")
    df = pd.DataFrame({"VendorID": 2, "lpep_pickup_datetime": start.astype("datetime64[us]"),
                       "lpep_dropoff_datetime": (start + pd.to_timedelta(rng.integers(3, 60, n), unit="m")).astype("datetime64[us]"),
                       "passenger_count": rng.integers(1, 5, n).astype("float64"),
                       "trip_distance": rng.uniform(0.3, 20, n).round(2), "fare_amount": rng.uniform(3, 80, n).round(2)})
    df.loc[:99, "fare_amount"] *= -1
    df.loc[100:199, "passenger_count"] = np.nan
    df.loc[200:249, "lpep_dropoff_datetime"] = df.loc[200:249, "lpep_pickup_datetime"] - pd.Timedelta("5min")
    return df


class TestTheGreenDevelopmentSample(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.raw = self.d / "green_tripdata_2026-09.parquet"
        raw_month().to_parquet(self.raw, index=False)
        self.rec = green().make(self.raw, self.d / "clean.parquet", n=1000)
        self.df = pd.read_parquet(self.d / "clean.parquet")

    def test_september_2026_a_month_apart_from_the_frozen_green_october(self):
        self.assertEqual(green().MONTH, "2026-09")
        self.assertIn("green_tripdata_2026-09.parquet", green().URL)

    def test_the_same_columns_cleaning_rules_and_seed_as_the_frozen_green_set(self):
        m = json.loads((ROOT / "heldout" / "MANIFEST.json").read_text())
        g = next(s for s in m["sets"] if s["name"] == "green-2026-10")
        self.assertEqual(list(self.df.columns), g["columns"])
        self.assertEqual(green().SEED, g["sample_seed"])
        self.assertEqual(green().N, g["sample_rows"])
        self.assertEqual(self.rec["clean_rules"], g["clean_rules"])
        self.assertFalse(self.df.isna().any().any())
        self.assertTrue((self.df.fare_amount >= 0).all())
        self.assertTrue((self.df.lpep_dropoff_datetime >= self.df.lpep_pickup_datetime).all())
        self.assertEqual(str(self.df.passenger_count.dtype), "int64")
        self.assertEqual(len(self.df), 1000)

    def test_it_is_the_same_sample_every_time_and_recorded_by_hash(self):
        again = green().make(self.raw, self.d / "again.parquet", n=1000)
        self.assertEqual(again["clean_sha256"], self.rec["clean_sha256"])
        self.assertEqual(self.rec["raw_sha256"], sha(self.raw))
        self.assertEqual(self.rec["clean_sha256"], sha(self.d / "clean.parquet"))
        self.assertIn("negative_fare_rows", self.rec["real_month_findings"])


class GreenEnv:
    """A green run that met the pass line, with a contract copy, an approved/ folder and a frozen green set."""

    def __init__(self):
        self.d = Path(tempfile.mkdtemp())
        self.clean = self.d / "green-clean.parquet"
        green_df().to_parquet(self.clean, index=False)
        rec = make_recorded(self.d / "recorded", green_plan(), GREEN_CHECKS)
        (rec / "state.json").write_text(json.dumps({"dev_clean_sha256": sha(self.clean), "docs_index": None,
                                                    "max_writer_rounds": 3, "ablation": False, "table": "green"}))
        self.state = replay.replay(rec, dev_clean=self.clean, runs_dir=self.d / "runs", heldout_dir=self.d / "none")
        self.run = self.d / "runs" / self.state["run_id"]
        self.contract = self.d / "CONTRACT.md"
        shutil.copyfile(ROOT / "CONTRACT.md", self.contract)
        self.approved = self.d / "approved"
        self.root = self.d / "data-heldout"
        df = green_df(seed=4)
        self.manifests = {"green-2026-10": fake_set(self.root, "green-2026-10", df)}

    def kw(self, **over):
        k = dict(dev_clean=self.clean, heldout_dir=self.d / "none", manifest=None, contract=self.contract,
                 approved_dir=self.approved)
        k.update(over)
        return k

    def decide(self, *answers):
        it = iter(answers)
        self.shown = []
        return gate.open_gate(self.run, ask=lambda prompt="": (self.shown.append(prompt), next(it))[1], is_tty=True,
                              env={}, out=lambda *a, **k: None, **self.kw())


class TestAGreenRun(unittest.TestCase):
    def test_the_command_line_has_a_green_table(self):
        a = run.parse_args(["--table", "green"])
        self.assertEqual(a.table, "green")
        self.assertEqual(run.parse_args([]).table, "yellow")
        self.assertEqual(run.TABLES["green"]["dev_clean"], ROOT / "data" / "green" / "clean.parquet")
        self.assertEqual(run.TABLES["green"]["docs_index"], ROOT / "docs_index" / "green" / "chunks.json")
        self.assertIsNone(run.TABLES["green"]["heldout_before_gate"])
        self.assertEqual(run.TABLES["yellow"]["heldout_before_gate"], "yellow-2026-10")

    def test_a_green_run_meets_the_pass_line_and_scores_no_held_out_set_before_the_gate(self):
        e = GreenEnv()
        self.assertEqual(e.state["stop_reason"], "pass line met")
        self.assertEqual(e.state["table"], "green")
        self.assertNotIn("heldout_before_gate", e.state)
        self.assertEqual(list(e.run.glob("heldout-*.json")), [])


class TestTheGreenGate(unittest.TestCase):
    def setUp(self):
        self.e = GreenEnv()

    def test_it_opens_shows_development_results_only_and_binds_no_held_out_set(self):
        rec = self.e.decide("defer", "reading it again")
        view = Path(rec["view_file"]).read_text()
        self.assertIn("Development, round 1", view)
        self.assertIn("Frozen green October 2026 is scored only after approval", view)
        self.assertNotIn("yellow October", view)
        self.assertNotIn("yellow_october", rec["bound_to"]["data"])
        self.assertIsNone(rec["yellow_october_influenced"])
        self.assertFalse([p for p in self.e.shown if "October" in p])            # no October question

    def test_an_approval_verifies_and_green_october_is_then_scored_once(self):
        rec = self.e.decide("approve", "ok", sha(self.e.run / "round1" / "checks.py")[:8])
        self.assertEqual(gate.verify(rec, **self.e.kw()), [])
        a = self.e.approved / self.e.state["run_id"] / "approval.json"
        kw = {k: v for k, v in self.e.kw().items() if k != "approved_dir"}
        res = final.score_after_approval(a, "green-2026-10", heldout_root=self.e.root, manifests=self.e.manifests,
                                         out=lambda *x, **y: None, approved_dir=self.e.approved, **kw)
        self.assertEqual(res["total"], len(green_plan()["plantings"]))      # the fake set's planting
        with self.assertRaises(final.Refused):
            final.score_after_approval(a, "green-2026-10", heldout_root=self.e.root, manifests=self.e.manifests,
                                       out=lambda *x, **y: None, approved_dir=self.e.approved, **kw)

    def test_the_green_approval_cannot_score_yellow_february(self):
        self.e.decide("approve", "ok", sha(self.e.run / "round1" / "checks.py")[:8])
        root = self.e.d / "yellow-heldout"
        m = {"yellow-2025-02": fake_set(root, "yellow-2025-02", dt_table(seed=3))}
        kw = {k: v for k, v in self.e.kw().items() if k != "approved_dir"}
        with self.assertRaises(final.Refused) as r:
            final.score_after_approval(self.e.approved / self.e.state["run_id"] / "approval.json", "yellow-2025-02",
                                       heldout_root=root, manifests=m, out=lambda *x, **y: None,
                                       approved_dir=self.e.approved, **kw)
        self.assertIn("another table", str(r.exception))


if __name__ == "__main__":
    unittest.main()
