"""Run tests/test_boundary.py against two WRONG sanitizers (no-op; naive raw-string replace).
Errors are not counted as catches (FRICTIONAL entry 2)."""
import sys, unittest, io
sys.dont_write_bytecode = True
sys.path.insert(0, ".")
from js4 import boundary
REAL = boundary.sanitize_posting
def noop(p): return dict(p)
def naive_raw_replace(p):
    q = dict(p)
    for f in ("title", "content"):
        q[f] = (q.get(f) or "").replace("</posting>", "").replace("<posting>", "")
    return q
for name, stub in [("noop", noop), ("naive_raw_replace", naive_raw_replace)]:
    boundary.sanitize_posting = stub
    buf = io.StringIO()
    r = unittest.TextTestRunner(stream=buf, verbosity=0).run(
        unittest.defaultTestLoader.loadTestsFromName("tests.test_boundary"))
    failed = sorted(t.id().split(".")[-1] for t, _ in r.failures)
    print(f"{name}: run={r.testsRun} failures={len(r.failures)} errors={len(r.errors)} caught={'YES' if r.failures and not r.errors else 'NO (errors do not count)' if r.errors else 'NO'}")
    for t in failed: print("   failed:", t)
boundary.sanitize_posting = REAL
