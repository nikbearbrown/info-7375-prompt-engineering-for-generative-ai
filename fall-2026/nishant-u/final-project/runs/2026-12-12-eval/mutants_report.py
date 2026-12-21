"""B6 record (audit, 2026-12-12): run each of APPROVAL.md's six wrong versions (tests/js5_mutants.py) against
its check in tests/test_js5_mutants.py, and print one line per check on the real gate and one per mutant.
Same logic as the unittest, with each case named in the output.

    python runs/2026-12-12-eval/mutants_report.py > runs/2026-12-12-eval/mutants-report.txt
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests import test_js5_mutants as t  # noqa: E402


def run(check):
    try:
        check()
        return "passes"
    except AssertionError as e:
        return f"FAILS ({str(e).splitlines()[0][:80]})"
    finally:
        while t._ROOTS:
            shutil.rmtree(t._ROOTS.pop(), ignore_errors=True)


caught = 0
for name, mutant, check in t.CASES:
    real = run(check)
    with mutant():
        wrong = run(check)
    ok = real == "passes" and wrong.startswith("FAILS")
    caught += ok
    print(f"{name}: real gate -> {real}; wrong version -> {wrong}; {'CAUGHT' if ok else 'NOT CAUGHT'}")
print(f"{caught} of {len(t.CASES)} wrong versions caught")
