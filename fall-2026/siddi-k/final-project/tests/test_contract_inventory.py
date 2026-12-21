"""Review finding 9, judged genuine by Siddi (D21); decided in D22: "Separate the original 83 pre-implementation tests
from subsequent additions. Update the current totals, complete SOURCES.md and preserve the original development
history."

CONTRACT.md said its tables were built by "a script [that] stops if any test is missing from the tables"; no such
script was committed, and the tables had fallen behind the files. This checks the inventory block in CONTRACT.md
against the test files themselves (no git needed). Rebuild it with: python tests/contract_inventory.py
Written before the inventory existed.  Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract_inventory as inv  # noqa: E402


class TheContractInventoryMatchesTheTestFiles(unittest.TestCase):

    def test_every_test_file_and_every_added_test_is_in_the_inventory(self):
        problems = inv.check()
        self.assertEqual(problems, [], "\n".join(problems))

    def test_the_83_contract_tests_from_before_implementation_are_counted_apart(self):
        text = inv.CONTRACT.read_text(encoding="utf-8")
        block = text.split(inv.START, 1)[1].split(inv.END, 1)[0] if inv.START in text else ""
        self.assertIn("| **83** |", block)


if __name__ == "__main__":
    unittest.main()
