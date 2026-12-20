"""Count which step stops the losing copy in case 11, over N fixture races (review finding R6).

python3 tools/count_race_branches.py [real|noread] [N]

real    the gate as it is: the losing copy is stopped either by the gate's read of the ledger ("already
        used (single use, case 10)") or by the atomic O_CREAT|O_EXCL create ("the single-use ledger already
        holds it")
noread  the gate's read switched off, so only the atomic create can stop a copy

FIXTURE data in temporary folders; every approver is SIMULATED. The two count files in evidence/js5/
(race-branch-count, race-noread-count) were made at 20:02 and 20:15 EST on 2026-12-13 by inline Python with this
same logic; this script was written afterwards, at a grading run's request, so the counts can be repeated."""
import collections
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from tests import js5_fixtures as fx  # noqa: E402
from tests.test_js5_gate_predictions import race  # noqa: E402


def main(impl="real", n=15):
    counts = collections.Counter()
    for _ in range(n):
        tmp = tempfile.mkdtemp(prefix="js5-count-")
        try:
            st = fx.make_state(tmp)
            p = fx.make_proposal(3)
            st.freeze(p)
            d = fx.make_decision(p)
            st.append_decision(d)
            results, rows = race(tmp, p, d, impl=impl)
            losers = [r for r in results if r["status"] == "INVALID"]
            if not losers:
                branch = "no copy was stopped"
            elif "single-use ledger already holds it" in losers[0]["reasons"][0]:
                branch = "the atomic create decided"
            else:
                branch = "the gate's read of the ledger decided"
            counts[(branch, len(rows))] += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{n} races of case 11 (impl {impl}, FIXTURE data):")
    for (branch, rows), k in sorted(counts.items()):
        print(f"  {k:2d} x {branch}; tracker rows {rows}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "real", int(sys.argv[2]) if len(sys.argv) > 2 else 15)
