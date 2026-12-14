#!/usr/bin/env python3
"""One command for every JS5 check.

Usage (from the repository root): python fall-2026/hsuan-t/js5-gate-register-run/verify.py

Prints one line `<name>: PASS|FAIL|PENDING` per check, then `xfail: N` (the number of
tests pytest reported as xfailed) as the last line. Details go to stderr.
Exit code: 1 if any check FAILs, else 2 if any is PENDING, else 0.
While only the person's fields are open the sign-off line reads
`sign-off: PENDING (Cleared by, Review verdicts, Decision, Signed)` (see verify_signoff.py),
followed by a bare `person-fields: PENDING` status line.
"""

import importlib
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JS5 = "fall-2026/hsuan-t/js5-gate-register-run"


def repo_root() -> Path:
    for folder in (HERE, *HERE.parents):
        if (folder / ".git").exists():
            return folder
    return HERE.parents[2]


def exit_code(statuses: list[str]) -> int:
    if "FAIL" in statuses:
        return 1
    if "PENDING" in statuses:
        return 2
    return 0


def status_lines(name: str, status: str, why: str) -> list[str]:
    """Stdout lines for one check.

    The sign-off PENDING line names the person-only fields still open; a bare
    `person-fields: PENDING` follows so readers that only parse `<name>: STATUS` see it.
    """
    if name == "sign-off" and status == "PENDING":
        return [f"{name}: {status} {why}", f"person-fields: {status}"]
    return [f"{name}: {status}"]


def xfail_count(pytest_output: str) -> int:
    found = re.findall(r"\b(\d+) xfailed\b", pytest_output)
    return int(found[-1]) if found else 0


def clean_env() -> dict[str, str]:
    """Settings inherited from a calling pytest (its config file, --noconftest, a PYTHONPATH
    pointing at another checkout) must not change how this checkout's own suite runs."""
    return {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_") and k != "PYTHONPATH"}


def check_tests(root: Path) -> tuple[str, str, int]:
    """The whole suite (old tests and JS5 tests, per pytest.ini) must exit 0."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-rfx", "-p", "no:cacheprovider", "-o", "addopts="],
        cwd=root, capture_output=True, text=True, env=clean_env(),
    )
    out = result.stdout + result.stderr
    if result.returncode != 0:
        print(out[-3000:], file=sys.stderr)
    tail = out.strip().splitlines()[-1] if out.strip() else "no output"
    status = "PASS" if result.returncode == 0 else "FAIL"
    return status, tail, xfail_count(out)


def check_order(root: Path, line: str = "order") -> tuple[str, str]:
    """One status line of check_order.py: `order`, `prediction-before-trigger` or `-review`."""
    result = subprocess.run([sys.executable, str(HERE / "check_order.py")], cwd=root, capture_output=True, text=True)
    match = re.search(rf"^{re.escape(line)}: (PASS|FAIL|PENDING)\b(.*)", result.stdout, re.MULTILINE)
    if not match:
        return "FAIL", "check_order.py printed no status: " + (result.stderr.strip() or result.stdout.strip())
    return match.group(1), match.group(2).strip(" -")


def check_baseline(root: Path) -> tuple[str, str]:
    path = root / JS5 / "evidence" / "baseline-pytest.txt"
    return ("PASS", "baseline saved") if path.is_file() else ("FAIL", f"{path} is missing")


EVIDENCE = ("01-trigger.txt", "02-caught.txt", "03-recheck.txt")


def check_gate_tests(root: Path, tests_status: str) -> tuple[str, str]:
    path = root / JS5 / "tests" / "test_gate.py"
    if not path.is_file():
        return "FAIL", f"{path} is missing"
    return tests_status, "tests/test_gate.py runs inside the whole suite (the tests line)"


def check_controlled_failure(root: Path) -> tuple[str, str]:
    missing = [n for n in EVIDENCE if not (root / JS5 / "failure" / "evidence" / n).is_file()]
    if missing:
        return "FAIL", "failure/evidence lacks " + ", ".join(missing)
    return check_order(root, "prediction-before-trigger")


def main() -> int:
    root = repo_root()
    results: list[tuple[str, str, str]] = []
    tests_status, tests_why, xfails = check_tests(root)
    results.append(("tests", tests_status, tests_why))
    results.append(("order", *check_order(root)))
    results.append(("baseline", *check_baseline(root)))
    sys.path.insert(0, str(HERE))
    checks = importlib.import_module("verify_checks")
    signoff = importlib.import_module("verify_signoff")
    results.append(("approval", *checks.check_approval(root)))
    results.append(("skip-rate", *checks.check_skip_rate(root)))
    results.append(("gate-tests", *check_gate_tests(root, tests_status)))
    results.append(("controlled-failure", *check_controlled_failure(root)))
    results.append(("audit-order", *check_order(root, "prediction-before-review")))
    results.append(("documents-and-links", *signoff.check_documents(root)))
    results.append(("sign-off", *signoff.check_signoff(root)))
    for name, status, why in results:
        for line in status_lines(name, status, why):
            print(line)
        print(f"  {name}: {why}", file=sys.stderr)
    print(f"xfail: {xfails}")
    return exit_code([status for _, status, _ in results])


if __name__ == "__main__":
    sys.exit(main())
