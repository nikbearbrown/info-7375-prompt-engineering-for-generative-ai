"""Plant Ch13 L211's three wrong versions into the gate, one at a time, and run the gate tests against each.
The gate is finished only if every wrong version makes at least one test fail (APPROVAL.md §8).

  python3 -I scripts/wrong_versions.py
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from js5 import canon, gate  # noqa: E402


def wv1_named_fields(proposal):
    """WV1: fingerprint only the six action fields plus items (an added 'environment' key is ignored)."""
    keep = ("action", "target", "reason", "effects", "evidence", "rollback", "items")
    return canon.sha256_bytes(canon.canonical({k: proposal.get(k) for k in keep}))


_real_precheck = gate.precheck


def wv2_truthy(decision, now, *, revoked, used, allow_simulated=False):
    """WV2: `if decision['approved']:` instead of `is True`, so the string 'no' approves.
    Planted into gate.precheck (since 2026-12-14 the predicate's network-free conditions live there)."""
    if decision is not None and decision.get("approved") and decision.get("outcome") == "approve":
        decision = {**decision, "approved": True}
    return _real_precheck(decision, now, revoked=revoked, used=used, allow_simulated=allow_simulated)


def wv3_check_then_mark(root, decision_id, note):
    """WV3: check, then mark, in two steps (no O_EXCL): two racing workers can both pass."""
    p = gate.consumed_path(root, decision_id)
    if p.exists():
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    import time; time.sleep(0.05)          # widen the window the way a slow disk would
    p.write_text("{}")
    return True


PLANTS = {"WV1 fingerprint over named fields": ("canon", "fingerprint", wv1_named_fields),
          "WV2 truthiness on approved": ("gate", "precheck", wv2_truthy),
          "WV3 check-then-mark consumption": ("gate", "consume", wv3_check_then_mark)}


def run_one(name):
    mod_name, attr, fn = PLANTS[name]
    mod = {"canon": canon, "gate": gate}[mod_name]
    real = getattr(mod, attr)
    setattr(mod, attr, fn)
    os.environ["JS5_WRONG_VERSION"] = name     # the race test's spawned workers re-plant WV3 from this
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_gate")
        r = unittest.TestResult()
        suite.run(r)
        failed = sorted({t.id().split(".")[-1] for t, _ in r.failures + r.errors})
        return r.testsRun, failed
    finally:
        setattr(mod, attr, real)
        os.environ.pop("JS5_WRONG_VERSION", None)


if __name__ == "__main__":
    ok = True
    for name in PLANTS:
        ran, failed = run_one(name)
        caught = bool(failed)
        ok &= caught
        print(f"{name}: {'CAUGHT' if caught else 'NOT CAUGHT'} ({len(failed)}/{ran} gate tests fail: {', '.join(failed) or '-'})")
    print("all three wrong versions caught" if ok else "THE GATE IS NOT FINISHED: a wrong version passed every test")
    sys.exit(0 if ok else 1)
