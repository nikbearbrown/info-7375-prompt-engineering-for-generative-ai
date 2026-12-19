"""PERSONAL.md, The private gate: the numbers in limits.py are the ones in PERSONAL.md's table, and only lowered.

The table check is skipped where PERSONAL.md is not copied (tools/mutants.py copies only what the course tests
read); the numbers themselves are checked everywhere.
"""

import re
import unittest
from pathlib import Path

from job_agent import gate
from job_agent.errors import Refused
from job_agent.personal import limits

PERSONAL = Path(__file__).resolve().parent.parent / "PERSONAL.md"


class PrivateGateTest(unittest.TestCase):
    @unittest.skipUnless(PERSONAL.exists(), "PERSONAL.md is not in this copy")
    def test_the_numbers_match_the_table(self):
        text = PERSONAL.read_text(encoding="utf-8")
        table = dict(re.findall(r"^\| ([^|]+?) \| (\d+(?: \w+)?) \|$", text, re.MULTILINE))
        self.assertEqual(table["Boards"], str(limits.MAX_BOARDS))
        self.assertEqual(table["HTTP requests, retries included"], str(limits.MAX_REQUESTS))
        self.assertEqual(table["Claude calls"], str(limits.MAX_CLAUDE_CALLS))
        self.assertEqual(table["Wall clock"], f"{limits.MAX_SECONDS} seconds")
        self.assertEqual(table["Pause between two boards"], f"{limits.PAUSE_SECONDS:g} second")

    def test_private_runs_make_no_claude_calls_and_keep_the_gates_request_rules(self):
        budgets = limits.budgets()
        self.assertEqual(budgets.claude_calls, 0)
        self.assertEqual((gate.REQUEST_TIMEOUT, gate.RETRY_WAIT), (30, 5))
        self.assertEqual(gate.Budgets().boards, 5)  # the course gate is unchanged

    def test_a_flag_lowers_a_budget_and_never_raises_it(self):
        self.assertEqual(limits.budgets().lowered(boards=3).boards, 3)
        with self.assertRaises(Refused):
            limits.budgets().lowered(seconds=limits.MAX_SECONDS + 1)


if __name__ == "__main__":
    unittest.main()
