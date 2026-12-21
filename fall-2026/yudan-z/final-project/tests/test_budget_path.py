"""Review finding 26: can the agent reach config/budget.json through runs/../ ? (PLAN §5: only Yudan changes budgets.)"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agent.policy import Policy, Refused  # noqa: E402


class BudgetPathTests(unittest.TestCase):
    def setUp(self):
        self.p = Policy(ROOT, ["boards-api.greenhouse.io"])

    def test_dotdot_to_budget_is_refused(self):
        with self.assertRaises(Refused):
            self.p.check_write(os.path.join(ROOT, "runs", "..", "config", "budget.json"))

    def test_sibling_folder_with_runs_prefix_is_refused(self):
        with self.assertRaises(Refused):
            self.p.check_write(os.path.join(ROOT, "runs-evil", "budget.json"))

    def test_state_file_is_allowed(self):
        self.p.check_write(os.path.join(ROOT, "runs", "state", "memory.json"))


if __name__ == "__main__":
    unittest.main()
