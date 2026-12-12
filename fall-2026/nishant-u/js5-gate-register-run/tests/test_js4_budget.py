"""Budgets (PLAN.md v2 "Budgets (per run)"; review #5, #8, #22)."""
import copy
import json
import unittest

from tests.js4_helpers import CONFIG, ROOT, mod, tmp


class Requests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.b = mod("budget").Budget(CONFIG, clock=lambda: self.now)
        self.refused = mod("budget").BudgetRefused

    def test_retries_count_as_requests(self):
        self.b.request("W-GH", "list")
        self.b.request("W-GH", "retry")
        self.assertEqual(self.b.used_by["W-GH"], 2)
        self.assertEqual(self.b.requests_used, 2)

    def test_a_second_retry_is_refused(self):
        self.b.request("W-GH", "retry")
        with self.assertRaises(self.refused):
            self.b.request("W-GH", "retry")

    def test_w_ashby_has_no_retry(self):
        self.b.request("W-ASHBY", "list")
        with self.assertRaises(self.refused):
            self.b.request("W-ASHBY", "retry")

    def test_per_worker_allocations(self):
        for _ in range(2):
            self.b.request("W-GH", "list")
        for _ in range(6):
            self.b.request("W-GH", "check")
        self.b.request("W-ASHBY", "list")
        for worker, kind in (("W-GH", "list"), ("W-GH", "check"), ("W-ASHBY", "list"), ("W-ASHBY", "check")):
            with self.subTest(worker=worker, kind=kind), self.assertRaises(self.refused):
                self.b.request(worker, kind)
        self.assertEqual(self.b.used_by, {"W-GH": 8, "W-ASHBY": 1})

    def test_never_more_than_ten_requests(self):
        for _ in range(2):
            self.b.request("W-GH", "list")
        for _ in range(6):
            self.b.request("W-GH", "check")
        self.b.request("W-GH", "retry")
        self.b.request("W-ASHBY", "list")
        self.assertEqual(self.b.requests_used, 10)

    def test_no_request_at_or_after_60_seconds(self):
        self.now = 59.9
        self.b.request("W-GH", "list")
        for t in (60.0, 75.0):
            self.now = t
            with self.subTest(t=t), self.assertRaises(self.refused):
                self.b.request("W-GH", "list")

    def test_timeout_is_the_smaller_of_20_seconds_and_the_time_left(self):
        self.now = 10.0
        self.assertEqual(self.b.timeout_for(), 20)
        self.now = 50.0
        self.assertEqual(self.b.timeout_for(), 10)


class ConfigFile(unittest.TestCase):
    def test_plan_md_holds_these_values(self):
        self.assertEqual(mod("budget").plan_budgets(ROOT / "PLAN.md"), CONFIG)

    def test_matching_config_loads(self):
        d = tmp(self)
        path = d / "budgets.json"
        path.write_text(json.dumps(CONFIG), encoding="utf-8")
        self.assertEqual(mod("budget").load(path, ROOT / "PLAN.md"), CONFIG)

    def test_refuses_to_start_if_config_differs_from_plan(self):
        for change in ({"requests": 11}, {"seconds": 90},
                       {"workers": {**CONFIG["workers"], "W-ASHBY": {"lists": 1, "per_job_checks": 0, "retries": 1}}}):
            with self.subTest(change=change):
                cfg = copy.deepcopy(CONFIG)
                cfg.update(change)
                path = tmp(self) / "budgets.json"
                path.write_text(json.dumps(cfg), encoding="utf-8")
                with self.assertRaises(mod("budget").ConfigMismatch):
                    mod("budget").load(path, ROOT / "PLAN.md")


if __name__ == "__main__":
    unittest.main()
