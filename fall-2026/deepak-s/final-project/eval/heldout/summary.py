"""One summary for the frozen deterministic held-out cases (eval/heldout/deterministic-cases.md):
the API cases from run_deterministic.py and the intent cases from intents.heldout.test.ts,
counted together, per group, as packet/evidence.md reports them.

Written by Claude Code on Dec 19, 2026, after the freeze commit f1e4c39. Reads the row files
the two runners wrote; changes nothing. Exit 0 when every frozen case has exactly one row, no
row names a case outside the frozen list, the cases that do not match are exactly the known
mismatches the API runner reports, and the API runner saw no outbound attempt; exit 1 otherwise.

    make heldout
    # or: uv run --project services/api python eval/heldout/summary.py API.jsonl INTENTS.jsonl
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

CASES_FILE = Path(__file__).resolve().parent / "deterministic-cases.md"
# The groups in the order and with the names of packet/evidence.md, "Held-out set:
# deterministic results".
GROUPS = {
    "S0": "S0 upload checks",
    "TR": "Tactile rules, with Deepak's D1 to D5",
    "PB": "Publish and check refusals",
    "IN": "Local intent parser",
    "AG": "Answer guard",
}
CASE_ROW = re.compile(r"^\| (H-(S0|TR|PB|IN|AG)-\d+)\b")
# Sections after this heading discuss the cases; they do not define any.
CASES_END = "## Duplicate check"


def frozen_ids(text: str) -> list[str]:
    """The case IDs in the tables of deterministic-cases.md, in file order."""
    out = []
    for line in text.split(CASES_END, 1)[0].splitlines():
        m = CASE_ROW.match(line)
        if m:
            out.append(m.group(1))
    return out


def group(cid: str) -> str:
    return cid.split("-")[1]


def read_rows(text: str) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """The case rows (objects with "id" and "pass") and the API runner's closing row (the
    object with "outbound attempts"). Other lines, such as the app's JSON log lines and the
    test runner's own output, are skipped."""
    rows: list[dict[str, Any]] = []
    tail = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        if "id" in obj and "pass" in obj:
            rows.append(obj)
        elif "outbound attempts" in obj:
            tail = obj
    return rows, tail


def summarize(
    frozen: list[str], rows: list[dict[str, Any]], tail: dict[str, Any] | None
) -> tuple[dict[str, Any], bool]:
    seen: dict[str, list[bool]] = {}
    for r in rows:
        seen.setdefault(str(r["id"]), []).append(bool(r["pass"]))
    missing = [c for c in frozen if c not in seen]
    unexpected = sorted(c for c in seen if c not in frozen)
    repeated = sorted(c for c, v in seen.items() if len(v) > 1)
    matched = {c for c, v in seen.items() if c in frozen and len(v) == 1 and v[0]}
    mismatched = [c for c in frozen if c in seen and c not in matched]
    known = sorted(tail.get("known mismatches", [])) if tail else []
    attempts = tail.get("outbound attempts") if tail else None
    groups = {}
    for g, name in GROUPS.items():
        ids = [c for c in frozen if group(c) == g]
        groups[name] = {"cases": len(ids), "matched": sum(c in matched for c in ids)}
    summary = {
        "cases": len(frozen),
        "matched": len(matched),
        "groups": groups,
        "mismatched": mismatched,
        "known mismatches": known,
        "missing": missing,
        "not in the frozen list": unexpected,
        "more than one row": repeated,
        "outbound attempts": attempts,
    }
    ok = (
        tail is not None
        and not missing
        and not unexpected
        and not repeated
        and sorted(mismatched) == known
        and attempts == 0
    )
    return summary, ok


def main(paths: list[str]) -> int:
    rows: list[dict[str, Any]] = []
    tail = None
    for p in paths:
        r, t = read_rows(Path(p).read_text(encoding="utf-8") if Path(p).is_file() else "")
        rows += r
        tail = t or tail
    frozen = frozen_ids(CASES_FILE.read_text(encoding="utf-8"))
    summary, ok = summarize(frozen, rows, tail)
    print()
    print(f"Held-out deterministic cases: {summary['matched']} of {summary['cases']} matched")
    print("| Group | Cases | Matched |")
    print("|---|---|---|")
    for name, g in summary["groups"].items():
        print(f"| {name} | {g['cases']} | {g['matched']} |")
    print(f"Known mismatches: {', '.join(summary['known mismatches']) or 'none'}")
    print(json.dumps({"summary": summary}))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
