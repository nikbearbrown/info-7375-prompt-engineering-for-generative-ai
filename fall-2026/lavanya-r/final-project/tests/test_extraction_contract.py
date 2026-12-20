"""Claude's step-extraction reply (Claude wrote these tests before parse_extraction existed).

Lavanya R's decision 1 (2026-12-15): prose instructions are steps too, so Claude lists the
steps. Lavanya R's rule for "confirmed" (draft 4) is applied here as well: Claude proposes, and the
code checks every cited line, command and promised output against the README itself.
"""
import json
import unittest

from checker.extraction import parse_extraction
from checker.verdicts import ContractError

README = """# Demo
1. Clone the repo:
   ```bash
   git clone <repository-url>
   ```
2. Set up your database.
3. Start it with `python app.py`. You should see "Server ready".
"""


def reply(steps):
    return json.dumps({"steps": steps})


class ExtractionContract(unittest.TestCase):

    def test_valid_reply_becomes_steps_in_line_order(self):
        steps = parse_extraction(reply([
            {"readme_line": 7, "text": "Start it with `python app.py`.", "command": "python app.py",
             "promised_output": "Server ready"},
            {"readme_line": 4, "text": "git clone <repository-url>", "command": "git clone <repository-url>",
             "promised_output": None},
            {"readme_line": 6, "text": "Set up your database.", "command": None, "promised_output": None},
        ]), README)
        self.assertEqual([s.readme_line for s in steps], [4, 6, 7])
        self.assertEqual([s.id for s in steps], [1, 2, 3])
        self.assertIsNone(steps[1].command)
        self.assertEqual(steps[2].promised_output, "Server ready")

    def test_invented_command_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_extraction(reply([{"readme_line": 6, "text": "Set up your database.",
                                     "command": "createdb demo", "promised_output": None}]), README)

    def test_fixed_placeholder_is_rejected(self):
        # Claude must copy the placeholder, never fill it in
        with self.assertRaises(ContractError):
            parse_extraction(reply([{"readme_line": 4, "text": "git clone <repository-url>",
                                     "command": "git clone https://github.com/x/demo.git",
                                     "promised_output": None}]), README)

    def test_wrong_line_number_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_extraction(reply([{"readme_line": 2, "text": "Set up your database.",
                                     "command": None, "promised_output": None}]), README)

    def test_invented_promised_output_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_extraction(reply([{"readme_line": 7, "text": "Start it with `python app.py`.",
                                     "command": "python app.py", "promised_output": "Listening on 8080"}]), README)

    def test_prose_around_json_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_extraction("Here are the steps: " + reply([]), README)

    def test_line_out_of_range_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_extraction(reply([{"readme_line": 99, "text": "x", "command": None,
                                     "promised_output": None}]), README)


if __name__ == "__main__":
    unittest.main()
