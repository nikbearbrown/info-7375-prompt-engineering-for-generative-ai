"""The exam: the defect library, the plan check and planting from a plan (CONTRACT.md sections 4-6), and the scorer that
marks checks against the answer key alone. Written before datasentry/exam.py and datasentry/score.py.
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
from datasentry import exam  # noqa: E402


def table(n=200, seed=1):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2026-09-01") + pd.to_timedelta(rng.integers(0, 30 * 24 * 60, n), unit="m")
    return pd.DataFrame({
        "tpep_pickup_datetime": start,
        "tpep_dropoff_datetime": start + pd.to_timedelta(rng.integers(3, 60, n), unit="m"),
        "passenger_count": rng.integers(1, 5, n).astype("int64"),
        "trip_distance": rng.uniform(0.3, 20, n).round(2),
        "fare_amount": rng.uniform(3, 80, n).round(2),
    })


SPEC = {c: {"meaning": "m", "invalid": "i", "reason": "r"} for c in table().columns}
P, D = "tpep_pickup_datetime", "tpep_dropoff_datetime"


def full_plan():
    """The full baseline: every fitting column of every baseline type planted (15 plantings)."""
    pl = []
    for c in ["passenger_count", "trip_distance", "fare_amount"]:
        pl.append({"op": "negative_value", "columns": [c], "reason": "cannot be negative"})
    pl.append({"op": "order_violation", "columns": [P, D], "reason": "drop-off follows pick-up"})
    for c in table().columns:
        pl.append({"op": "missing_value", "columns": [c], "reason": "required"})
    pl.append({"op": "duplicate_rows", "columns": [], "reason": "each trip once"})
    for c in table().columns:
        pl.append({"op": "wrong_type", "columns": [c], "reason": "typed column"})
    return {"spec": SPEC, "plantings": pl, "not_applicable": []}


class TestLibrary(unittest.TestCase):
    def test_six_operations_and_five_baseline(self):
        self.assertEqual(set(exam.LIBRARY), {"negative_value", "order_violation", "missing_value", "duplicate_rows",
                                             "wrong_type", "out_of_range"})
        self.assertEqual(set(exam.BASELINE), {"negative_value", "order_violation", "missing_value", "duplicate_rows",
                                              "wrong_type"})

    def test_column_kinds_come_from_the_table(self):
        k = exam.column_kinds(table())
        self.assertEqual(k[P], "datetime")
        self.assertEqual(k["fare_amount"], "numeric")
        self.assertEqual(k["passenger_count"], "numeric")

    def test_fitting_units(self):
        u = exam.fitting_units(exam.column_kinds(table()))
        self.assertEqual(len(u["negative_value"]), 3)
        self.assertEqual(len(u["missing_value"]), 5)
        self.assertEqual(len(u["wrong_type"]), 5)
        self.assertEqual(len(u["order_violation"]), 1)
        self.assertEqual(u["duplicate_rows"], [()])


class TestPlanCheck(unittest.TestCase):
    def check(self, plan):
        return exam.check_plan(plan, exam.column_kinds(table()))

    def test_the_full_baseline_passes(self):
        self.assertEqual(self.check(full_plan()), [])

    def test_unknown_column_refused(self):
        p = full_plan(); p["plantings"].append({"op": "out_of_range", "columns": ["tip_amount"], "reason": "x"})
        self.assertTrue(any("does not exist" in r for r in self.check(p)))

    def test_operation_outside_the_library_refused(self):
        p = full_plan(); p["plantings"].append({"op": "swap_columns", "columns": ["fare_amount"], "reason": "x"})
        self.assertTrue(any("not in the library" in r for r in self.check(p)))

    def test_wrong_column_type_refused(self):
        p = full_plan(); p["plantings"].append({"op": "out_of_range", "columns": [P], "reason": "x"})
        self.assertTrue(any("wrong type" in r for r in self.check(p)))

    def test_order_violation_needs_two_datetime_columns(self):
        p = full_plan(); p["plantings"].append({"op": "order_violation", "columns": [P, "fare_amount"], "reason": "x"})
        self.assertTrue(any("wrong type" in r for r in self.check(p)))

    def test_a_fitting_column_left_out_silently_refused(self):
        p = full_plan()
        p["plantings"] = [x for x in p["plantings"] if not (x["op"] == "negative_value" and x["columns"] == ["trip_distance"])]
        self.assertTrue(any("neither planted nor marked" in r for r in self.check(p)))

    def test_not_applicable_with_a_reason_is_accepted(self):
        p = full_plan()
        p["plantings"] = [x for x in p["plantings"] if not (x["op"] == "negative_value" and x["columns"] == ["fare_amount"])]
        p["not_applicable"].append({"op": "negative_value", "columns": ["fare_amount"],
                                    "reason": "negative values are legitimate here because refunds are recorded"})
        self.assertEqual(self.check(p), [])

    def test_not_applicable_without_a_reason_refused(self):
        p = full_plan()
        p["plantings"] = [x for x in p["plantings"] if not (x["op"] == "negative_value" and x["columns"] == ["fare_amount"])]
        p["not_applicable"].append({"op": "negative_value", "columns": ["fare_amount"], "reason": "  "})
        self.assertTrue(any("no reason" in r for r in self.check(p)))

    def test_planting_without_a_reason_refused(self):
        p = full_plan(); p["plantings"][0]["reason"] = ""
        self.assertTrue(any("no reason" in r for r in self.check(p)))

    def test_planted_and_not_applicable_at_once_refused(self):
        p = full_plan()
        p["not_applicable"].append({"op": "negative_value", "columns": ["fare_amount"], "reason": "x"})
        self.assertTrue(any("both planted and marked" in r for r in self.check(p)))

    def test_dropping_one_baseline_type_entirely_is_allowed_only_with_every_unit_not_applicable(self):
        p = full_plan()
        p["plantings"] = [x for x in p["plantings"] if x["op"] != "duplicate_rows"]
        p["not_applicable"].append({"op": "duplicate_rows", "columns": [], "reason": "repeats are legitimate because x"})
        self.assertEqual(self.check(p), [])

    def test_dropping_two_baseline_types_refused(self):
        p = full_plan()
        p["plantings"] = [x for x in p["plantings"] if x["op"] not in ("duplicate_rows", "order_violation")]
        p["not_applicable"] += [{"op": "duplicate_rows", "columns": [], "reason": "x"},
                                {"op": "order_violation", "columns": [P, D], "reason": "x"}]
        self.assertTrue(any("more than one baseline type" in r for r in self.check(p)))

    def test_thresholds_more_than_20_copies_refused(self):
        p = full_plan()
        for c in ["passenger_count", "trip_distance", "fare_amount"]:
            for _ in range(2):
                p["plantings"].append({"op": "out_of_range", "columns": [c], "reason": "x"})
        self.assertEqual(len(p["plantings"]), 21)
        self.assertTrue(any("at most 20" in r for r in self.check(p)))

    def test_thresholds_too_few_columns_or_types_refused(self):
        p = {"spec": SPEC, "plantings": [{"op": "duplicate_rows", "columns": [], "reason": "x"},
                                         {"op": "negative_value", "columns": ["fare_amount"], "reason": "x"}],
             "not_applicable": []}
        refusals = self.check(p)
        self.assertTrue(any("at least 3 distinct columns" in r for r in refusals))
        self.assertTrue(any("at least 4 operation types" in r for r in refusals))

    def test_the_spec_must_read_every_column_with_a_reason(self):
        p = full_plan(); p["spec"] = {k: v for k, v in SPEC.items() if k != "fare_amount"}
        self.assertTrue(any("spec" in r and "fare_amount" in r for r in self.check(p)))

    def test_a_malformed_plan_is_refused_not_crashed(self):
        self.assertTrue(exam.check_plan({"plantings": "nope"}, exam.column_kinds(table())))
        self.assertTrue(exam.check_plan(None, exam.column_kinds(table())))


class TestPlanting(unittest.TestCase):
    def test_one_copy_per_planting_25_rows_and_an_exact_key(self):
        df = table()
        with tempfile.TemporaryDirectory() as d:
            key = exam.plant(df, full_plan(), seed=7, out=Path(d))
            self.assertEqual(len(key["plantings"]), 15)
            for k in key["plantings"]:
                copy = pd.read_parquet(Path(d) / k["file"])
                if k["op"] == "duplicate_rows":
                    self.assertEqual(len(copy), len(df) + 25)
                    self.assertTrue((copy.loc[k["copies"]].values == df.loc[k["originals"]].values).all())
                elif k["op"] == "wrong_type":
                    self.assertEqual(k["rows"], "whole column")
                    self.assertEqual(str(copy[k["columns"][0]].dtype), "object")
                else:
                    self.assertEqual(len(k["rows"]), 25)
                    changed = set(np.where((copy != df).any(axis=1) | copy.isna().any(axis=1))[0])
                    self.assertEqual(changed, set(k["rows"]))
            self.assertTrue((Path(d) / "answer_key.json").exists())

    def test_each_operation_breaks_what_it_says(self):
        df = table()
        with tempfile.TemporaryDirectory() as d:
            plan = {"spec": SPEC, "not_applicable": [], "plantings": [
                {"op": "negative_value", "columns": ["fare_amount"], "reason": "x"},
                {"op": "order_violation", "columns": [P, D], "reason": "x"},
                {"op": "missing_value", "columns": ["trip_distance"], "reason": "x"},
                {"op": "out_of_range", "columns": ["trip_distance"], "reason": "x"}]}
            key = {k["op"]: k for k in exam.plant(df, plan, seed=3, out=Path(d))["plantings"]}
            neg = pd.read_parquet(Path(d) / key["negative_value"]["file"])
            self.assertTrue((neg.loc[key["negative_value"]["rows"], "fare_amount"] < 0).all())
            order = pd.read_parquet(Path(d) / key["order_violation"]["file"])
            r = key["order_violation"]["rows"]
            self.assertTrue((order.loc[r, D] < order.loc[r, P]).all())
            miss = pd.read_parquet(Path(d) / key["missing_value"]["file"])
            self.assertTrue(miss.loc[key["missing_value"]["rows"], "trip_distance"].isna().all())
            far = pd.read_parquet(Path(d) / key["out_of_range"]["file"])
            self.assertTrue((far.loc[key["out_of_range"]["rows"], "trip_distance"] > 100 * df["trip_distance"].abs().max()).all())

    def test_planting_is_deterministic(self):
        df = table()
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            ka, kb = exam.plant(df, full_plan(), 11, Path(a)), exam.plant(df, full_plan(), 11, Path(b))
            self.assertEqual(json.dumps(ka["plantings"]), json.dumps(kb["plantings"]))

    def test_a_refused_plan_plants_nothing(self):
        p = full_plan(); p["plantings"][0]["reason"] = ""
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(exam.PlanRefused):
                exam.plant(table(), p, 1, Path(d))
            self.assertEqual(list(Path(d).iterdir()), [])


class TestOldKeys(unittest.TestCase):
    def test_a_plant_five_key_reads_as_five_plantings_without_touching_the_files(self):
        old = {"seed": 1026, "per_type": 25, "key": {
            "negative_fare": list(range(25)), "dropoff_before_pickup": list(range(25, 50)),
            "missing_value": list(range(50, 75)), "duplicate_rows": {"copies": list(range(200, 225)),
                                                                     "originals": list(range(75, 100))},
            "wrong_type": {"column": "fare_amount", "rows": "whole column"}}}
        new = exam.key_from_plant_five(old, pickup=P, dropoff=D)
        by = {k["op"]: k for k in new["plantings"]}
        self.assertEqual(by["negative_value"]["columns"], ["fare_amount"])
        self.assertEqual(by["negative_value"]["file"], "negative_fare.parquet")
        self.assertEqual(by["order_violation"]["columns"], [P, D])
        self.assertEqual(by["missing_value"]["columns"], ["trip_distance"])
        self.assertEqual(by["wrong_type"]["file"], "wrong_type.parquet")
        self.assertEqual(len(new["plantings"]), 5)


class TestScorer(unittest.TestCase):
    CHECKS = '''import pandera.pandas as pa
schema = pa.DataFrameSchema(
    {
        "tpep_pickup_datetime": pa.Column("datetime64[us]", nullable=False),
        "tpep_dropoff_datetime": pa.Column("datetime64[us]", nullable=False),
        "passenger_count": pa.Column(int, pa.Check.ge(0), nullable=False),
        "trip_distance": pa.Column(float, pa.Check.ge(0), nullable=False),
        "fare_amount": pa.Column(float, pa.Check.ge(0), nullable=False),
    },
    checks=[pa.Check(lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"])],
    unique=["tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"],
)
'''

    def test_the_scorer_reads_only_the_key_and_marks_each_planting(self):
        from datasentry import score
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            df.to_parquet(d / "clean.parquet", index=False)
            plan = {"spec": SPEC, "not_applicable": [], "plantings": [
                {"op": "negative_value", "columns": ["fare_amount"], "reason": "x"},
                {"op": "order_violation", "columns": [P, D], "reason": "x"},
                {"op": "missing_value", "columns": ["trip_distance"], "reason": "x"},
                {"op": "duplicate_rows", "columns": [], "reason": "x"},
                {"op": "wrong_type", "columns": ["fare_amount"], "reason": "x"},
                {"op": "out_of_range", "columns": ["trip_distance"], "reason": "x"}]}
            exam.plant(df, plan, 5, d / "planted")
            (d / "checks.py").write_text(self.CHECKS)
            res = score.score(d / "checks.py", d / "clean.parquet", d / "planted")
            self.assertTrue(res["clean"]["pass"])
            v = {p["op"]: p["verdict"] for p in res["plantings"]}
            for op in ("negative_value", "order_violation", "missing_value", "duplicate_rows", "wrong_type"):
                self.assertEqual(v[op], "CAUGHT", op)
            self.assertEqual(v["out_of_range"], "MISSED")       # no upper bound in these checks
            self.assertFalse(res["all_caught"])
            self.assertNotIn("reason", json.dumps(res))          # nothing from the plan reaches the marking

    def test_a_crashing_check_is_an_error_not_a_detection(self):
        from datasentry import score
        df = table()
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            df.to_parquet(d / "clean.parquet", index=False)
            exam.plant(df, {"spec": SPEC, "not_applicable": [], "plantings": [
                {"op": "negative_value", "columns": ["fare_amount"], "reason": "x"}]}, 5, d / "planted")
            (d / "checks.py").write_text("import pandera.pandas as pa\n"
                                         "schema = pa.DataFrameSchema({'fare_amount': pa.Column(float, "
                                         "pa.Check(lambda s: s.nonexistent() > 0))})\n")
            res = score.score(d / "checks.py", d / "clean.parquet", d / "planted")
            self.assertFalse(res["clean"]["pass"])
            self.assertTrue(res["clean"]["crashed_checks"])
            self.assertNotEqual(res["plantings"][0]["verdict"], "CAUGHT")


@unittest.skipUnless((ROOT / "data" / "planted" / "25" / "answer_key.json").exists()
                     and (ROOT / "loop-runs" / "2026-11-23_182418" / "round3" / "checks.py").exists(),
                     "needs data/ (built by run_all.sh / plant_five.py)")
class TestSameVerdictsAsTheOldScorer(unittest.TestCase):
    def test_new_scorer_agrees_with_score_checks_on_a_plant_five_planting(self):
        import score_checks
        from datasentry import score
        checks = ROOT / "loop-runs" / "2026-11-23_182418" / "round3" / "checks.py"
        with tempfile.TemporaryDirectory() as d:
            score_checks.main(str(checks), "old", d, 25)
            old = json.loads((Path(d) / "old.json").read_text())
        new = score.score(checks, ROOT / "data" / "clean.parquet", ROOT / "data" / "planted" / "25")
        name = {"negative_value": "negative_fare", "order_violation": "dropoff_before_pickup"}
        for p in new["plantings"]:
            self.assertEqual(p["verdict"], old["types"][name.get(p["op"], p["op"])]["verdict"], p["op"])
        self.assertEqual(new["clean"]["flagged_rows"], old["clean"]["flagged_rows"])


if __name__ == "__main__":
    unittest.main()
