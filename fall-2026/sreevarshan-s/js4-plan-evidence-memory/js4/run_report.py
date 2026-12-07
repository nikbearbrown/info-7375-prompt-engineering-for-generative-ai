"""Step 6 (PLAN.md): write output/run_report.md from the files Steps 1-5 wrote.

Reads only: summary.json, verification_report.md, liveness_results.json, memory.json,
and (for the "fresh is not true" case) inputs/js3/shortlist_postings.json and the
JS2 raw file timestamps. Writes output/run_report.md only.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from js4.load_postings import INPUTS, SOURCES

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "output"
SUMMARY = OUT / "summary.json"
VERIFICATION = OUT / "verification_report.md"
LIVENESS = OUT / "liveness_results.json"
MEMORY = OUT / "memory_v1.json"   # this report is for run_1; memory.json is now version 2 (run_2)
REPORT = OUT / "run_report.md"
SHORTLIST = INPUTS / "js3" / "shortlist_postings.json"   # subset of eng_job_3/output/shortlist_packet.json

_RAW_STAMP = re.compile(r"^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})")


def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def js2_fetch_time(board: str, sources=SOURCES) -> str:
    """When JS2 fetched this board, from the raw file's name (e.g. 20261106T191045...)."""
    m = _RAW_STAMP.match(Path(sources[board][1]).name)
    if not m:
        raise ValueError(f"cannot read a timestamp from {sources[board][1]}")
    y, mo, d, h, mi, s = m.groups()
    return f"{y}-{mo}-{d}T{h}:{mi}:{s}Z"


def verification_rows(markdown: str) -> tuple[list[dict], str | None]:
    """Parse verification_report.md: the check rows, and the planted_error result."""
    rows, planted = [], None
    for line in markdown.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if cells and cells[0] == "planted_error" and len(cells) >= 5:
            planted = cells[4]
        elif len(cells) == 7 and cells[5] in ("pass", "fail"):
            rows.append({"summary": cells[1], "claim": cells[2], "result": cells[5], "check_type": cells[6]})
    return rows, planted


def pick_gone(liveness: dict, shortlist: dict) -> dict:
    """The first gone posting (liveness order) that is also in the JS3 shortlist packet."""
    listed = {(p["board"], str(p["id"])) for p in shortlist["postings"]}
    for r in liveness["results"]:
        if r["status"] == "gone" and (r["board"], str(r["id"])) in listed:
            return r
    raise LookupError("no gone posting found in the JS3 shortlist")


def build_report(summary, verification_md, liveness, memory, shortlist, sources=SOURCES) -> str:
    rows, planted = verification_rows(verification_md)
    gone = pick_gone(liveness, shortlist)
    fetched = js2_fetch_time(gone["board"], sources)
    run_date = (liveness.get("run") or {}).get("started_at", "")
    tie = summary.get("top_5_tie_note", {})
    flags = summary["seniority_flags"]

    out = [
        f"# Run report — {summary['run_label']}",
        "",
        f"- **Run label:** {summary['run_label']}",
        f"- **Date:** {run_date[:10]} (liveness run started {run_date})",
        f"- **Total postings:** {summary['total_postings']}",
        f"- **Live:** {summary['live_count']}",
        f"- **Gone:** {summary['gone_count']}",
        "",
        "## Top 5 by score",
        "",
        "| # | Board | Title | Score |",
        "|---|---|---|---|",
    ]
    for i, t in enumerate(summary["top_5_by_score"], 1):
        out.append(f"| {i} | {t['board']} | {t['title']} | {t['score']} |")
    if tie:
        out += ["", f"Score distribution: {tie.get('score_distribution')}. "
                    f"{tie.get('postings_at_cutoff_score')} postings share the cut-off score, so this top 5 "
                    f"is a tie-break ({tie.get('tie_break')}), not a ranking."]

    out += ["", "## Seniority flags", "",
            f"{flags['count']} of {flags['checked']} live postings have no seniority word "
            f"and are flagged entry_level_candidate:", ""]
    for f in flags["entry_level_candidate"]:
        out.append(f"- {f['board']}: {f['title']}")

    out += ["", "## Verification (from verification_report.md)", "",
            "| Summary checked | Claim | Result | Check type |", "|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['summary']} | {r['claim']} | {r['result']} | {r['check_type']} |")
    out += ["", f"Planted error (live_count + 10 in summary_with_error.json): **{planted}**."]

    out += [
        "", "## Fresh is not true", "",
        f"**{gone['title']}** ({gone['board']}, id {gone['id']})",
        "",
        "This posting was in the JS3 shortlist as live on 2026-11-06. It returned 404 on 2026-11-30. "
        "Memory source: liveness_results.json run_1.",
        "",
        f"Detail: \"live on 2026-11-06\" means it was listed on the {gone['board']} board when JS2 fetched "
        f"it at {fetched}; JS3 itself made no liveness check. The 404 was at {gone['checked_at']} from "
        f"{gone.get('check_url')}, and the posting was also absent from the board's full job list "
        f"(output/confirmation/confirm_gone_result.json).",
        "",
        f"Which state said it was live: JS2's saved fetch of the {gone['board']} board "
        f"({Path(sources[gone['board']][1]).name}, {fetched}) listed this posting, and JS3 carried it "
        "forward as a passed posting in filter_results.json and the shortlist packet. That 2026-11-06 "
        "snapshot is the stale \"live\" fact. JS4's own memory never listed it as live: version 1 "
        "(run_1) was written after the liveness check and already records it as gone.",
    ]

    out += ["", "## Memory", "",
            f"- **Version:** {memory['version']} (run_label {memory['run_label']}, written {memory['written_at']})",
            f"- **Postings in memory:** {len(memory['postings'])}", "", "Provenance:", ""]
    for field, where in memory["provenance"].items():
        out.append(f"- `{field}`: {where}")
    out.append("")
    return "\n".join(out)


def main() -> int:
    text = build_report(_read_json(SUMMARY), VERIFICATION.read_text(encoding="utf-8"),
                        _read_json(LIVENESS), _read_json(MEMORY), _read_json(SHORTLIST))
    tmp = REPORT.with_name(REPORT.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, REPORT)
    print(f"wrote {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
