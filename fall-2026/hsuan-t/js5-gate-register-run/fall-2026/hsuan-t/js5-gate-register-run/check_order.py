#!/usr/bin/env python3
"""C1 order check: APPROVAL.md and REGISTER.md must be committed before any gate code.

Usage (from the repository root): python fall-2026/hsuan-t/js5-gate-register-run/check_order.py

"Before" means git ancestry, not clock time: the first commit that touches gate code must be a
descendant of the commit that added each rule document. A gate commit made on a branch that
never had the documents, or one older in history whose timestamp only looks later, is FAIL.

C4 prediction-before-trigger: line 2 of failure/evidence/01-trigger.txt names the commit of
failure/PREDICTION.md when the failure was triggered. PASS only when that commit exists, is not
the first commit under failure/evidence/, and is its ancestor (git merge-base --is-ancestor);
PENDING while no evidence is committed; otherwise FAIL.

Reads git history only. Prints `order: PASS|FAIL|PENDING - <why>` then
`prediction-before-trigger: PASS|FAIL|PENDING - <why>` and exits 1 if either is FAIL, else
0 (order PASS) or 2 (order PENDING: the documents or the gate code are not committed yet).
"""

import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
RULE_DOCS = (f"{JS5}/APPROVAL.md", f"{JS5}/REGISTER.md")
# Gate code is anything under the JS5 gate/ package or a gate*.py module in the JS5 folder.
GATE_PATHS = (f"{JS5}/gate", f"{JS5}/gate.py", f"{JS5}/gate_*.py")
REGISTER_SECTIONS = ("Data", "Owners", "Never", "People", "Deferral")
EXIT = {"PASS": 0, "FAIL": 1, "PENDING": 2}
EVIDENCE_DIR = f"{JS5}/failure/evidence"
TRIGGER = f"{EVIDENCE_DIR}/01-trigger.txt"
AUDIT_NOTE = f"{JS5}/docs/09-audit-note.md"
REVIEWER_RAW = f"{JS5}/audit/reviewer-raw.txt"
PREDICTION_HEADING = re.compile(r"^#{2,3}\s+Prediction", re.MULTILINE)


def repo_root(start: Path) -> Path | None:
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    return None


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def first_commit(root: Path, *paths: str, added_only: bool = False) -> str | None:
    """The oldest commit in history order (parents before children) touching `paths`, or None."""
    args = ["log", "--reverse", "--topo-order", "--format=%H"]
    if added_only:
        args.append("--diff-filter=A")
    result = _git(root, *args, "--", *paths)
    shas = result.stdout.split() if result.returncode == 0 else []
    return shas[0] if shas else None


def descends_from(root: Path) -> Callable[[str, str], bool]:
    """is_ancestor(older, newer): True when `older` is a strict ancestor of `newer`."""
    def is_ancestor(older: str, newer: str) -> bool:
        return older != newer and _git(root, "merge-base", "--is-ancestor", older, newer).returncode == 0
    return is_ancestor


