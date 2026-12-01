"""PLAN.md section 5: budgets change only by editing PLAN.md's table and
js4/budgets.py together. This test reads the table out of PLAN.md."""
import re
import unittest
from pathlib import Path

from js4 import budgets

PLAN = Path(__file__).resolve().parent.parent / "PLAN.md"


def plan_table():
    text = PLAN.read_text()
    section = text.split("## 5. Budgets", 1)[1].split("\n## ", 1)[0]
    return {m[1]: int(m[2]) for m in re.finditer(r"^\| `([A-Z_]+)` \| (\d+)", section, re.M)}


class Budgets(unittest.TestCase):
    def test_constants_equal_plan_table(self):
        table = plan_table()
        self.assertEqual(set(table), set(budgets.ALL))
        for name, limit in table.items():
            self.assertEqual(getattr(budgets, name), limit, name)

    def test_no_override_surface(self):
        src = Path(budgets.__file__).read_text()
        self.assertNotIn("environ", src)
        self.assertNotIn("argparse", src)
