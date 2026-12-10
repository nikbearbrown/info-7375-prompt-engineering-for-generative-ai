"""Day-3 regression (2026-11-30), written BEFORE the fix: the day-3 run logged 22 "missing but unchecked (budget)",
but all 22 were already `gone` in memory (S5 never re-checks gone ids), and only 30 of the 35 missing GETs were needed.
The label must separate "already gone, not re-checked" from "unchecked because of the budget"."""
import unittest
from js4 import liveness


class TestUncheckedLabel(unittest.TestCase):
    REM = {"g:a:1": {"status": "gone", "last_seen": "1"}, "g:a:2": {"status": "live", "last_seen": "1"},
           "g:a:3": {"status": "live", "last_seen": "2"}, "g:a:4": {"status": "unknown", "last_seen": "1"}}

    def test_already_gone_is_not_budget_unchecked(self):
        missing = ["g:a:1", "g:a:2", "g:a:3", "g:a:4"]
        picked = liveness.select(self.REM, missing, 2)
        s = liveness.split_unchecked(self.REM, missing, picked)
        self.assertEqual(s["already_gone"], ["g:a:1"])
        self.assertEqual(sorted(s["unchecked_budget"]), sorted(set(missing) - set(picked) - {"g:a:1"}))
        self.assertEqual(len(s["unchecked_budget"]), 1)

    def test_nothing_unchecked_when_budget_suffices(self):
        missing = ["g:a:1", "g:a:2"]
        s = liveness.split_unchecked(self.REM, missing, liveness.select(self.REM, missing, 35))
        self.assertEqual(s, {"already_gone": ["g:a:1"], "unchecked_budget": []})


if __name__ == "__main__": unittest.main()
