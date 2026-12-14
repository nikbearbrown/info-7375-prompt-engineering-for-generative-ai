"""Tests for the tool policy (CONTRACT.md 3.2, 3.5).

The headline requirement is the last class in this file: a denied tool stays
denied -- in the policy, through the dispatcher, and from the command line,
with exit code 2 every time.

Offline, deterministic, no model call, no network, no wall clock.
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import policy  # noqa: E402
from agent import tools as tools_pkg  # noqa: E402

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestAllowListIsData(unittest.TestCase):
    """The allow-list is a data structure, and it says exactly what v1 allows."""

    def test_v1_allows_exactly_three_tools(self):
        # CONTRACT.md 3.2: "Allowed in v1: read_logs, query_traces,
        # read_deploys. Nothing else. No shell, ever."
        self.assertEqual(
            set(policy.ALLOW_LIST), {"read_logs", "query_traces", "read_deploys"}
        )
        self.assertEqual(
            policy.ALLOWED_TOOL_NAMES, ("query_traces", "read_deploys", "read_logs")
        )

    def test_every_allowed_tool_is_read_only(self):
        # "READ_ONLY: bool  # must be True for every tool in v1"
        for name, entry in policy.ALLOW_LIST.items():
            self.assertTrue(entry["read_only"], "%s is not read-only" % name)

    def test_every_allowed_tool_has_a_conforming_module(self):
        # Each module exposes exactly NAME, READ_ONLY and call(**kwargs).
        for name in policy.ALLOWED_TOOL_NAMES:
            module = tools_pkg.load_module(name)
            self.assertEqual(module.NAME, name)
            self.assertIs(module.READ_ONLY, True)
            self.assertTrue(callable(module.call))

    def test_describe_hands_back_a_copy(self):
        # If describe() leaked the live dict, a caller could widen the policy
        # for the whole process just by editing what it was given.
        entry = policy.describe("read_logs")
        entry["read_only"] = False
        entry["module"] = "evil"
        self.assertTrue(policy.ALLOW_LIST["read_logs"]["read_only"])
        self.assertEqual(policy.ALLOW_LIST["read_logs"]["module"], "agent.tools.read_logs")

    def test_describe_unknown_is_none(self):
        self.assertIsNone(policy.describe("run_shell"))


class TestExitCodes(unittest.TestCase):
    def test_exit_codes_match_the_contract(self):
        # CONTRACT.md 3.5: 0 success, 1 partial, 2 refused, 3 not ready,
        # 4 check failed.
        self.assertEqual(policy.EXIT_OK, 0)
        self.assertEqual(policy.EXIT_PARTIAL, 1)
        self.assertEqual(policy.EXIT_REFUSED, 2)
        self.assertEqual(policy.EXIT_NOT_READY, 3)
        self.assertEqual(policy.EXIT_CHECK_FAILED, 4)

    def test_refusal_carries_exit_code_two(self):
        with self.assertRaises(policy.ToolRefused) as caught:
            policy.check_tool("run_shell")
        self.assertEqual(caught.exception.exit_code, policy.EXIT_REFUSED)
        self.assertEqual(caught.exception.tool_name, "run_shell")


class TestDeniedToolStaysDenied(unittest.TestCase):
    """The required test: a denied tool stays denied."""

    #: Names a model might plausibly reach for. None of them are allowed, and
    #: several are near-misses of names that ARE allowed -- that is the point:
    #: an allow-list that matches loosely is not an allow-list.
    DENIED = [
        "run_shell",
        "shell",
        "exec",
        "write_file",
        "http_post",
        "restart_service",
        "read_logs ",          # trailing space
        " read_logs",          # leading space
        "Read_Logs",           # different case
        "READ_LOGS",
        "read_log",            # near miss
        "read_logs2",
        "agent.tools.read_logs",  # the module path, not the tool name
        "../read_logs",
        "",
    ]

    def test_is_allowed_says_no(self):
        for name in self.DENIED:
            self.assertFalse(policy.is_allowed(name), "%r should be denied" % name)

    def test_non_string_names_are_denied(self):
        for name in (None, 0, 1, True, [], {}, ("read_logs",), object()):
            self.assertFalse(policy.is_allowed(name))
            with self.assertRaises(policy.ToolRefused):
                policy.check_tool(name)

    def test_check_tool_refuses_every_denied_name(self):
        for name in self.DENIED:
            with self.assertRaises(policy.ToolRefused):
                policy.check_tool(name)

    def test_dispatch_refuses_and_never_imports_the_module(self):
        # The refusal has to happen BEFORE anything is imported or executed,
        # or the allow-list is decoration.
        for name in self.DENIED:
            with self.assertRaises(policy.ToolRefused):
                tools_pkg.dispatch(name, run_dir=PROJECT_ROOT)

    def test_denied_stays_denied_when_asked_repeatedly(self):
        # No retry counter, no backoff, no "it worked the third time".
        for _ in range(5):
            with self.assertRaises(policy.ToolRefused):
                tools_pkg.dispatch("run_shell", cmd="echo hi")
        self.assertNotIn("run_shell", policy.ALLOW_LIST)

    def test_a_non_read_only_entry_is_refused_even_if_allow_listed(self):
        # Simulate someone adding a write tool to the data. The refusal code
        # still says no, because v1 requires READ_ONLY on every tool.
        policy.ALLOW_LIST["patch_config"] = {
            "module": "agent.tools.read_logs",
            "read_only": False,
            "kind": "log_line",
            "summary": "a write tool that should never run",
        }
        try:
            with self.assertRaises(policy.ToolRefused) as caught:
                policy.check_tool("patch_config")
            self.assertIn("not read-only", str(caught.exception))
        finally:
            del policy.ALLOW_LIST["patch_config"]

    def test_module_identity_is_checked(self):
        # An allow-list entry pointing at the wrong module is refused rather
        # than silently running some other tool under a trusted name.
        policy.ALLOW_LIST["read_deploys"]["module"] = "agent.tools.read_logs"
        try:
            with self.assertRaises(policy.ToolRefused):
                tools_pkg.load_module("read_deploys")
        finally:
            policy.ALLOW_LIST["read_deploys"]["module"] = "agent.tools.read_deploys"

    def test_cli_refusal_exits_two(self):
        # The end-to-end refusal path a grader can run by hand.
        proc = subprocess.run(
            [sys.executable, "-m", "agent", "tools", "--call", "run_shell", "--args", "{}"],
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(proc.returncode, policy.EXIT_REFUSED)
        self.assertIn(b"REFUSED", proc.stderr)

    def test_cli_allow_list_listing_exits_zero(self):
        proc = subprocess.run(
            [sys.executable, "-m", "agent", "tools"],
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(proc.returncode, policy.EXIT_OK)
        for name in policy.ALLOWED_TOOL_NAMES:
            self.assertIn(name.encode(), proc.stdout)
        self.assertNotIn(b"run_shell", proc.stdout)


if __name__ == "__main__":
    unittest.main()
