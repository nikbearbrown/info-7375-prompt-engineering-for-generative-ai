# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
"""Static checks that need no implementation (PREDICTIONS.md P1 a, b)."""

import ast
import json
import sys
import unittest

from _support import FIXTURES, JS4_ROOT, block_network, unblock_network

setUpModule = block_network
tearDownModule = unblock_network

FORBIDDEN = {"parsers", "descriptions", "job_filter"}


def imported_names(tree):
    """Yield every dotted component of every import in the module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield from alias.name.split(".")
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                yield from node.module.split(".")
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) == "__import__":
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    yield from arg.value.split(".")


def imported_modules(tree):
    """Yield (module, level) for every import in the module, with relative level."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, 0
        elif isinstance(node, ast.ImportFrom):
            yield node.module or "", node.level
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) == "__import__":
            for arg in node.args[:1]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    yield arg.value, 0


def allowed_in_checks(module, level):
    """PLAN.md v2.2 decision 14: the standard library or other agent.checks modules."""
    if level == 1:  # from . import x / from .quote import y, inside agent/checks/
        return True
    if level > 1:  # from .. import memory reaches outside agent.checks
        return False
    if module == "agent.checks" or module.startswith("agent.checks."):
        return True
    return module.split(".")[0] in sys.stdlib_module_names


class StaticTests(unittest.TestCase):
    def test_checks_do_not_import_producer_modules(self):
        files = sorted((JS4_ROOT / "agent" / "checks").glob("*.py"))
        self.assertGreaterEqual(len(files), 4)  # __init__, quote, location, reconcile
        for path in files:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            found = FORBIDDEN.intersection(imported_names(tree))
            self.assertEqual(found, set(), f"{path.name} imports {found}")

    def test_checks_import_only_stdlib_and_agent_checks(self):
        files = sorted((JS4_ROOT / "agent" / "checks").glob("*.py"))
        self.assertGreaterEqual(len(files), 4)
        for path in files:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            bad = [(m, lvl) for m, lvl in imported_modules(tree) if not allowed_in_checks(m, lvl)]
            self.assertEqual(bad, [], f"{path.name} imports outside stdlib/agent.checks: {bad}")

    def test_import_rule_rejects_examples_outside_the_boundary(self):
        # Guards the rule itself, so an always-true checker cannot pass silently.
        self.assertTrue(allowed_in_checks("html", 0))
        self.assertTrue(allowed_in_checks("unicodedata", 0))
        self.assertTrue(allowed_in_checks("agent.checks.quote", 0))
        self.assertTrue(allowed_in_checks("quote", 1))
        for module, level in (("agent", 0), ("agent.memory", 0), ("agent.checksX", 0), ("memory", 2),
                              ("parsers", 0), ("descriptions", 0), ("job_filter", 0), ("requests", 0)):
            self.assertFalse(allowed_in_checks(module, level), module)

    def test_every_fixture_has_valid_label(self):
        files = sorted(FIXTURES.glob("*.json"))
        self.assertGreaterEqual(len(files), 9)
        ids = []
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn(data.get("label"), ("SEEDED", "PLANTED"), path.name)
            self.assertIsInstance(data.get("fixture_id"), str, path.name)
            self.assertTrue(data["fixture_id"].strip(), path.name)
            self.assertIsInstance(data.get("purpose"), str, path.name)
            self.assertTrue(data["purpose"].strip(), path.name)
            ids.append(data["fixture_id"])
        self.assertEqual(len(ids), len(set(ids)), "fixture_id values must be unique")


if __name__ == "__main__":
    unittest.main()
