"""Wrong versions of the gate that the tests must catch (Chapter 15: "a wrong version your checks must catch").

    python3 tests/run_mutants.py

Each mutant changes ONE thing in a temp copy of the folder; the test suite must then FAIL (the mutant is KILLED).
A control (no change) must PASS first, or the run means nothing. Offline, about 10 s.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
JS5 = os.path.dirname(HERE)

MUTANTS = [
    ("M1 fingerprint ignores item content", "js5/proposal.py",
     'return canon.sha256({k: p[k] for k in ("schema", "action", "scope", "expires_utc", "items")})',
     'return canon.sha256({k: p[k] for k in ("schema", "action", "scope", "expires_utc")} | {"items": [i["key"] for i in p["items"]]})'),
    ("M2 the FIRST decision wins, not the latest", "js5/gate.py",
     "latest = mine[-1] if mine else None", "latest = mine[0] if mine else None"),
    ("M3 the never-list is not consulted", "js5/gate.py",
     "    if not n or n.lower() in {x.lower() for x in cfg.get(\"never_approvers\", [])}:",
     "    if not n:"),
    ("M4 the recheck trusts the proposal's own liveness", "js5/gate.py",
     '            r = recheck_result.get(it["key"]) or {"status": "unknown", "why": "no recheck row"}',
     '            r = dict(it["liveness"], status="live")'),
    ("M5 expiry ignores the oldest observation", "js5/proposal.py",
     'parse_utc(oldest) + dt.timedelta(hours=cfg["live_fact_expires_hours"]))',
     'parse_utc(now) + dt.timedelta(hours=cfg["live_fact_expires_hours"]))'),
    ("M6 a missing decision is not reported (A1 silent)", "js5/gate.py",
     '        fire("A1-decision", "DEFERRED", "no decision for this proposal"',
     '        (lambda *a: None)("A1-decision", "DEFERRED", "no decision for this proposal"'),
    ("M7 escalation outranks refusal", "js5/gate.py",
     'VERDICTS = ("REFUSED", "ESCALATED", "DEFERRED", "APPROVED")',
     'VERDICTS = ("ESCALATED", "REFUSED", "DEFERRED", "APPROVED")'),
    ("M8 decide does not need a terminal", "js5/gate.py",
     "    if not tty:\n", "    if False:\n"),
    ("M9 the attention budget is not applied", "js5/proposal.py",
     "    waiting = [i[\"key\"] for i in items[budget:]]\n    items = sorted(items[:budget], key=lambda i: i[\"key\"])",
     "    waiting = []\n    items = sorted(items, key=lambda i: i[\"key\"])"),
    ("M10 the register accepts retention_days=True", "js5/register.py",
     "if type(d) is not int or d < 0:", "if not isinstance(d, int) or d < 0:"),
]


def run_tests(folder):
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=folder,
                       capture_output=True, text=True, timeout=300)
    last = (r.stderr.strip().splitlines() or [""])[-1]
    return r.returncode == 0, last


def copy(dst):
    for d in ("js3", "js4", "js5", "tests", "config", "register", "persona", "filter"):
        shutil.copytree(os.path.join(JS5, d), os.path.join(dst, d), ignore=shutil.ignore_patterns("__pycache__"))


def main():
    tmp = tempfile.mkdtemp(prefix="js5-mut-")
    try:
        ctl = os.path.join(tmp, "control")
        copy(ctl)
        ok, last = run_tests(ctl)
        print(f"control (no change): {'PASS' if ok else 'FAIL'}  {last}")
        if not ok:
            print("the control failed: the mutant results would mean nothing")
            return 2
        killed = 0
        for name, rel, old, new in MUTANTS:
            d = os.path.join(tmp, name.split()[0])
            copy(d)
            p = os.path.join(d, rel)
            s = Path(p).read_text(encoding="utf-8")
            if s.count(old) != 1:
                print(f"{name}: NOT APPLIED (the original text was not found exactly once)")
                continue
            Path(p).write_text(s.replace(old, new), encoding="utf-8")
            ok, last = run_tests(d)
            killed += not ok
            print(f"{name}: {'KILLED' if not ok else 'SURVIVED'}  {last}")
        print(f"{killed}/{len(MUTANTS)} killed")
        return 0 if killed == len(MUTANTS) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
