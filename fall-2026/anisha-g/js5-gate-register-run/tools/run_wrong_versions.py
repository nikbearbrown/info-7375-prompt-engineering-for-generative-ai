"""Plant one deliberate bug at a time into js5/gate.py (in a fresh process) and run the gate tests; each must FAIL.
Usage: python3 tools/run_wrong_versions.py"""
import subprocess, sys
CASES = [
 ("anyone may approve",            "APPROVERS = {\"Anisha\"}", "APPROVERS = {\"Anisha\", \"Claude\"}"),
 ("no expiry",                     "EXPIRY = timedelta(hours=24)", "EXPIRY = timedelta(days=3650)"),
 ("fingerprint ignores location",  "for k in (\"id\", \"title\", \"location\", \"text\")", "for k in (\"id\", \"title\", \"text\")"),
 ("whitespace not normalised",     "return re.sub(r\"\\s+\", \" \", s or \"\").strip()", "return s or \"\""),
 ("stale live check accepted",     "LIVE_MAX_AGE = timedelta(hours=2)", "LIVE_MAX_AGE = timedelta(days=30)"),
 ("unknown counts as live",        "elif chk[\"result\"] != \"live\":", "elif chk[\"result\"] not in (\"live\", \"unknown\"):"),
 ("no work-authorization check",   "m = work_auth_mention(by_id[pid].get(\"text\") or \"\")", "m = None"),
 ("equal-opportunity not ignored", "if m and not EEO.search(sentence):", "if m:"),
 ("must-skip list ignored",        "if pid in must_skip:", "if False:"),
 ("queue beyond 5 auto-approved",  "status.update({pid: \"DEFER\" for pid in pending})", "status.update({pid: decision for pid in pending})"),
]
CHILD = r'''
import sys, types, unittest
src = open("js5/gate.py").read(); a, b = sys.argv[1], sys.argv[2]
assert src.count(a) == 1, "pattern not found: " + a
import js5; m = types.ModuleType("js5.gate"); exec(compile(src.replace(a, b), "js5/gate.py(wrong)", "exec"), m.__dict__)
sys.modules["js5.gate"] = m; js5.gate = m
r = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(unittest.defaultTestLoader.loadTestsFromNames(["tests.test_gate", "tests.test_gate_regression"]))
print(len(r.failures) + len(r.errors), r.testsRun, " ".join(sorted(t.id().split(".")[-1] for t, _ in r.failures + r.errors)))
'''
caught = 0
for name, a, b in CASES:
    out = subprocess.run([sys.executable, "-c", CHILD, a, b], capture_output=True, text=True)
    if out.returncode: print(f"{name:32s} ERROR {out.stderr.strip()[-200:]}"); continue
    n, tot, *names = out.stdout.strip().split(" ", 2); ok = int(n) > 0; caught += ok
    print(f"{name:32s} {n} of {tot} tests fail -> {'CAUGHT' if ok else 'NOT CAUGHT'}  {names[0] if names else ''}")
print(f"\n{caught} of {len(CASES)} wrong versions caught")
