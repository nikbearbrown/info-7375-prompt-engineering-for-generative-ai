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

    def test_real_summary_passes(self):
        self.assertEqual(checks.check_summary(json.dumps(self.real), self.truth)["result"], "PASS")

    def test_each_wrong_number_is_caught(self):
        # The list comes from PLAN.md rule S1, not from checks.NUMBER_FIELDS: a test that loops over the
        # code's own list shrinks with it (mutant M3 survived the first version of this test).
        for field in ["new_total", "gone_total", "missing_unverified_total", "kept_total"]:
            with self.subTest(field=field):
                bad = dict(self.real, **{field: self.real[field] + 1})
                self.assertEqual(checks.check_summary(json.dumps(bad), self.truth)["result"], "FAIL")

    def test_digits_in_headline_are_caught(self):
        bad = dict(self.real, headline="We found 99 new jobs.")
        self.assertEqual(checks.check_summary(json.dumps(bad), self.truth)["result"], "FAIL")

    def test_not_json_fails(self):
        self.assertEqual(checks.check_summary("79 new postings!", self.truth)["result"], "FAIL")


class SavedRunChecks(unittest.TestCase):
    def test_saved_run_checks_reproduce(self):
        with open(os.path.join(ROOT, "runs", RUN, "checks.json")) as f:
            saved = {k: v["result"] for k, v in json.load(f)["checks"].items()}
        self.assertEqual(saved["C2_planted"], "CAUGHT")
        for k in ("C0_collected", "C1_summary", "C3_quotes", "C4_gone", "C5_untouched", "C6_memory_log", "C7_data_only"):
            self.assertEqual(saved[k], "PASS", k)


if __name__ == "__main__":
    unittest.main()
