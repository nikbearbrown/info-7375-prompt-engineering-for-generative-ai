"""Run the tests against each wrong version (monkeypatched in), expecting failures. Usage: python3 tools/run_wrong_versions.py"""
import importlib, sys, unittest
sys.path.insert(0, ".")
CASES = [("wrong_versions.wv1_pay_substring", "js4.verify", "check_pay", "tests.test_verify"),
         ("wrong_versions.wv2_any_reply_is_live", "js4.liveness", "classify", "tests.test_policy_liveness")]
for wv, mod, fn, tests in CASES:
    w = importlib.import_module(wv); m = importlib.import_module(mod); orig = getattr(m, fn)
    setattr(m, fn, getattr(w, fn))
    r = unittest.TextTestRunner(verbosity=1, stream=sys.stdout).run(unittest.defaultTestLoader.loadTestsFromName(tests))
    setattr(m, fn, orig)
    print(f"== {wv}: {len(r.failures)} failures, {len(r.errors)} errors -> {'CAUGHT' if (r.failures or r.errors) else 'NOT CAUGHT'}\n")
