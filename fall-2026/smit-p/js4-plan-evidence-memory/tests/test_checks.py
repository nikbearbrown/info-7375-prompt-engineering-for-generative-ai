"""Tests for the S10 checks, against the saved day-2 run (offline; written after the code)."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import checks  # noqa: E402

RUN = "live-20261128"


class SummaryCheck(unittest.TestCase):
    def setUp(self):
        self.truth = checks.recompute(RUN)
        with open(os.path.join(ROOT, "runs", RUN, "summary-claude.json")) as f:
            self.real = json.loads(json.load(f)["reply"])

    def test_recomputed_from_raw_matches_the_trace(self):
        total = 0
        d = os.path.join(ROOT, "runs", RUN)
        for fn in os.listdir(d):
            if fn.startswith("trace-"):
                with open(os.path.join(d, fn)) as f:
                    total += sum(json.loads(x).get("new", 0) for x in f if json.loads(x)["step"] == "S3")
        self.assertEqual(self.truth["new_total"], total)

    def test_real_summary_fails_only_on_the_linear_defect(self):
        # Claude copied the agent's 0 "missing, cannot verify"; the recount from source finds Linear's 3.
        r = checks.check_summary(json.dumps(self.real), self.truth)
        self.assertEqual(r["differences"], [{"field": "missing_unverified_total", "claimed": 0, "recomputed": 3}])

    def test_corrected_summary_passes(self):
        fixed = dict(self.real, missing_unverified_total=3)
        self.assertEqual(checks.check_summary(json.dumps(fixed), self.truth)["result"], "PASS")

    def test_each_wrong_number_is_caught(self):
        # The list comes from PLAN.md rule S1, not from checks.NUMBER_FIELDS: a test that loops over the
        # code's own list shrinks with it (mutant M3 survived the first version of this test).
        for field in ["new_total", "gone_total", "missing_unverified_total", "kept_total"]:
            with self.subTest(field=field):
                fixed = dict(self.real, missing_unverified_total=3)
                bad = dict(fixed, **{field: fixed[field] + 1})
                self.assertEqual(checks.check_summary(json.dumps(bad), self.truth)["result"], "FAIL")

    def test_digits_in_headline_are_caught(self):
        # start from a summary that is otherwise correct, or this test passes for the wrong reason
        # (mutant M4 survived when it started from the real summary, which fails on another field)
        bad = dict(self.real, missing_unverified_total=3, headline="We found 99 new jobs.")
        self.assertEqual(checks.check_summary(json.dumps(bad), self.truth)["result"], "FAIL")

    def test_not_json_fails(self):
        self.assertEqual(checks.check_summary("79 new postings!", self.truth)["result"], "FAIL")


class RerunChecks(unittest.TestCase):
    """Re-runs every check on the saved run (the first version only read the committed checks.json,
    so it could not catch a regression in the check code; found by the independent review)."""

    def test_checks_rerun_on_the_saved_run(self):
        got = {k: v["result"] for k, v in checks.run_all(RUN, write=False).items()}
        self.assertEqual(got, {"C0_collected": "PASS", "C1_summary": "FAIL", "C2_planted": "CAUGHT",
                               "C3_quotes": "PASS", "C4_gone": "PASS", "C5_untouched": "PASS",
                               "C6_memory_log": "PASS", "C7_data_only": "PASS"})

    def test_recount_comes_from_source(self):
        t = checks.recompute(RUN)
        self.assertEqual((t["new_total"], t["gone_total"], t["missing_unverified_total"], t["kept_total"]),
                         (79, 36, 3, 2))


if __name__ == "__main__":
    unittest.main()
