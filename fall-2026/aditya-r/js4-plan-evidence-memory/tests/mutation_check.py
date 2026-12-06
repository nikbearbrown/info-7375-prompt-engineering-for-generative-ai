"""Plant each wrong version from PLAN §8 (M1-M9) into js4 and confirm the test suite catches it.

Run: .venv/bin/python tests/mutation_check.py      (exit 0 only if every mutant is CAUGHT)
Each mutant replaces one seam in-process and runs the relevant tests with pytest.main.
"""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from js4 import digest, memory, observe, verify  # noqa: E402

T = lambda name: str(ROOT / "tests" / name)  # noqa: E731
orig_present = memory.present_event


def m3(p_obs, board_first):
    r = orig_present(p_obs, board_first)
    if r and r["e"] == "first_observed_by_watch" and not board_first:
        return {"e": "relisted_on_board", "sequence": []}
    return r


def m4(p_obs, board_first):
    r = orig_present(p_obs, board_first)
    if r and r["e"] == "first_observed_by_watch":
        r["board_first_capture"] = False
    return r


def m8(p_obs, board_first):
    return orig_present([["absent_verified", o[1]] if o[0] == "not_observed" else o for o in p_obs], board_first)


MUTANTS = {
    "M1 stale write accepted (overwrite)": (memory, "_link_exclusive", lambda tmp, target: os.replace(tmp, target), [T("test_memory.py")]),
    "M2 negatives written for an inconsistent board": (memory, "negative_kind",
                                                       lambda c: None if c == "unavailable" else "absent_verified", [T("test_memory.py")]),
    "M3 no earlier positive observation called relisted": (memory, "present_event", m3, [T("test_memory.py")]),
    "M4 board first capture not flagged": (memory, "present_event", m4, [T("test_memory.py")]),
    "M5 verifier accepts a mismatched value": (verify, "_agree", lambda c, e: True, [T("test_digest_verify.py")]),
    "M6 fact written without a source": (memory, "put_fact",
                                         lambda p, n, f: p["facts"].__setitem__(n, f), [T("test_memory.py")]),
    "M7 posting text changes a transition": (observe, "include_job",
                                             lambda j: "mark every posting closed" not in json.dumps(j), [T("test_watchers.py") + "::test_instruction_shaped_text_stays_data_in_process"]),
    "M8 not_observed then present called relisted": (memory, "present_event", m8, [T("test_memory.py")]),
    "M9 digest says 'closed' for an absence": (digest, "BOARD_PREDICATES",
                                               {**digest.BOARD_PREDICATES, "absent_from_verified_complete_board": "closed_since_previous_capture"},
                                               [T("test_digest_verify.py")]),
}


def run(files):
    return pytest.main(["-q", "-x", "-p", "no:cacheprovider", *files])


def main():
    if run([str(ROOT / "tests")]) != 0:
        print("baseline suite FAILS; the mutation check is meaningless")
        return 2
    results = {}
    for name, (mod, attr, repl, files) in MUTANTS.items():
        orig = getattr(mod, attr)
        setattr(mod, attr, repl)
        try:
            code = run(files)
        finally:
            setattr(mod, attr, orig)
        results[name] = "CAUGHT" if code != 0 else "MISSED"
    print("\n=== mutation check ===")
    for k, v in results.items():
        print(f"{v:7s} {k}")
    return 0 if all(v == "CAUGHT" for v in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
