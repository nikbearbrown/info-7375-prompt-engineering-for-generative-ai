"""One copy of the agent in the case-11 race (two copies, one yes), run as its own process.

  python3 tests/js5_race_worker.py <state-root> <proposal.json> <decision-id> <barrier-dir> <n> <real|w3|noread> <now-iso>

It loads the recorded decision, waits at a file barrier until all n copies are ready, then calls the
gate's act (real), the gate's act with its read of the ledger switched off (noread, review finding R6),
or the wrong version W3 (a check-then-mark ledger in two steps). It prints one JSON
line with the verdict. A copy that waits more than 30 seconds stops with exit 3, so a missing
partner cannot hang it."""
import datetime as dt
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from js5 import gate, state as js5state  # noqa: E402
from tests import js5_wrong_versions  # noqa: E402

BARRIER_TIMEOUT = 30


def main(argv):
    root, pfile, decision_id, barrier, n, impl, now = argv
    st = js5state.State(pathlib.Path(root))
    prop = json.loads(pathlib.Path(pfile).read_text())
    decision = st.find_decision(decision_id)
    now = dt.datetime.fromisoformat(now)
    barrier, n = pathlib.Path(barrier), int(n)
    me = f"{os.getpid()}-{time.monotonic_ns()}"
    (barrier / f"ready-{me}").write_text(me)
    start = time.monotonic()
    while len(list(barrier.glob("ready-*"))) < n:
        if time.monotonic() - start > BARRIER_TIMEOUT:
            print(json.dumps({"pid": os.getpid(), "status": "defer: barrier timed out"}))
            return 3
        time.sleep(0.002)
    if impl == "noread":
        # Review finding R6 (added after the review, on Shreyash's request): switch off the gate's read of
        # the ledger, so both copies pass the predicate and only the atomic O_CREAT|O_EXCL create can stop one.
        st.used = lambda did: False
    act = js5_wrong_versions.act_check_then_mark if impl == "w3" else gate.act
    v = act(prop, decision, now, st)
    print(json.dumps({"pid": os.getpid(), "impl": impl, "status": v.status, "reasons": v.reasons}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
