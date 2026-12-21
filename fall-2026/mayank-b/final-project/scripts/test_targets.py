"""Review finding #14 (Mayank's D14): "make each test reach the check it's named for, and confirm it fails on code
that breaks that rule."

Runs each of the three named tests ALONE on a copy of the current code with one deliberate break (the same breaks as
mutations M19-M21), in two versions: OLD (the test as it was at 506c31cf, before the #14 fix) and NEW (the working
tree). A test that still passes on broken code does not test its rule. A result counts only if exactly one test ran.
Usage: python3 -I scripts/test_targets.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD_REF = "506c31cf"
REPO_PATH = "fall-2026/mayank-b/final-project"
CASES = [
    ("tests/test_booking_date_rules.py", ["test_booking_date_inside_a_claim_is_not_used"],
     "claim may carry extra fields (M19)",
     [("source_check/checker.py", "extra = set(claim) - CLAIM_FIELDS", "extra = set()")]),
    ("tests/test_gate_contract.py",
     ["test_edit_is_a_new_draft_checked_from_the_start", "test_old_screen_code_cannot_approve_edited_text"],
     "decide skips the confirm-code compare (M20)",
     [("source_check/gate.py", "if code != fp[:12]:", "if False:")]),
    ("tests/test_gate_contract.py", ["test_tied_to_one_ticket"],
     "release trusts the decision file: no file-vs-log or fingerprint compare (M21)",
     [("source_check/gate.py", "        if changed:\n", "        if False:\n"),
      ("source_check/gate.py", 'if fingerprint(review_view(store, tid, now)) != ev.get("fingerprint"):', "if False:")]),
]


def one(test_text, rel, name, edits):
    if f"def {name}(" not in test_text:
        return "(not in this version)"
    with tempfile.TemporaryDirectory() as tmp:
        for d in ("source_check", "tests", "data", "fixtures", "config"):
            shutil.copytree(ROOT / d, Path(tmp) / d)
        shutil.copy(ROOT / "sourcecheck.py", tmp)
        (Path(tmp) / rel).write_text(test_text)
        for f, old, new in edits:
            src = (Path(tmp) / f).read_text()
            assert old in src, (f, old)
            (Path(tmp) / f).write_text(src.replace(old, new, 1))
        r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "tests", "-t", ".",
                            "-p", Path(rel).name, "-k", name], cwd=tmp, capture_output=True, text=True)
    ran = re.search(r"Ran (\d+) test", r.stderr)
    if not ran or ran.group(1) != "1" or "ImportError" in r.stderr:
        return f"HARNESS ERROR (ran {ran.group(1) if ran else '?'} tests)"
    return "PASSES on broken code (does not test it)" if r.returncode == 0 else "FAILS on broken code (tests it)"


def main():
    bad = 0
    for rel, names, label, edits in CASES:
        old = subprocess.run(["git", "show", f"{OLD_REF}:{REPO_PATH}/{rel}"], capture_output=True, text=True,
                             cwd=ROOT).stdout
        new = (ROOT / rel).read_text()
        print(f"break: {label}")
        for version, text in (("OLD", old), ("NEW", new)):
            for n in names:
                res = one(text, rel, n, edits)
                print(f"   {version} {n}: {res}")
                if version == "NEW" and n != "test_edit_is_a_new_draft_checked_from_the_start" and "FAILS" not in res:
                    bad += 1
    print("\nNEW versions all reach their check" if not bad else f"\n{bad} NEW test(s) still miss their break")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
