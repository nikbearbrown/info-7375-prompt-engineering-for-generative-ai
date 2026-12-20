"""Walk the claim-to-evidence graph and open every piece of evidence.

A claim passes only if every file it names exists and every string it says must be in
that file is in that file. A claim that names no evidence, or whose evidence does not
say what the claim says it says, is an **orphan**. Orphans are printed, counted and
listed, and the exit status is non-zero while any remain.

`stated-by-me` claims are a separate column. They are judgements, and evidence cannot
support a judgement; what the graph checks for them is that the sentence they rest on
is actually written down somewhere, and the report says plainly that this is weaker.

Run:  python3 -m graph.check_claims
Writes: graph/graph.md, graph/graph.json
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main() -> int:
    data = json.loads((ROOT / "graph" / "claims.json").read_text())
    claims = data["claims"]
    labels = set(data["closed_label_list"])

    rows = []
    for claim in claims:
        if claim["kind"] not in labels:
            sys.exit(f"{claim['id']}: kind {claim['kind']!r} is not in the closed list")

        checks = []
        for ev in claim.get("evidence", []):
            path = (ROOT / ev["file"]).resolve()
            if not path.exists():
                checks.append({**ev, "ok": False, "why": "file does not exist"})
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                checks.append({**ev, "ok": False, "why": f"unreadable: {exc}"})
                continue
            found = ev["must_contain"] in text
            checks.append({**ev, "ok": found,
                           "why": "found" if found else
                                  "the file does not contain that string"})

        has_evidence = bool(checks)
        all_ok = has_evidence and all(c["ok"] for c in checks)
        rows.append({
            "id": claim["id"],
            "claim": claim["claim"],
            "kind": claim["kind"],
            "asserted_in": claim["asserted_in"],
            "evidence_count": len(checks),
            "checks": checks,
            "supported": all_ok,
            "orphan": not all_ok,
            "note": claim.get("note"),
        })

    orphans = [r for r in rows if r["orphan"]]
    judgements = [r for r in rows if r["kind"] == "stated-by-me"]

    summary = {
        "claims": len(rows),
        "supported": len(rows) - len(orphans),
        "orphans": len(orphans),
        "orphan_ids": [r["id"] for r in orphans],
        "judgements_not_supportable_by_evidence": [r["id"] for r in judgements],
        "rows": rows,
    }
    (ROOT / "graph" / "graph.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=True) + "\n")

    md = [
        "# Claim-to-evidence graph",
        "",
        "Produced by `python3 -m graph.check_claims`. For each claim the checker opens "
        "every file the claim names and looks for the exact string the claim says is "
        "there. A link is a claim, so nothing here is taken on the strength of a path "
        "existing.",
        "",
        f"- claims: **{len(rows)}**",
        f"- supported: **{len(rows) - len(orphans)}**",
        f"- **orphans: {len(orphans)}**"
        + (f" — {', '.join(r['id'] for r in orphans)}" if orphans else ""),
        f"- judgements that evidence cannot support (`stated-by-me`): "
        f"**{len(judgements)}** — {', '.join(r['id'] for r in judgements)}",
        "",
        "## What \"supported\" means here",
        "",
        data.get("what_supported_means", ""),
        "",
        "| id | kind | claim | evidence | status |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        status = "supported" if r["supported"] else "**ORPHAN**"
        md.append(f"| {r['id']} | `{r['kind']}` | {r['claim'][:150]} | "
                  f"{r['evidence_count']} file(s) | {status} |")

    if orphans:
        md += ["", "## Orphans in detail", ""]
        for r in orphans:
            md += [f"### {r['id']} — {r['claim']}", ""]
            if not r["checks"]:
                md.append("- **no evidence named at all**")
            for c in r["checks"]:
                mark = "ok" if c["ok"] else "**FAILED**"
                md.append(f"- {mark} `{c['file']}` — looking for "
                          f"`{c['must_contain'][:90]}` — {c['why']}")
            md.append("")

    removed = data.get("removed_claims", [])
    if removed:
        md += ["", "## Claims removed", "",
               "A claim the checker could not support and that was taken out rather "
               "than softened. It is recorded here, not deleted, because a graph with "
               "no memory of what it rejected cannot show that it rejects anything.",
               ""]
        for r in removed:
            md += [f"### {r['id']} (removed {r['removed_on']}) — \"{r['claim']}\"",
                   "",
                   f"- **why it went:** {r['why']}",
                   f"- **what replaced it:** {r['what_replaced_it']}",
                   ""]

    md += ["", "## The judgements, and why they are marked", ""]
    for r in judgements:
        md += [f"- **{r['id']}**: {r['claim']}",
               f"  - {r['note']}" if r["note"] else ""]
    md.append("")

    (ROOT / "graph" / "graph.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 1 if orphans else 0


if __name__ == "__main__":
    raise SystemExit(main())
