"""APPROVAL.md §7: drop each wrong version into js5.gate and run the tests. Each must make at least one test fail.

    python3 tools/check_wrong_versions.py
"""

import hashlib
import io
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from js5 import gate  # noqa: E402

REAL = {name: getattr(gate, name) for name in ("fingerprint", "check", "apply_decision", "parse_time")}


def w1_fingerprint_ids_only(proposal):
    return hashlib.sha256(json.dumps([i["id"] for i in proposal["items"]]).encode()).hexdigest()


def w2_truthy_decision(proposal, decision, *a, **k):
    if isinstance(decision, dict) and decision.get("decision") and decision.get("decision") not in ("refuse", "defer"):
        decision = dict(decision, decision="approve")
    return REAL["check"](proposal, decision, *a, **k)


def w3_inclusive_deadline(proposal, decision, recheck, now, *a, **k):
    from datetime import timedelta
    return REAL["check"](proposal, decision, recheck, now - timedelta(seconds=1), *a, **k)  # i.e. now <= expires


def w4_check_then_mark(proposal, decision, recheck, now, state_dir, revoked=()):
    import time
    used = Path(state_dir) / "used"
    used.mkdir(parents=True, exist_ok=True)
    res = REAL["check"](proposal, decision, recheck, now, revoked, used)
    if res["outcome"] != "approve":
        return res
    time.sleep(0.01)  # the gap between check and mark, where a second worker passes
    (used / decision["decision_id"]).write_text("x")
    res["written"] = "approved/x.json"
    (Path(state_dir) / "approved").mkdir(exist_ok=True)
    (Path(state_dir) / "approved" / "x.json").write_text(json.dumps({"apply_later": proposal["items"],
                                                                     "held_for_ogs": []}))
    return res


def w5_deferred_rides_along(proposal, decision, *a, **k):
    if isinstance(decision, dict) and isinstance(decision.get("items"), dict):
        keys = {gate.item_key(i) for i in proposal["items"]}
        decision = dict(decision, items={x: v for x, v in decision["items"].items() if x in keys})
    return REAL["check"](proposal, decision, *a, **k)


WRONG = [("W1 fingerprint over ids only", "fingerprint", w1_fingerprint_ids_only),
         ("W2 decision checked for truthiness", "check", w2_truthy_decision),
         ("W3 deadline compared with <=", "check", w3_inclusive_deadline),
         ("W4 check-then-mark in two steps", "apply_decision", w4_check_then_mark),
         ("W5 deferred 'keep' ignored instead of refused", "check", w5_deferred_rides_along)]


def run_tests():
    import test_gate
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_gate)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return [str(t).split(" ")[0] for t, _ in res.failures + res.errors]


def main():
    base = run_tests()
    print(f"right version: {len(base)} failing tests {base}")
    ok = not base
    for label, name, fn in WRONG:
        setattr(gate, name, fn)
        failed = run_tests()
        setattr(gate, name, REAL[name])
        print(f"{label:<48} -> {len(failed)} failing: {', '.join(failed) or 'NONE (not caught!)'}")
        ok = ok and bool(failed)
    print("\nall wrong versions caught" if ok else "\nNOT all caught")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
