"""Deliberately wrong versions: does the test suite catch them? (Chapter 15: "a wrong version your checks must catch")

Each mutation disables one safeguard in a temporary copy of the repo, then runs the
T01-T50 suite. A mutation the suite does not catch means the tests are too weak.

  python3 tools/mutation_check.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MUTATIONS = [
    ("number check off", "productlens/checks.py", "    if missing:\n", "    if False:\n"),
    ("quote check off", "productlens/checks.py", "    if norm_ws(quote) not in excerpt:\n", "    if False:\n"),
    ("gate hash not compared", "productlens/gates.py", "    if seen_hash != current:\n", "    if False:\n"),
    ("approval never expires", "productlens/gates.py", '    if (now or now_utc()) > parse_iso(record["expires"]):\n', "    if False:\n"),
    ("critical issues don't block", "productlens/gates.py", "    if gate != 2:\n        return []\n", "    if True:\n        return []\n"),
    ("budget never exhausted", "productlens/budget.py", "        if reason:\n            raise BudgetExhausted(reason)\n", "        if False:\n            raise BudgetExhausted(reason)\n"),
    ("unapproved sources readable", "productlens/policy.py", "        if source_id not in self.approved:\n", "        if False:\n"),
    ("export with stale approval (the contract's wrong version)", "productlens/loop.py", "        if problem:\n            self.log(\"export_refused\"", "        if False:\n            self.log(\"export_refused\""),
    ("evaluator failure read as a pass", "productlens/loop.py", '"severity": "critical", "kind": "evaluator_failed"', '"severity": "minor", "kind": "evaluator_failed"'),
    ("labels trusted from the model", "productlens/checks.py", '        c["status"] = final\n', '        c["status"] = proposed\n'),
    ("exports drop credit and licence (added 2026-12-19)", "productlens/loop.py", '"sources": [public_view(s, EXPORT_FIELDS) for s in self.scenario["sources"]],', '"sources": [public_view(s) for s in self.scenario["sources"]],'),
    ("spelled-out percentages ignored (added 2026-12-19)", "productlens/checks.py", "    for m in NUMBER.finditer(spelled_to_digits(text)):\n", "    for m in NUMBER.finditer(text or \"\"):\n"),
]


def run_case(name, rel, old, new):
    tmp = Path(tempfile.mkdtemp(prefix="pl-mut-"))
    try:
        for d in ("productlens", "tests", "corpus"):  # corpus: tests that load a real scenario (S01 fixtures)
            shutil.copytree(ROOT / d, tmp / d)
        if rel is None:  # control: the unmutated copy must pass, so a "catch" is never a broken sandbox
            proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=tmp,
                                  capture_output=True, text=True, timeout=300)
            return name, "passes" if proc.returncode == 0 else "SANDBOX BROKEN:\n" + proc.stderr[-2000:]
        target = tmp / rel
        src = target.read_text()
        if src.count(old) != 1:
            return name, "MUTATION DID NOT APPLY"
        text = src.replace(old, new)
        target.write_text(text)
        proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=tmp,
                              capture_output=True, text=True, timeout=300)
        failed = [l.split("(")[0].replace("FAIL: ", "").replace("ERROR: ", "").strip()
                  for l in proc.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))]
        return name, ("caught by " + ", ".join(sorted(set(failed)))) if proc.returncode else "NOT CAUGHT"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    control = run_case("unmutated copy (control)", None, None, None)
    print(f"- {control[0]}: {control[1]}")
    if control[1] != "passes":
        return 1
    results = [run_case(*m) for m in MUTATIONS]
    for name, outcome in results:
        print(f"- {name}: {outcome}")
    missed = [n for n, o in results if not o.startswith("caught")]
    print(f"\n{len(results) - len(missed)}/{len(results)} wrong versions caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