def missing_sections(text: str) -> list[str]:
    headings = [line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")]
    return [name for name in REGISTER_SECTIONS if not any(h.startswith(name) for h in headings)]


def decide(docs: dict[str, str | None], gate: str | None, register_text: str | None,
           is_ancestor: Callable[[str, str], bool]) -> tuple[str, str]:
    """Pure rule: `docs` maps each document to the commit that added it, `gate` is the first
    gate commit; `is_ancestor` answers the history question, so this is testable without git."""
    if gate is not None:
        late = [name for name, sha in docs.items() if sha is None or not is_ancestor(sha, gate)]
        if late:
            return "FAIL", f"first gate commit {gate[:10]} does not descend from the commit adding " + ", ".join(late)
    absent = [name for name, sha in docs.items() if sha is None]
    if absent:
        return "PENDING", "not committed yet: " + ", ".join(absent)
    if register_text is not None:
        gaps = missing_sections(register_text)
        if gaps:
            return "FAIL", "REGISTER.md lacks sections: " + ", ".join(gaps)
    if gate is None:
        return "PENDING", "rule documents committed; no gate code yet"
    return "PASS", "APPROVAL.md and REGISTER.md were committed before the gate code"


def commit_exists(root: Path, sha: str) -> bool:
    return bool(sha) and _git(root, "cat-file", "-e", sha + "^{commit}").returncode == 0


def prediction_status(root: Path) -> tuple[str, str]:
    """C4: the commit recorded on line 2 of 01-trigger.txt (the prediction as it stood when the
    failure was triggered) must exist and be a strict ancestor of the first evidence commit."""
    trigger = root / TRIGGER
    first = first_commit(root, EVIDENCE_DIR)
    if first is None or not trigger.is_file():
        return "PENDING", "the controlled failure has not been triggered and committed yet"
    lines = trigger.read_text(encoding="utf-8").splitlines()
    recorded = lines[1].strip() if len(lines) > 1 else ""
    if not commit_exists(root, recorded):
        return "FAIL", f"line 2 of 01-trigger.txt ({recorded or 'empty'}) is not a commit in this repository"
    if not descends_from(root)(recorded, first):
        return "FAIL", f"recorded commit {recorded[:10]} is not an older ancestor of the first evidence commit {first[:10]}"
    return "PASS", f"prediction commit {recorded[:10]} is an ancestor of the first evidence commit {first[:10]}"


def first_prediction_commit(root: Path) -> str | None:
    """The oldest commit whose docs/09-audit-note.md already holds a `## Prediction` heading."""
    for sha in _git(root, "log", "--reverse", "--topo-order", "--format=%H", "--", AUDIT_NOTE).stdout.split():
        shown = _git(root, "show", f"{sha}:{AUDIT_NOTE}")
        if shown.returncode == 0 and PREDICTION_HEADING.search(shown.stdout):
            return sha
    return None


def review_status(root: Path) -> tuple[str, str]:
    """C5 audit: the Prediction section must not be committed after audit/reviewer-raw.txt.
    A strict ancestor proves the order; the same commit (a squashed merge) passes, but the line
    says git history cannot prove the order. Anything else fails."""
    raw = first_commit(root, REVIEWER_RAW)
    if raw is None:
        return "PENDING", "audit/reviewer-raw.txt is not committed yet"
    pred = first_prediction_commit(root)
    if pred is None:
        return "FAIL", "the reviewer output is committed but no commit holds the Prediction section"
    if pred == raw:
        return "PASS", (f"(same commit {pred[:7]}; order not provable from git history, "
                        "see docs/09-audit-note.md Gap Account)")
    if not descends_from(root)(pred, raw):
        return "FAIL", f"Prediction commit {pred[:10]} is not an older ancestor of reviewer-raw commit {raw[:10]}"
    return "PASS", f"Prediction commit {pred[:10]} is an ancestor of reviewer-raw commit {raw[:10]}"


def cleared_value(text: str) -> str:
    """The first non-empty line under `## Cleared by`, or ''."""
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                return ""
            inside = line[3:].strip().lower().startswith("cleared by")
        elif inside and line.strip():
            return line.strip().strip("*_`> ").strip()
    return ""


def first_clearance_commit(root: Path) -> str | None:
    """The oldest commit whose APPROVAL.md names a person under `## Cleared by`."""
    approval = RULE_DOCS[0]
    for sha in _git(root, "log", "--reverse", "--topo-order", "--format=%H", "--", approval).stdout.split():
        shown = _git(root, "show", f"{sha}:{approval}")
        if shown.returncode == 0 and cleared_value(shown.stdout) not in ("", "PENDING"):
            return sha
    return None


def supervised_run_status(root: Path) -> tuple[str, str]:
    """F7: the first commit touching runs/supervised-* must be a strict descendant of the commit
    that filled Cleared by, so the real list was only run after the person approved it."""
    run = first_commit(root, f"{JS5}/runs/supervised-*")
    if run is None:
        return "PENDING", "no supervised run is committed yet"
    cleared = first_clearance_commit(root)
    if cleared is None:
        return "FAIL", f"supervised run commit {run[:10]} exists but no commit fills Cleared by"
    if not descends_from(root)(cleared, run):
        return "FAIL", f"clearance commit {cleared[:10]} is not an older ancestor of supervised run commit {run[:10]}"
    return "PASS", f"clearance commit {cleared[:10]} is an ancestor of supervised run commit {run[:10]}"


def main() -> int:
    root = repo_root(Path(__file__).resolve().parent)
    if root is None:
        print("order: PENDING - no git repository found above this file")
        print("prediction-before-trigger: PENDING - no git repository found above this file")
        print("prediction-before-review: PENDING - no git repository found above this file")
        print("approval-before-supervised-run: PENDING - no git repository found above this file")
        return EXIT["PENDING"]
    try:
        docs = {Path(p).name: first_commit(root, p, added_only=True) for p in RULE_DOCS}
        gate = first_commit(root, *GATE_PATHS)
        register = root / RULE_DOCS[1]
        text = register.read_text(encoding="utf-8") if register.is_file() else None
        status, why = decide(docs, gate, text, descends_from(root))
        predicted, predicted_why = prediction_status(root)
        reviewed, reviewed_why = review_status(root)
        supervised, supervised_why = supervised_run_status(root)
    except OSError as exc:
        print(f"order: PENDING - git could not run ({exc})")
        print(f"prediction-before-trigger: PENDING - git could not run ({exc})")
        print(f"prediction-before-review: PENDING - git could not run ({exc})")
        print(f"approval-before-supervised-run: PENDING - git could not run ({exc})")
        return EXIT["PENDING"]
    print(f"order: {status} - {why}")
    print(f"prediction-before-trigger: {predicted} - {predicted_why}")
    sep = " " if reviewed_why.startswith("(") else " - "
    print(f"prediction-before-review: {reviewed}{sep}{reviewed_why}")
    print(f"approval-before-supervised-run: {supervised} - {supervised_why}")
    # A not-yet-triggered failure, review or run is no error by itself; a wrong order on any line is.
    return EXIT["FAIL"] if "FAIL" in (predicted, reviewed, supervised) else EXIT[status]


if __name__ == "__main__":
    sys.exit(main())
