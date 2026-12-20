"""Spec validation, SQL compilation, the DuckDB sandbox and the permission policy (CONTRACT.md).

Written before sf/ existed. Run from final-project/:  python -m unittest discover -s tests -t .
"""

import tempfile
import unittest
from pathlib import Path

from sf import spec as SP
from sf.db import Sandbox
from sf.policy import Policy, PolicyViolation, guarded_write

ROOT = Path(__file__).resolve().parent.parent
COLS = {"fare_amount": "DOUBLE", "payment_type": "BIGINT", "store_and_fwd_flag": "VARCHAR",
        "tpep_pickup_datetime": "TIMESTAMP", "tpep_dropoff_datetime": "TIMESTAMP"}


class Spec(unittest.TestCase):
    def ok(self, s):
        return SP.validate(s, COLS)

    def bad(self, s):
        with self.assertRaises(SP.SpecError):
            SP.validate(s, COLS)

    def test_valid_specs_normalise_error_if(self):
        s = self.ok({"id": "fare_nn", "type": "not_null", "column": "fare_amount"})
        self.assertEqual(s["error_if"], 0)
        self.ok({"id": "pt", "type": "accepted_values", "column": "payment_type", "values": [0, 1, 2]})
        self.ok({"id": "flag", "type": "accepted_values", "column": "store_and_fwd_flag", "values": ["N", "Y"]})
        self.ok({"id": "t", "type": "range", "column": "tpep_pickup_datetime", "min": "2024-01-01 00:00:00"})
        self.ok({"id": "e", "type": "expression", "expr": "tpep_dropoff_datetime >= tpep_pickup_datetime"})
        self.ok({"id": "rc", "type": "row_count", "min": 4000, "max": 6000})
        self.ok({"id": "u", "type": "unique_rows"})

    def test_rejects_unknown_column_type_and_bad_id(self):
        self.bad({"id": "x", "type": "not_null", "column": "nope"})
        self.bad({"id": "x", "type": "drop_table", "column": "fare_amount"})
        self.bad({"id": "Bad Id!", "type": "not_null", "column": "fare_amount"})
        self.bad({"id": "x", "type": "range", "column": "fare_amount"})             # no min or max
        self.bad({"id": "x", "type": "not_null", "column": "fare_amount", "error_if": -1})

    def test_rejects_sql_smuggled_into_values_and_expr(self):
        self.bad({"id": "x", "type": "accepted_values", "column": "store_and_fwd_flag", "values": ["N'); drop table t; --"]})
        self.bad({"id": "x", "type": "expression", "expr": "1=1); drop table t; --"})
        self.bad({"id": "x", "type": "expression", "expr": "fare_amount > (select max(fare_amount) from t)"})
        self.bad({"id": "x", "type": "expression", "expr": "read_csv('/etc/passwd') is null"})
        self.bad({"id": "x", "type": "expression", "expr": "fare_amount > 0 -- comment"})
        self.bad({"id": "x", "type": "range", "column": "fare_amount", "min": float("nan")})
        self.bad({"id": "x", "type": "range", "column": "tpep_pickup_datetime", "min": "yesterday"})

    def test_compiled_sql_is_a_single_select(self):
        for s in [{"id": "a", "type": "not_null", "column": "fare_amount"},
                  {"id": "b", "type": "expression", "expr": "abs(fare_amount) < 1000"}]:
            sql = SP.compile_sql(self.ok(s), "t")
            self.assertTrue(sql.lower().startswith("select"))
            self.assertNotIn(";", sql)


class Sandboxed(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, Policy(ROOT, role="loop"))

    def test_counts_failing_rows(self):
        cols = self.sb.columns("dev")
        self.assertIn("fare_amount", cols)
        self.assertNotIn("_rid", cols)
        s = SP.validate({"id": "x", "type": "range", "column": "fare_amount", "min": -1e9}, cols)
        self.assertEqual(self.sb.failing(s, "dev"), 0)
        s = SP.validate({"id": "y", "type": "row_count", "min": 5000, "max": 5000}, cols)
        self.assertEqual(self.sb.failing(s, "dev"), 0)

    def test_external_access_is_off_after_load(self):
        with self.assertRaises(Exception):
            self.sb._con.execute("select * from read_csv('/etc/hosts')").fetchall()
        with self.assertRaises(Exception):
            self.sb._con.execute("set enable_external_access = true")


class PolicyTests(unittest.TestCase):
    def test_loop_cannot_read_heldout(self):
        p = Policy(ROOT, role="loop")
        p.check_read(ROOT / "data" / "dev_clean.parquet")
        for f in ("heldout_clean.parquet", "reserve_clean.parquet"):
            with self.assertRaises(PolicyViolation):
                p.check_read(ROOT / "data" / f)
        Policy(ROOT, role="evaluate").check_read(ROOT / "data" / "heldout_clean.parquet")

    def test_loop_writes_only_out_and_state(self):
        p = Policy(ROOT, role="loop")
        p.check_write(ROOT / "out" / "run-x" / "trace.jsonl")
        for bad in ("approvals/approvals.jsonl", "dbt_project/models/schema.yml", "budget.json",
                    "faults/catalogue.json", "out/../owners.json", "data/dev_clean.parquet"):
            with self.assertRaises(PolicyViolation, msg=bad):
                p.check_write(ROOT / bad)

    def test_only_export_writes_dbt_project_and_only_approve_writes_approvals(self):
        Policy(ROOT, role="export").check_write(ROOT / "dbt_project" / "models" / "schema.yml")
        Policy(ROOT, role="approve").check_write(ROOT / "approvals" / "approvals.jsonl")
        with self.assertRaises(PolicyViolation):
            Policy(ROOT, role="export").check_write(ROOT / "approvals" / "approvals.jsonl")
        with self.assertRaises(PolicyViolation):
            Policy(ROOT, role="evaluate").check_write(ROOT / "dbt_project" / "x.sql")

    def test_symlink_out_of_out_is_blocked(self):
        # v2 (review): build the link in a temporary project folder, not in the real out/
        root, outside = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        (root / "out").mkdir()
        (root / "out" / "link").symlink_to(outside)
        with self.assertRaises(PolicyViolation):
            guarded_write(Policy(root, role="loop"), root / "out" / "link" / "x.txt", "x")


if __name__ == "__main__":
    unittest.main()
