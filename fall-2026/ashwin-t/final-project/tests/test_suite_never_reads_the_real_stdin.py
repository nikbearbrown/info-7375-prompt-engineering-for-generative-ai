"""No test may depend on whether the suite was launched from a terminal.

Found 2026-12-20, by a person rather than by anything in this repository.
Pavithra Prasad ran ``python3 -m unittest`` from a real terminal on her own
Mac.  The run stopped at ``Your name:`` and waited.  She pressed Enter and it
finished ``OK`` in 76 seconds.

The cause was one line in ``tests/test_gate.py``:
``ApproveTests.test_cli_refuses_without_a_tty_with_exit_code_two`` drove
``gate.main(["approve", ...])`` without controlling ``sys.stdin``, on the
assumption -- written in a comment -- that "under the test runner [stdin] is
not a terminal".  That is true under a pipe, which is how CI and every run on
the build machine launched it, and false in a shell.

Two separate defects, and both matter:

1. **The suite blocked.**  A test suite that waits for a human has no business
   being called a test suite, and on a stranger's machine it looks like a
   hang.

2. **It passed for the wrong reason.**  Pressing Enter sends an empty
   approver.  The gate refuses that as ``no_approver`` and exits 2 -- the same
   exit code as ``not_a_tty``.  The test asserted only the code, so it
   reported success while never reaching the branch it is named after.  The
   fix asserts the reason.

``agent/gate.py`` is inside ``freeze-1-2026-12-18`` and was not touched: the
gate was right both times.  The test was wrong.

This file is the ratchet.  It is a source check, in the same spirit as
``tests/test_suite_is_discoverable.py``: the condition it guards cannot be
observed from inside a run that is already blocked.
"""

import ast
import os
import re
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TESTS_DIR)

#: A call that drives the gate CLI's interactive command.  ``approve`` is the
#: only gate command that reads stdin, so it is the only one that can block.
DRIVES_CLI_APPROVE = re.compile(r"""main\(\s*\[\s*["']approve["']""")

#: Splitting on this gives one chunk per method, each starting with its name.
METHOD_SPLIT = re.compile(r"\n    (?:async )?def ")


def _test_modules():
    for name in sorted(os.listdir(TESTS_DIR)):
        if name.startswith("test_") and name.endswith(".py"):
            yield name, os.path.join(TESTS_DIR, name)


class NoTestDependsOnTheLaunchingShell(unittest.TestCase):
    def test_every_cli_approve_call_controls_stdin_explicitly(self):
        """Driving the approve CLI without replacing ``sys.stdin`` is the bug."""
        offenders = []
        for name, path in _test_modules():
            if name == os.path.basename(__file__):
                continue
            with open(path, encoding="utf-8") as handle:
                source = handle.read()
            for chunk in METHOD_SPLIT.split(source)[1:]:
                if not DRIVES_CLI_APPROVE.search(chunk):
                    continue
                if "sys.stdin" not in chunk:
                    offenders.append("%s::%s" % (name, chunk.split("(")[0]))
        self.assertEqual(
            offenders,
            [],
            "these tests drive the gate's approve CLI without replacing "
            "sys.stdin, so their result depends on whether the suite was "
            "launched from a terminal: %s" % ", ".join(offenders),
        )

    def test_the_tty_refusal_is_asserted_by_reason_and_not_only_by_exit_code(self):
        """Exit 2 is shared by every refusal; the reason is the evidence."""
        with open(os.path.join(TESTS_DIR, "test_gate.py"), encoding="utf-8") as handle:
            source = handle.read()
        chunks = [
            chunk
            for chunk in METHOD_SPLIT.split(source)[1:]
            if chunk.startswith("test_cli_refuses_without_a_tty_with_exit_code_two")
        ]
        self.assertEqual(len(chunks), 1, "the CLI tty test was renamed or removed")
        self.assertIn(
            '"not_a_tty"',
            chunks[0],
            "the CLI tty test must assert the logged refusal reason, not just "
            "the exit code -- no_approver, window_expired, fingerprint_mismatch "
            "and approval_spent all exit 2 as well",
        )

    def test_the_gate_still_refuses_to_use_builtin_input(self):
        """``input()`` would read the real stdin and reintroduce the whole class.

        Parsed rather than grepped: ``_prompt``'s own docstring says *"input()
        is deliberately not used"*, and a regex cannot tell that sentence from
        a call.  The first draft of this test could not, and failed on the
        docstring that proves the point.

        ``agent/gate.py`` is frozen, so this asserts rather than fixes.  If a
        future unfreeze changes it, this fails first.
        """
        path = os.path.join(PROJECT_ROOT, "agent", "gate.py")
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        calls = [
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "input"
        ]
        self.assertEqual(
            calls,
            [],
            "agent/gate.py must read from an injected stream, never builtin "
            "input(); found a call at line(s) %s" % calls,
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
