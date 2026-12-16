"""The approval and skip-rate checks of verify.py, kept apart so verify.py stays short.

check_approval(root): PENDING while APPROVAL.md `## Cleared by` is PENDING; FAIL when it is
filled but `## Approved fingerprint` differs from gate/fingerprint.py on shortlist/shortlist.json;
else PASS.
check_skip_rate(root): PASS when the run named in EVAL_REPORT.md recomputes to the report's
`Skip rate:` (two decimals), the rate is at least 0.50, and no must-skip posting was kept.
It never imports gate/screen.py (tests/test_controlled_failure.py checks that), so a bug planted
in the screen cannot also blind this check.
"""

import importlib
import json
import re
import sys
from pathlib import Path

JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
THRESHOLD = 0.50
MUST_SKIP = ("dead_posting", "location_or_authorization_mismatch", "keyword_coincidence")


def field(text: str, name: str) -> str | None:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^#{1,6}\s+", line) and line.lstrip("#").strip().lower().startswith(name.lower()):
            for nxt in lines[i + 1:]:
                if re.match(r"^#{1,6}\s", nxt):
                    break
                if nxt.strip():
                    return nxt.strip().strip("`*_ ")
            return ""
    return None


def _module(root: Path, name: str):
    folder = str(root / JS5)
    if folder not in sys.path:
        sys.path.insert(0, folder)
    return importlib.import_module(name)


def check_approval(root: Path) -> tuple[str, str]:
    path = root / JS5 / "APPROVAL.md"
    if not path.is_file():
        return "FAIL", f"{path} is missing"
    text = path.read_text(encoding="utf-8")
    cleared, approved = field(text, "Cleared by"), field(text, "Approved fingerprint")
    if cleared is None or approved is None:
        return "FAIL", "APPROVAL.md lacks Cleared by or Approved fingerprint"
    if cleared in ("", "PENDING"):
        return "PENDING", "Cleared by is PENDING; waiting for the person to approve"
    try:
        current = _module(root, "gate.fingerprint").fingerprint_file(root / "shortlist" / "shortlist.json")
    except (OSError, ValueError, KeyError) as err:
        return "FAIL", f"cannot fingerprint the shortlist: {err}"
    if approved.lower() != current:
        return "FAIL", f"Approved fingerprint {approved} differs from the shortlist's {current}"
    return "PASS", f"cleared by {cleared}; fingerprint matches"


def _decisions_file(root: Path, report: str) -> Path | None:
    found = sorted(root.glob("runs/eval-*/decisions.jsonl")) + sorted((root / JS5).glob("runs/eval-*/decisions.jsonl"))
    named = [p for p in found if p.parent.name in report]
    return (named or found or [None])[-1]


def check_skip_rate(root: Path) -> tuple[str, str]:
    report_path = root / JS5 / "EVAL_REPORT.md"
    if not report_path.is_file():
        return "FAIL", f"{report_path} is missing"
    report = report_path.read_text(encoding="utf-8")
    path = _decisions_file(root, report)
    if path is None:
        return "FAIL", "no runs/eval-*/decisions.jsonl"
    skips, total = _module(root, "recompute_skip").skip_rate(path)
    if total == 0:
        return "FAIL", f"{path} holds no decisions"
    rate = skips / total
    match = re.search(r"Skip rate:\**\s*\**(\d*\.\d+)", report)
    if not match or f"{float(match.group(1)):.2f}" != f"{rate:.2f}":
        return "FAIL", f"report says {match.group(1) if match else 'nothing'}, records recompute to {rate:.2f}"
    eval_rows = [json.loads(line) for line in (root / JS5 / "eval" / "postings.jsonl").read_text(
        encoding="utf-8").splitlines() if line.strip()]
    must = {str(r["id"]) for r in eval_rows if r.get("reason") in MUST_SKIP}
    kept = [json.loads(line)["id"] for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and str(json.loads(line).get("id")) in must and json.loads(line).get("decision") != "skip"]
    if kept:
        return "FAIL", f"must-skip postings were kept: {kept}"
    if rate < THRESHOLD:
        return "FAIL", f"skip rate {rate:.2f} is below {THRESHOLD:.2f}"
    return "PASS", f"{skips}/{total} = {rate:.2f} matches the report; must-skip postings all skipped"


def main(argv: list[str]) -> int:
    """`python verify_checks.py skip-rate <root>`: run only the skip-rate check on the repository
    (or scratch copy) at <root>; prints `skip-rate: STATUS`, the reason, and exits 1 on FAIL."""
    if len(argv) != 3 or argv[1] != "skip-rate":
        print("usage: verify_checks.py skip-rate <root>", file=sys.stderr)
        return 2
    status, why = check_skip_rate(Path(argv[2]).resolve())
    print(f"skip-rate: {status}")
    print(f"  reason: {why}")
    return 1 if status == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
