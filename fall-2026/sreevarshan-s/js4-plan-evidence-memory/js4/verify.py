"""Step 5 (PLAN.md): check the agent's claims against the source files.

Every check is a cross_check. The expected value is recomputed straight from
output/liveness_results.json (Step 2's file), not taken from the code that wrote
summary.json. This module deliberately imports nothing from js4.workers, so a
counting bug in the generator cannot be repeated here and pass itself.

Claims checked:
  a. live_count       equals the number of live entries in liveness_results.json
  b. top_5_by_score   every entry is a live posting in liveness_results.json, same board, id and title
  c. gone_count       equals the number of gone entries in liveness_results.json
  d. trace            trace.jsonl has at least one action, including the write_summary for this run_label

plant_error() writes a copy of summary.json with live_count raised by 10 and labels it
PLANTED_ERROR. verify_claims() ignores that label: it must catch the error from the
numbers alone.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "output"
SUMMARY = OUT / "summary.json"
PLANTED = OUT / "summary_with_error.json"
LIVENESS = OUT / "liveness_results.json"
TRACE = OUT / "trace.jsonl"
REPORT = OUT / "verification_report.md"

CHECK_TYPE = "cross_check"


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_text(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def plant_error(summary_path: Path = SUMMARY, output_path: Path = PLANTED) -> dict:
    """Copy summary.json with ONE planted error: live_count + 10. Never touches summary.json."""
    summary = _read_json(summary_path)
    original = summary["live_count"]
    summary["live_count"] = original + 10
    summary["PLANTED_ERROR"] = {
        "field": "live_count",
        "original_value": original,
        "planted_value": original + 10,
        "note": "PLANTED_ERROR: deliberately wrong copy of summary.json for testing Step 5. Not a real result.",
        "copied_from": str(summary_path),
    }
    _write_text(output_path, json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return summary


def _check(claim, expected, actual) -> dict:
    return {"claim": claim, "expected": expected, "actual": actual,
            "result": "pass" if expected == actual else "fail", "check_type": CHECK_TYPE}


def _read_trace(path: Path) -> list:
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    actions = []
    for line in lines:
        if line.strip():
            try:
                actions.append(json.loads(line))
            except json.JSONDecodeError:
                actions.append({"unparseable_line": line})
    return actions


def verify_claims(summary_path: Path = SUMMARY, liveness_results_path: Path = LIVENESS,
                  trace_path: Path = TRACE) -> list[dict]:
    summary = _read_json(summary_path)
    results = _read_json(liveness_results_path)["results"]
    live = {(str(r["board"]), str(r["id"])): r["title"] for r in results if r["status"] == "live"}

    report = [
        _check("live_count matches live entries in liveness_results.json",
               sum(r["status"] == "live" for r in results), summary.get("live_count")),
    ]

    top = summary.get("top_5_by_score") or []
    bad = [f'{t.get("board")} {t.get("id")} {t.get("title")!r}' for t in top
           if live.get((str(t.get("board")), str(t.get("id")))) != t.get("title")]
    report.append({
        "claim": "every top_5_by_score posting is live in liveness_results.json (same board, id, title)",
        "expected": "all listed postings live; at least 1 listed",
        "actual": f"{len(top) - len(bad)} of {len(top)} live" + (f"; not live or title differs: {bad}" if bad else ""),
        "result": "pass" if top and not bad else "fail",
        "check_type": CHECK_TYPE,
    })

    report.append(_check("gone_count matches gone entries in liveness_results.json",
                         sum(r["status"] == "gone" for r in results), summary.get("gone_count")))

    actions = _read_trace(trace_path)
    label = summary.get("run_label")
    wrote = any(a.get("action") == "write_summary" and a.get("run_label") == label for a in actions)
    report.append({
        "claim": "trace.jsonl records the actions, including write_summary for this run_label",
        "expected": f"at least 1 action, and a write_summary action with run_label {label!r}",
        "actual": f"{len(actions)} actions; write_summary for {label!r} " + ("found" if wrote else "not found"),
        "result": "pass" if actions and wrote else "fail",
        "check_type": CHECK_TYPE,
    })
    return report


def _cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def write_report(clean: list[dict], planted: list[dict], planted_summary: dict,
                 output_path: Path = REPORT) -> str:
    caught = any(c["result"] == "fail" and c["claim"].startswith("live_count") for c in planted)
    lines = [
        "# Verification report (Step 5)",
        "",
        "Every check is a cross_check: the expected value is recomputed from output/liveness_results.json, "
        "not taken from the code that wrote the summary.",
        "",
        "| Row | Summary checked | Claim | Expected | Actual | Result | Check type |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, rows in (("summary.json", clean), ("summary_with_error.json", planted)):
        for i, c in enumerate(rows, 1):
            lines.append(f"| {name} {i} | {name} | {_cell(c['claim'])} | {_cell(c['expected'])} | "
                         f"{_cell(c['actual'])} | {c['result']} | {c['check_type']} |")
    pe = planted_summary.get("PLANTED_ERROR", {})
    lines += [
        "",
        "## Planted error",
        "",
        "| Row | Field | Original | Planted | Result |",
        "|---|---|---|---|---|",
        f"| planted_error | {pe.get('field')} | {pe.get('original_value')} | {pe.get('planted_value')} | "
        f"{'caught' if caught else 'missed'} |",
        "",
    ]
    text = "\n".join(lines)
    _write_text(output_path, text)
    return text


def main() -> int:
    planted_summary = plant_error(SUMMARY, PLANTED)
    clean = verify_claims(SUMMARY, LIVENESS, TRACE)
    planted = verify_claims(PLANTED, LIVENESS, TRACE)
    write_report(clean, planted, planted_summary, REPORT)
    print(json.dumps({"clean": clean, "planted": planted, "report": str(REPORT)}, indent=2))
    clean_ok = all(c["result"] == "pass" for c in clean)
    caught = any(c["result"] == "fail" for c in planted)
    return 0 if clean_ok and caught else 1


if __name__ == "__main__":
    sys.exit(main())
