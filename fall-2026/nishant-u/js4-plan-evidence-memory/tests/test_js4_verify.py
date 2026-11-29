"""P6 independent recount for 'new' (PLAN amendment 2026-11-29) and P10 report check
(EVIDENCE-MATRIX "summary numbers"; review #2)."""
import ast
import unittest

from tests.js4_helpers import ROOT, ashby_body, gh_body, key, mod, record, tmp


def gh(i):
    return key("greenhouse", "faire", i)


class RecountNew(unittest.TestCase):
    def setUp(self):
        d = tmp(self)
        (d / "f.body").write_bytes(gh_body([1, 2, 3]))
        (d / "a.body").write_bytes(ashby_body(["a-1", "a-2"]))
        (d / "i.body").write_bytes(b'{"status":404,"error":"Job not found"}')
        self.raw = [{"system": "greenhouse", "board": "faire", "http_status": 200, "path": d / "f.body"},
                    {"system": "ashby", "board": "poshmark", "http_status": 200, "path": d / "a.body"},
                    {"system": "greenhouse", "board": "instacart", "http_status": 404, "path": d / "i.body"}]
        self.snapshot = {"version": 3, "postings": {gh(1): record(),
                                                    key("ashby", "poshmark", "a-1"): record(system="ashby", board="poshmark")}}

    def test_recount_reads_the_saved_raw_bodies(self):
        got = mod("verify").recount_new(self.raw, self.snapshot)
        self.assertEqual(sorted(got), sorted([gh(2), gh(3), key("ashby", "poshmark", "a-2")]))

    def test_a_dropped_id_in_the_diff_makes_new_unverified(self):
        recount = mod("verify").recount_new(self.raw, self.snapshot)
        v = mod("verify").check_new([gh(2), key("ashby", "poshmark", "a-2")], recount)  # P3 dropped gh(3)
        self.assertEqual(v["verdict"], "unverified")
        self.assertIn(gh(3), v["reason"])

    def test_a_duplicated_id_in_the_diff_makes_new_unverified(self):
        recount = mod("verify").recount_new(self.raw, self.snapshot)
        diff_new = [gh(2), gh(2), gh(3), key("ashby", "poshmark", "a-2")]
        self.assertEqual(mod("verify").check_new(diff_new, recount)["verdict"], "unverified")

    def test_agreement_is_verified(self):
        recount = mod("verify").recount_new(self.raw, self.snapshot)
        self.assertEqual(mod("verify").check_new(list(recount), recount)["verdict"], "verified")

    def test_the_recount_does_not_import_the_p3_diff_code(self):
        tree = ast.parse((ROOT / "agent4" / "verify.py").read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module or "")
                imported |= {a.name for a in node.names}
        self.assertFalse({"agent4.diff", "diff"} & imported, imported)


class CheckReport(unittest.TestCase):
    """PLANTED error: the trace records 42 new postings; the report claims 99."""

    def setUp(self):
        self.trace = [{"step": i, "event": "new", "key": gh(i)} for i in range(42)]
        self.trace.append({"step": 42, "event": "board", "key": None})

    def test_numbers_come_from_the_trace(self):
        self.assertEqual(mod("verify").numbers_from_trace(self.trace)["new"], 42)

    def test_planted_99_in_the_report_is_withheld(self):
        numbers = mod("verify").numbers_from_trace(self.trace)
        r = mod("verify").check_report({"numbers": {"new": 99}}, numbers, self.trace)
        self.assertTrue(r["withheld"])
        self.assertIn("new", [m["name"] for m in r["mismatches"]])

    def test_a_wrong_p6_number_is_caught_by_the_trace_recount(self):
        # P6 and the report agree on 99, but the trace says 42: P10 counts the trace itself.
        r = mod("verify").check_report({"numbers": {"new": 99}}, {"new": 99}, self.trace)
        self.assertTrue(r["withheld"])

    def test_a_correct_report_is_not_withheld(self):
        r = mod("verify").check_report({"numbers": {"new": 42}}, {"new": 42}, self.trace)
        self.assertFalse(r["withheld"])
        self.assertEqual(r["mismatches"], [])

    def test_a_withheld_report_ends_the_run_incomplete(self):
        boards = [{"outcome": "parsed", "count": 5}] * 3
        self.assertEqual(mod("run").exit_status(boards, p4_within_budget=True, p10_passed=False), "incomplete")


if __name__ == "__main__":
    unittest.main()
