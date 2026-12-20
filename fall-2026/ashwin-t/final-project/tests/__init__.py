"""Test package.

This file is not ceremony. Without it, `python3 -m unittest` -- the bare command
CONTRACT.md 7 tells a reader to run -- discovers nothing on Python 3.9 and prints:

    Ran 0 tests in 0.000s
    OK

exit code 0. A green pass that ran no tests is worse than a red failure: it tells
a reviewer the suite is fine while showing them nothing. Found 2026-12-14 by the
evaluation workstream; `tests/test_suite_is_discoverable.py` now fails if the
discovery count ever collapses again.
"""
