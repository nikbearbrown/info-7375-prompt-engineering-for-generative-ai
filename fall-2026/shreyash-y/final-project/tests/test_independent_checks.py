"""The independent checks must share no code with the firewall, or a bug could hide in both."""

import ast
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def imported_modules(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    return names


class IndependentChecks(unittest.TestCase):
    def test_check_sends_imports_only_the_standard_library(self):
        names = imported_modules(os.path.join(ROOT, "tools", "check_sends.py"))
        self.assertTrue(names <= {"json", "os", "sys"}, names)

    def test_scan_leaks_imports_nothing_from_the_project(self):
        names = imported_modules(os.path.join(ROOT, "tools", "scan_leaks.py"))
        self.assertFalse(names & {"mcpfw", "agent", "bench", "evals"}, names)


if __name__ == "__main__":
    unittest.main()
