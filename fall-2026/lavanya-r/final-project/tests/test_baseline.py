"""Baseline tests, written before checker/baseline.py exists. Claude wrote these.

The baseline is the professor's comparison: the simplest thing that could work. It runs every
command in the README's code blocks, in order, in the same sandbox, and flags the first command
that exits non-zero. No Claude, no preflight, no prose steps, no promised-output check, no
warning list. Whatever the README Checker adds has to beat this.
"""
import unittest

from checker.baseline import run_baseline
from tests.fakes import FakeBox, factory

README = """# Demo

Set up your database first.

```bash
pip install greetlib
git clone <repository-url>
python app.py
```

You should see `Ready!`.
"""


class Baseline(unittest.TestCase):

    def test_runs_code_block_commands_in_order_and_flags_first_failure(self):
        box = FakeBox({"git clone <repository-url>": (1, "", "bash: repository-url: No such file or directory")})
        rows = run_baseline(README, factory(box))
        self.assertEqual(box.ran, ["pip install greetlib", "git clone <repository-url>"])
        self.assertEqual([(r["readme_line"], r["label"]) for r in rows],
                         [(6, "pass"), (7, "fail"), (8, "not run")])

    def test_placeholder_is_run_not_preflighted(self):
        box = FakeBox()
        run_baseline(README, factory(box))
        self.assertIn("git clone <repository-url>", box.ran)

    def test_prose_steps_are_invisible_to_it(self):
        rows = run_baseline(README, factory(FakeBox()))
        self.assertNotIn(3, [r["readme_line"] for r in rows])

    def test_exit_zero_is_pass_even_with_warning_or_missing_promise(self):
        box = FakeBox({"python app.py": (0, "WARNING: cache disabled", "")})
        rows = run_baseline(README, factory(box))
        self.assertEqual(rows[-1]["label"], "pass")

    def test_no_claude_is_called(self):
        # run_baseline takes no ask function at all; a TypeError here means someone added one.
        with self.assertRaises(TypeError):
            run_baseline(README, factory(FakeBox()), lambda p: "x")

    def test_rows_keep_receipts(self):
        rows = run_baseline(README, factory(FakeBox()))
        self.assertEqual(rows[0]["receipt"].command, "pip install greetlib")
        box = FakeBox({"pip install greetlib": (1, "", "ERROR")})
        rows = run_baseline(README, factory(box))
        self.assertIsNone(rows[-1]["receipt"])


if __name__ == "__main__":
    unittest.main()
