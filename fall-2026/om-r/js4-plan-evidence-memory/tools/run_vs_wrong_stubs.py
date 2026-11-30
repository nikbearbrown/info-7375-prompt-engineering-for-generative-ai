"""Run tests/test_checks.py with each wrong stub swapped in for the real
check. Each stub must make at least one test FAIL; a stub that passes every
test means the tests do not pin that behavior.

    python3 tools/run_vs_wrong_stubs.py
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import checks, wrong_stub_checks as w  # noqa: E402

ok = True
for real, wrong in [("check_live", w.check_live_wrong), ("check_pay", w.check_pay_wrong),
                    ("check_location", w.check_location_wrong)]:
    with mock.patch.object(checks, real, wrong):
        suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_checks")
        res = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
    if res.testsRun < 10 or res.errors:
        print(f"HARNESS ERROR for {real}: ran {res.testsRun} tests, {len(res.errors)} errors - not a valid result")
        for t, tb in res.errors[:1]:
            print(tb)
        sys.exit(2)
    failed = [t.id().split(".")[-1] for t, _ in res.failures]
    print(f"{real} -> {wrong.__name__}: {len(failed)} of {res.testsRun} tests fail: {failed}")
    ok &= bool(failed)
print("ALL WRONG STUBS CAUGHT" if ok else "SOME WRONG STUB PASSED EVERY TEST")
sys.exit(0 if ok else 1)
