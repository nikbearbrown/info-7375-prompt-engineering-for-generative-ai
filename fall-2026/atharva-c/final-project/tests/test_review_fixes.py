"""Regression tests for the reviewer's findings 1-6 and 8 (review/findings.md).

Committed before the fixes: each test failed on 905392b.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from sf import export as EX
from sf import gate as G
from sf import loop as L
from sf import spec as SP
from sf.policy import Policy, PolicyViolation

ROOT = Path(__file__).resolve().parent.parent
COLS = {"fare_amount": "DOUBLE", "store_and_fwd_flag": "VARCHAR"}


def make_root() -> Path:
    tmp = Path(tempfile.mkdtemp())
    for d in ("data", "faults"):
        shutil.copytree(ROOT / d, tmp / d)
    for f in ("budget.json", "owners.json"):
        shutil.copy(ROOT / f, tmp / f)
    return tmp


class Scripted:
    name = "scripted"

    def __init__(self, batches):
        self.batches = list(batches)

    def propose(self, ctx):
        return self.batches.pop(0) if self.batches else []


def budget(**kw):
    b = json.loads((ROOT / "budget.json").read_text())
    b.update(kw)
    return b


class Finding1RationaleInjection(unittest.TestCase):
    def test_control_characters_in_rationale_are_rejected(self):
        for bad in ("ok\nselect 0", "ok\rx", "ok\x1b[2Khidden", "tab\there"):
            with self.assertRaises(SP.SpecError, msg=repr(bad)):
                SP.validate({"id": "x", "type": "not_null", "column": "fare_amount", "rationale": bad}, COLS)

    def test_dbt_sql_keeps_rationale_on_one_comment_line(self):
        t = {"id": "x", "type": "not_null", "column": "fare_amount", "error_if": 0, "rationale": "a\nselect 0 --"}
        body = [l for l in EX.dbt_sql(t).splitlines() if not l.startswith("--")]
        self.assertEqual(len(body), 1)
        self.assertTrue(body[0].startswith("select failing from ("))


class Finding2DuplicateIds(unittest.TestCase):
    def test_build_proposal_refuses_duplicate_ids(self):
        rep = {"exit": "plateau", "run_id": "r", "proposer": "x", "reason": "", "data_sha": "d", "catalogue_dev_sha": "c",
               "suite": [{"id": "a", "type": "unique_rows", "error_if": 0}, {"id": "a", "type": "unique_rows", "error_if": 0}],
               "scorecard": {"a": {"clean": 0}}, "caught": [], "uncaught": []}
        with self.assertRaises(ValueError):
            G.build_proposal(rep, "2026-12-14T00:00:00Z")

    def test_export_checks_flag_duplicate_ids(self):
        prop = {"suite": [{"id": "a"}, {"id": "a"}], "scorecard": {"a": {}}, "data_sha": "d", "catalogue_dev_sha": "c"}
        fp = G.fingerprint(prop)
        appr = [{"fingerprint": fp, "approver": "atharva", "decision": "approve", "simulated": False,
                 "reviewed": ["a"], "at": "2026-12-14T00:00:00Z"}]
        codes = {p["code"] for p in G.export_checks(prop, fp, appr, {"approvers": ["atharva"]},
                                                    "2026-12-14T01:00:00Z", prop["scorecard"], False)}
        self.assertIn("E7", codes)


class Finding3TypeErrorsDoNotCrash(unittest.TestCase):
    def test_binder_error_is_rejected_invalid_and_the_run_still_exits(self):
        bad = {"id": "bad", "type": "expression", "expr": "abs(store_and_fwd_flag) > 0"}
        root = make_root()
        r = L.run(root, Scripted([[bad]]), budget(plateau_iterations=1), run_id="t")
        self.assertIn(r["exit"], L.EXIT_CODES)
        self.assertIn(("bad", "invalid"), [(x["id"], x["why"]) for x in r["rejected"]])
        self.assertTrue((root / "out" / "t" / "report.json").exists())


class Finding4HeldoutGuard(unittest.TestCase):
    def test_case_variant_path_is_refused_to_loop(self):
        with self.assertRaises(PolicyViolation):
            Policy(ROOT, "loop").check_read(ROOT / "data" / "HELDOUT_CLEAN.parquet")
        with self.assertRaises(PolicyViolation):
            Policy(ROOT, "loop").check_read(ROOT / "data" / "Reserve_Clean.parquet")

    def test_loop_reads_only_its_allow_list(self):
        p = Policy(ROOT, "loop")
        for ok in ("data/dev_clean.parquet", "faults/catalogue.json", "budget.json", "owners.json"):
            p.check_read(ROOT / ok)
        for bad in ("out/run-20261213-heuristic/eval/report.md", "data/make_data.py", "review/findings.md"):
            with self.assertRaises(PolicyViolation, msg=bad):
                p.check_read(ROOT / bad)


class Finding5FingerprintCoversDisplay(unittest.TestCase):
    def test_summary_fields_are_fingerprinted(self):
        base = {"suite": [], "scorecard": {}, "data_sha": "d", "catalogue_dev_sha": "c", "loop_exit": "plateau",
                "dev_caught": ["D01"], "dev_uncaught": ["D02"], "revision": {"by": "atharva"}, "proposer": "heuristic"}
        fp = G.fingerprint(base)
        for k, v in (("loop_exit", "complete"), ("dev_uncaught", []), ("revision", {"by": "someone-else"}),
                     ("proposer", "claude")):
            self.assertNotEqual(G.fingerprint(dict(base, **{k: v})), fp, k)


class Finding6ExpressionTemplate(unittest.TestCase):
    def test_unbalanced_parentheses_and_block_comments_are_rejected(self):
        for bad in ("fare_amount > 0), 1=1) or coalesce((1=1", "(fare_amount > 0", "fare_amount > 0 /* x */",
                    "fare_amount */ 2"):
            with self.assertRaises(SP.SpecError, msg=bad):
                SP.validate({"id": "x", "type": "expression", "expr": bad}, COLS)
        SP.validate({"id": "x", "type": "expression", "expr": "abs(fare_amount) * 2 < (1000 + 1)"}, COLS)


if __name__ == "__main__":
    unittest.main()
