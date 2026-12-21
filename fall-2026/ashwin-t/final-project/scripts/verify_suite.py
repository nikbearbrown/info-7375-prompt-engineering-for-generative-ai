#!/usr/bin/env python3
"""Verify, from OUTSIDE the test suite, that the suite actually ran.

WHY THIS IS NOT A TEST
----------------------
On 2026-12-14 `tests/__init__.py` was missing and `python3 -m unittest` printed:

    Ran 0 tests in 0.000s
    OK                       # exit code 0

A guard was added at `tests/test_suite_is_discoverable.py`. Ashwin's independent
reviewer then pointed out the obvious flaw: that guard lives inside the suite it
is meant to protect. If discovery collapses, the guard is not discovered either,
so it cannot fire. It defends against every cause of a zero count except the one
that actually happened.

So this file is a separate program. It runs the suite as a subprocess, reads the
count out of the real output, and fails if the count is zero, missing, or far
below what the project should have. It does not import the tests, and it works
even when discovery is completely broken.

WHAT THIS STILL DOES NOT CATCH
------------------------------
The floor is a collapse detector, not a completeness check. Ashwin, 2026-12-19:

    "The minimum threshold of 200 would still allow a substantial reduction
     from the current 962 tests."

That is correct and it is a real limit. A change that deleted two thirds of the
suite would leave ~320 tests, clear the floor, and print OK. The floor was set
low on purpose -- it is meant to fire when discovery breaks, not whenever
somebody legitimately removes a test -- but "low on purpose" and "weak" are the
same property described twice, and the second description is the honest one.

What would be stronger, and is NOT implemented here: pinning the per-module test
counts, so a collapse in any one file is caught even while the total stays high;
or comparing against the count recorded at the freeze and requiring a deliberate
update when it drops. Either turns this from a floor into a ratchet. Deferred
until after the held-out run on Ashwin's instruction, because changing what
counts as a passing suite in the middle of an evaluation is exactly the kind of
mid-flight change the freeze exists to prevent.

USAGE
    python3 scripts/verify_suite.py              # checks the default invocations
    python3 scripts/verify_suite.py --min 300    # override the floor

Exit code 0 when every invocation ran a plausible number of tests and passed;
1 otherwise, with the reason on stderr.
"""

import argparse
import os
import re
import subprocess
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The suite stood at 378 on 2026-12-16. The floor is deliberately well below that:
# this exists to catch a COLLAPSE, not to break whenever a test is removed.
DEFAULT_MINIMUM = 200

# Both forms a reader might type. The bare one is what CONTRACT section 7 documents,
# and it is the one that silently broke.
INVOCATIONS = [
    ("bare", [sys.executable, "-m", "unittest"]),
    ("discover", [sys.executable, "-m", "unittest", "discover", "-s", "tests"]),
]

RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)


def run_one(label, argv, minimum):
    """Run one invocation. Returns (ok, message)."""
    try:
        proc = subprocess.run(
            argv, cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=900,
            # A stray PYTHONPATH changes discovery behaviour, so the check runs in a
            # clean one. A grader with PYTHONPATH set should still get our result.
            env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"},
        )
    except subprocess.TimeoutExpired:
        return False, "%s: timed out after 900s" % label
    except OSError as exc:
        return False, "%s: could not run %s (%s)" % (label, " ".join(argv), exc)

    output = (proc.stdout or "") + (proc.stderr or "")
    match = RAN.search(output)

    if match is None:
        return False, ("%s: no 'Ran N tests' line in the output at all. The suite did not "
                       "run. Exit code was %d.\n--- output ---\n%s"
                       % (label, proc.returncode, output[-2000:]))

    count = int(match.group(1))

    if count == 0:
        return False, ("%s: RAN ZERO TESTS and exited %d. This is the 2026-12-14 failure: a "
                       "green pass that checked nothing. Check that tests/__init__.py exists."
                       % (label, proc.returncode))

    if count < minimum:
        return False, ("%s: ran only %d tests, below the floor of %d. Either a large part of "
                       "the suite stopped being discovered, or the floor needs revising "
                       "deliberately." % (label, count, minimum))

    if proc.returncode != 0:
        return False, ("%s: ran %d tests but exited %d — the suite is red.\n--- output ---\n%s"
                       % (label, count, proc.returncode, output[-2000:]))

    return True, "%s: ran %d tests, passed" % (label, count)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--min", type=int, default=DEFAULT_MINIMUM,
                        help="minimum plausible test count (default %d)" % DEFAULT_MINIMUM)
    args = parser.parse_args(argv)

    print("verifying the suite from outside it, in %s" % PROJECT_ROOT)
    failures = []
    for label, invocation in INVOCATIONS:
        ok, message = run_one(label, invocation, args.min)
        print(("  ok   " if ok else "  FAIL ") + message.splitlines()[0])
        if not ok:
            failures.append(message)

    if failures:
        sys.stderr.write("\n" + "\n\n".join(failures) + "\n")
        sys.stderr.write("\nverify_suite: FAILED (%d of %d invocations)\n"
                         % (len(failures), len(INVOCATIONS)))
        return 1

    print("verify_suite: OK (%d invocations, floor %d)" % (len(INVOCATIONS), args.min))
    return 0


if __name__ == "__main__":
    sys.exit(main())
