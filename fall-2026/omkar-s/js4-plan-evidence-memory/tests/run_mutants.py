"""Planted wrong versions (Ch. 11 and 12): each is one deliberate bug. The test suite must FAIL on each.

    python3 tests/run_mutants.py

A control run (no change) must pass first. Each mutant is applied to a temporary copy of the folder; the
real files are never edited. KILLED = the tests failed (good). SURVIVED = the tests did not notice (bad).
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPY = ("js3", "js4", "tests", "config", "filter", "persona", "plan", "seed", "runs", "PLAN.md")  # runs/: a regression test reads day 2 bytes

MUTANTS = [
    ("M1 no version check (last writer wins)", "js4/memory.py",
     "            if current != base_version:\n", "            if False:\n"),
    ("M2 coordinator retries at the fresh version even when keys overlap", "js4/memory.py",
     "        if overlap:\n            self._set_status(prop, \"needs_review\",", "        if False:\n            self._set_status(prop, \"needs_review\","),
    ("M3 compare OUTSIDE the lock (read, then lock)", "js4/memory.py",
     "        self._acquire()\n        try:\n            if _hook_inside_lock:  # tests only: proves the compare is inside the lock\n"
     "                _hook_inside_lock()\n            current, doc = self.read()\n",
     "        current, doc = self.read()\n        import time as _t\n        _t.sleep(0.3)\n        self._acquire()\n"
     "        try:\n            if _hook_inside_lock:\n                _hook_inside_lock()\n"),
    ("M4 absence from the list is written as gone", "js4/watcher.py",
     "                    f[\"status\"] = {\"value\": \"not_listed_unverified\", \"src\": bsrc,",
     "                    f[\"status\"] = {\"value\": \"gone\", \"src\": bsrc,"),
    ("M5 no board health (an empty or shrunken board is diffed)", "js4/watcher.py",
     "            elif b[\"status\"] == \"empty\" or b[\"count\"] == 0:", "            elif False:"),
    ("M6 C4 does not look the quote up in the source", "js4/checks.py",
     "    if not quote_in_source(q, source_text):", "    if False:"),
    ("M7 C6 ignores prose numbers that were not declared", "js4/checks.py",
     "                problems.append(f\"prose number {v} in {s[:70]!r} is not declared and so not checked\")",
     "                pass"),
    ("M8 Claude replies with unknown keys are accepted", "js4/claude.py",
     "    if extra:\n        probs.append", "    if False:\n        probs.append"),
    ("M9 the canary is not required to be caught", "js4/watcher.py",
     "one_each and all(c[\"result\"] == \"contradicted\" for c in canary)", "one_each"),
    ("M10 per-posting lookups are retried", "js4/collect.py",
     "        resp = get(url, budget.limits[\"request_timeout_seconds\"], budget.limits[\"max_response_bytes\"])\n    except BudgetExhausted as e:\n        return dict(row, status=\"not_checked\"",
     "        resp = get(url, budget.limits[\"request_timeout_seconds\"], budget.limits[\"max_response_bytes\"])\n"
     "        if resp.error_kind:\n            resp = get(url, 30, 10000000)\n    except BudgetExhausted as e:\n        return dict(row, status=\"not_checked\""),
    ("M11 C2 'new' checked against memory itself (always verified)", "js4/checks.py",
     "    if published_utc > prev_board_observed_utc:", "    if True:"),
    ("M12 C5 accepts min and max taken from different stated ranges (Omkar's cards 8-9)", "js4/checks.py",
     "        if any(_near(lo, a) and _near(hi, b) for a, b in ranges):", "        if True:"),
    ("M13 postings left unverified are never looked up again (day 3's finding)", "js4/watcher.py",
     "            queue = kept_today + nl + unver", "            queue = kept_today + nl"),
]


def run_suite(d):
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=d,
                       capture_output=True, text=True, timeout=900)
    tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or [""]
    return r.returncode == 0, tail[0]


def main():
    results = []
    for name, path, old, new in [("CONTROL (no change)", None, None, None)] + MUTANTS:
        d = tempfile.mkdtemp(prefix="js4mut-")
        for x in COPY:
            src = os.path.join(HERE, x)
            (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(d, x))
        if path:
            p = os.path.join(d, path)
            s = open(p, encoding="utf-8").read()
            if old not in s:
                results.append((name, "NOT APPLIED (text not found: fix the mutant)"))
                shutil.rmtree(d)
                continue
            open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))
        ok, tail = run_suite(d)
        shutil.rmtree(d, ignore_errors=True)
        if path is None:
            results.append((name, "PASSED" if ok else f"CONTROL FAILED: {tail}"))
            if not ok:  # say why, then stop: mutant results mean nothing if the unchanged code fails
                print(f"{name:<70} {results[-1][1]}", flush=True)
                break
        else:
            results.append((name, f"SURVIVED ({tail})" if ok else f"KILLED ({tail})"))
        print(f"{results[-1][0]:<70} {results[-1][1]}", flush=True)
    killed = sum(1 for n, r in results if r.startswith("KILLED"))
    print(f"\n{killed}/{len(MUTANTS)} mutants killed")
    return 0 if results and results[0][1] == "PASSED" and killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
