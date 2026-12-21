"""Code-block extraction (Claude wrote these tests before checker/extract.py).

This extractor only reads shell code blocks. Lavanya R's decision 1 (2026-12-15) says prose
instructions are steps too; those come from Claude's extraction in the agent loop. The
code-block extractor stays as the baseline's extractor and as a cross-check.
"""
import unittest

from checker.extract import extract_code_steps

README = """# Demo
Some intro.

```bash
git clone https://example.com/demo.git
cd demo
# a comment line is not a step

$ pip install -r requirements.txt
python app.py \\
  --port 8080
```

```json
{"not": "a step"}
```

```
make test
```
"""


class CodeBlocks(unittest.TestCase):
    def setUp(self):
        self.steps = extract_code_steps(README)

    def test_commands_and_real_line_numbers(self):
        got = [(s.readme_line, s.command) for s in self.steps]
        self.assertEqual(got, [
            (5, "git clone https://example.com/demo.git"),
            (6, "cd demo"),
            (9, "pip install -r requirements.txt"),
            (10, "python app.py --port 8080"),
            (19, "make test"),
        ])

    def test_ids_are_in_order_from_1(self):
        self.assertEqual([s.id for s in self.steps], [1, 2, 3, 4, 5])

    def test_text_is_the_readme_line_as_written(self):
        self.assertEqual(self.steps[2].text, "$ pip install -r requirements.txt")

    def test_non_shell_block_is_ignored(self):
        self.assertFalse(any("not" in s.command for s in self.steps))


if __name__ == "__main__":
    unittest.main()
