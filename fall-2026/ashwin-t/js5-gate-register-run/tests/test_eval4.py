"""Evaluation v4 (agent5/evalset4.py) on a SEEDED fixture run. No network."""
import io
import json
import unittest
from contextlib import redirect_stdout

from agent5 import evalset4
from tests import test_gate

CANDS = """# candidates
Every posting in run `v4-seeded` (live).

| # | Board | Title | Location | Offices | Key | Link |
|---:|---|---|---|---|---|---|
| 1 | klaviyo | Data Analyst | Boston, MA |  | `greenhouse/klaviyo/100` | [open](x) |
| 2 | klaviyo | Software Engineer | Boston, MA |  | `greenhouse/klaviyo/8000` | [open](x) |
"""
LABELS = """```text
* #1 — SKIP: not engineering.
* #2 — SKIP: I would skip it anyway.
```"""


class Eval4(unittest.TestCase):
    G = test_gate.Gate
    setUp, tearDown, make, show = G.setUp, G.tearDown, G.make, G.show

    def prepare(self):
        self.make("v4-seeded")
        with redirect_stdout(io.StringIO()):
            self.show("v4-seeded")
        (self.root / "eval/v4").mkdir(parents=True)
        (self.root / "eval/v4/CANDIDATES.md").write_text(CANDS)
        (self.root / "eval/v4/LABELS-v4.md").write_text(LABELS)

    def test_compares_labels_with_the_filter_and_the_gate(self):
        self.prepare()
        r = evalset4.evaluate4(self.root)
        by = {i["n"]: i for i in r["items"]}
        self.assertEqual((by[1]["agent"], by[1]["mechanism"], by[1]["agree"]), ("SKIP", "filter", True))
        self.assertEqual((by[2]["agent"], by[2]["mechanism"], by[2]["agree"]), ("KEEP", "filter+gate", False))
        self.assertEqual((r["agent_skips"], r["agree"], r["disagreements"]), (1, 1, [2]))

    def test_needs_labels_first_and_never_overwrites(self):
        self.prepare()
        (self.root / "eval/v4/LABELS-v4.md").unlink()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(evalset4.run_eval4(self.root), 2)
        (self.root / "eval/v4/LABELS-v4.md").write_text(LABELS)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(evalset4.run_eval4(self.root), 0)
            self.assertEqual(evalset4.run_eval4(self.root), 2)
        self.assertEqual(json.loads((self.root / "eval/v4/RESULT-v4.json").read_text())["n"], 2)


if __name__ == "__main__":
    unittest.main()
