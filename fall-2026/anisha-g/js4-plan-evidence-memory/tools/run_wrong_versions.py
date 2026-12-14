"""Patch in each wrong version, run the WHOLE test suite in a fresh process, expect at least one failure.
Usage: python3 tools/run_wrong_versions.py      (v1.0: wv1, wv2 against one module each; v1.3 §12.6: all 15, whole suite)"""
import subprocess, sys
CASES = [  # (name, module, attribute, replacement "module:name")
    ("wv1 pay matched by substring", "js4.verify", "check_pay", "wrong_versions.wv1_pay_substring:check_pay"),
    ("wv2 any non-404 reply is live", "js4.liveness", "classify", "wrong_versions.wv2_any_reply_is_live:classify"),
    ("wv3 merge: last observation wins", "js4.merge", "merge", "wrong_versions.v13_more:merge_last_wins"),
    ("wv4 gate never suspect", "js4.diff", "board_gate", "wrong_versions.v13_more:gate_never_suspect"),
    ("wv5 diff compares failed boards", "js4.diff", "compute_diff", "wrong_versions.v13_more:diff_compares_failed_boards"),
    ("wv6 store without the revision rule", "js4.memory", "Store.write", "wrong_versions.v13_more:store_write_no_version_check"),
    ("wv7 recount trusts diff.json", "js4.recount", "check", "wrong_versions.v13_more:recount_trusts_diff_file"),
    ("wv8 work-auth ignores negation", "js4.verify", "check_work_auth", "wrong_versions.v13_more:work_auth_no_negation"),
    ("wv9 quote match without normalising", "js4.verify", "quote_in_source", "wrong_versions.v13_more:quote_raw_substring"),
    ("wv10 location by substring", "js4.verify", "check_location", "wrong_versions.v13_more:location_substring"),
    ("wv11 edge check never fires", "js4.diff", "check_edges", "wrong_versions.v13_more:edges_always_hold"),
    ("wv12 merge accepts unknown", "js4.merge", "merge", "wrong_versions.v13_more:merge_accepts_unknown"),
    ("wv13 liveness budget first come", "js4.liveness", "select", "wrong_versions.v13_more:select_first_come"),
    ("wv14 pending never moved", "js4.pending", "replay", "wrong_versions.v13_more:replay_never_moves"),
    ("wv15 no injection markers", "js4.verify", "MARKERS", "wrong_versions.v13_more:NO_MARKERS"),
]
CHILD = r'''
import importlib, sys, unittest
mod, attr, rep = sys.argv[1:4]
m = importlib.import_module(mod); rm, rn = rep.split(":"); r = getattr(importlib.import_module(rm), rn)
if mod == "js4.merge": m._orig_merge = m.merge
if "." in attr:
    cls, a = attr.split("."); setattr(getattr(m, cls), a, r)
else: setattr(m, attr, r)
if mod == "js4.merge":                       # names already imported elsewhere must point at the wrong version too
    for other in ("js4.pending", "js4.run"):
        try: setattr(importlib.import_module(other), "merge", r)
        except Exception: pass
res = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(unittest.defaultTestLoader.discover("tests", top_level_dir="."))
names = sorted({t.id().split(".")[-1] for t, _ in res.failures + res.errors})
print(len(res.failures), len(res.errors), res.testsRun, " ".join(names))
'''
caught = 0
for name, mod, attr, rep in CASES:
    out = subprocess.run([sys.executable, "-c", CHILD, mod, attr, rep], capture_output=True, text=True, cwd=".").stdout.strip()
    f, e, n, *tests = out.split(" ", 3) if out else ("?", "?", "?")
    ok = out and (int(f) + int(e)) > 0; caught += bool(ok)
    print(f"{name:40s} {f} failures, {e} errors of {n} -> {'CAUGHT' if ok else 'NOT CAUGHT'}  {tests[0] if tests else ''}")
print(f"\n{caught} of {len(CASES)} wrong versions caught by the suite")
