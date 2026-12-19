"""JS5 F5: the approval state in APPROVAL.md, checked the way it is meant to be used.

These tests replace the F2/F3 ones that demanded `Cleared by` and `Approved fingerprint` stay
PENDING forever. They accept two states: not yet approved (both PENDING), or approved by a named
person with the fingerprint of the current shortlist. Only Isaac fills those two fields; the third
test makes sure the F5 work (which started at commit 06bdd22) did not change them.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

JS5_DIR = Path(__file__).resolve().parents[1]
JS5_REL = "fall-2026/hsuan-t/js5-gate-register-run"
APPROVAL_REL = f"{JS5_REL}/APPROVAL.md"
F5_START = "06bdd22b5ba7c71d4a3efc054479fbdc2a8d3a1f"
OWNER_FIELDS = ("Cleared by", "Approved fingerprint")
NESTED_ENV = "JS5_APPROVAL_STATE_NESTED"


def _repo_root(start: Path) -> Path:
    """The repository root: the nearest folder upward that has a `.git` entry."""
    for folder in [start, *start.parents]:
        if (folder / ".git").exists():
            return folder
    raise AssertionError(f"no .git found above {start}")


def _h2_body(text: str, name: str):
    """Lines under the first `## ` heading whose title starts with name, or None."""
    body, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                return body
            inside = line[3:].strip().lower().startswith(name.lower())
        elif inside:
            body.append(line.rstrip())
    return body if inside else None


def _first_value(body) -> str:
    for line in body or []:
        if line.strip():
            return line.strip().strip("*_`> ").strip()
    return ""


def _trimmed(body):
    lines = list(body)
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def _shortlist_fingerprint(root: Path) -> str:
    result = subprocess.run([sys.executable, str(JS5_DIR / "gate" / "fingerprint.py"), "shortlist/shortlist.json"],
                            cwd=root, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, "fingerprint.py failed:\n" + result.stderr
    return result.stdout.strip().lower()


def approval_state_problem(text: str, fingerprint: str):
    """None when APPROVAL.md is in an allowed state, else a sentence saying what is wrong."""
    cleared = _first_value(_h2_body(text, "Cleared by"))
    approved = _first_value(_h2_body(text, "Approved fingerprint"))
    if cleared == "PENDING" or approved == "PENDING":
        if cleared == approved == "PENDING":
            return None
        return f"only one owner field is PENDING: Cleared by={cleared!r}, Approved fingerprint={approved!r}"
    if not cleared:
        return "Cleared by is empty"
    if approved.lower() != fingerprint:
        return f"Approved fingerprint {approved!r} differs from the shortlist fingerprint {fingerprint!r}"
    return None


def test_approval_state_accepts_owner_clearance():
    text = (JS5_DIR / "APPROVAL.md").read_text(encoding="utf-8")
    fingerprint = _shortlist_fingerprint(_repo_root(JS5_DIR))
    assert _first_value(_h2_body(text, "Pending fingerprint")).lower() == fingerprint, \
        "## Pending fingerprint does not match the current shortlist"
    problem = approval_state_problem(text, fingerprint)
    assert problem is None, problem


def test_approval_state_rule_cases():
    fp = "a" * 64

    def doc(cleared, approved):
        return f"## Cleared by\n\n{cleared}\n\n## Approved fingerprint\n\n{approved}\n"

    assert approval_state_problem(doc("PENDING", "PENDING"), fp) is None
    assert approval_state_problem(doc("Isaac", fp.upper()), fp) is None
    assert approval_state_problem(doc("Isaac", "0" * 64), fp)
    assert approval_state_problem(doc("Isaac", "PENDING"), fp)
    assert approval_state_problem(doc("", fp), fp)


def test_f5_did_not_touch_owner_fields():
    root = _repo_root(JS5_DIR)
    if _git(root, "cat-file", "-e", f"{F5_START}^{{commit}}").returncode != 0:
        pytest.skip("this clone does not contain the F5 start commit 06bdd22")
    old = _git(root, "show", f"{F5_START}:{APPROVAL_REL}")
    assert old.returncode == 0, old.stderr
    new = (JS5_DIR / "APPROVAL.md").read_text(encoding="utf-8")
    for name in OWNER_FIELDS:
        before, after = _h2_body(old.stdout, name), _h2_body(new, name)
        assert before is not None, f"## {name} is missing at 06bdd22"
        assert after is not None, f"## {name} was removed from APPROVAL.md"
        assert _trimmed(after) == _trimmed(before), f"## {name} changed since 06bdd22"


def test_verify_in_full_history_reports_skip_rate_pass():
    # verify.py runs the whole suite, which contains this test; the marker stops the recursion.
    if os.environ.get(NESTED_ENV):
        pytest.skip("already running inside verify.py")
    root = _repo_root(JS5_DIR)
    if _git(root, "cat-file", "-e", f"{F5_START}^{{commit}}").returncode != 0:
        pytest.skip("needs the full git history")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_") and k != "PYTHONPATH"}
    env[NESTED_ENV] = "1"
    result = subprocess.run([sys.executable, str(JS5_DIR / "verify.py")], cwd=root, capture_output=True,
                            text=True, timeout=900, env=env)
    status = dict(line.split(": ", 1) for line in result.stdout.splitlines() if ": " in line)
    assert status.get("skip-rate") == "PASS", result.stdout + result.stderr
    cleared = _first_value(_h2_body((JS5_DIR / "APPROVAL.md").read_text(encoding="utf-8"), "Cleared by"))
    expected_approval = "PENDING" if cleared in ("", "PENDING") else "PASS"
    assert status.get("approval") == expected_approval, result.stdout + result.stderr
