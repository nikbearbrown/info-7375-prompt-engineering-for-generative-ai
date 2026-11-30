"""Run tests/test_store.py with js4.store.VersionedStore replaced by each wrong
store. Each must make at least one test FAIL (errors don't count).

    python3 tools/store_vs_wrong_stubs.py
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import store, wrong_stub_store as w  # noqa: E402

ok = True
for cls in (w.NoLockStore, w.LastWriterWinsStore):
    with mock.patch.object(store, "VersionedStore", cls):
        suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_store")
        res = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
    if res.testsRun < 7 or res.errors:
        print(f"HARNESS ERROR for {cls.__name__}: ran {res.testsRun}, errors {len(res.errors)}")
        for _, tb in res.errors[:1]:
            print(tb)
        sys.exit(2)
    failed = [t.id().split(".")[-1] for t, _ in res.failures]
    print(f"{cls.__name__}: {len(failed)} of {res.testsRun} tests fail: {failed}")
    ok &= bool(failed)
print("ALL WRONG STORES CAUGHT" if ok else "SOME WRONG STORE PASSED EVERY TEST")
sys.exit(0 if ok else 1)
