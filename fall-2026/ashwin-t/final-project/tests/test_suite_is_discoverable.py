"""The suite must be discoverable by the command the documentation tells people to run.

WHY THIS FILE EXISTS
--------------------
On 2026-12-14 `tests/__init__.py` was missing. The consequence, on Python 3.9:

    $ python3 -m unittest
    Ran 0 tests in 0.000s
    OK                       # exit code 0

Every test in the project still passed when invoked by dotted name, so each
workstream reported a green suite and was telling the truth. But the bare command
in CONTRACT.md section 7 -- the one a grader or a stranger actually types -- ran
nothing and said OK.

That is the project's own failure mode turned on itself. TraceCase exists to tell a
real citation from a fabricated one; a suite that reports success without running is
fabricated evidence that nobody wrote on purpose. A red failure would have been
harmless. A green pass that checked nothing is what does the damage.

So: this file asserts that discovery still finds the suite. If the count ever
collapses, the suite fails loudly instead of passing quietly.
"""

import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)

# Deliberately well below the real count (400+ at the time of writing). This guard is
# for a collapse to zero or near-zero, not a tripwire that fires whenever someone
# removes a test. Raise it only if it ever stops catching a real collapse.
MINIMUM_EXPECTED_TESTS = 100


def _count(suite):
    """Total test cases in a (possibly nested) suite."""
    total = 0
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            total += _count(item)
        else:
            total += 1
    return total


class SuiteIsDiscoverable(unittest.TestCase):
    def test_default_discovery_finds_the_suite(self):
        """`python3 -m unittest` from the project root must find the tests.

        `top_level_dir` is passed explicitly. Without it, discovery infers the top
        level from `sys.path`, and a grader with any `PYTHONPATH` set gets
        `ImportError: Start directory is not importable` -- a failure that has
        nothing to do with this project. Found 2026-12-16 while another workstream
        was building a clock-shift harness; it reproduced at shift zero, so it was
        the PYTHONPATH and not the clock.
        """
        suite = unittest.defaultTestLoader.discover(
            PROJECT_ROOT, pattern="test*.py", top_level_dir=PROJECT_ROOT)
        found = _count(suite)
        self.assertGreaterEqual(
            found, MINIMUM_EXPECTED_TESTS,
            "default discovery found only %d tests. If this is 0 or near it, the "
            "suite is not discoverable and `python3 -m unittest` will print OK "
            "while running nothing. Check that tests/__init__.py still exists."
            % found,
        )

    def test_explicit_discovery_finds_the_suite(self):
        """`python3 -m unittest discover -s tests` must find the same tests."""
        suite = unittest.defaultTestLoader.discover(HERE, pattern="test*.py",
                                                    top_level_dir=PROJECT_ROOT)
        self.assertGreaterEqual(_count(suite), MINIMUM_EXPECTED_TESTS)

    def test_the_tests_package_is_importable(self):
        """The missing __init__.py is the exact thing that broke discovery."""
        self.assertTrue(
            os.path.isfile(os.path.join(HERE, "__init__.py")),
            "tests/__init__.py is missing; bare `python3 -m unittest` will "
            "discover nothing and still exit 0.",
        )


if __name__ == "__main__":
    unittest.main()
