"""Run the evaluation set from APPROVAL.md section 5 through the real filter.

Not a reimplementation. Each case is turned into JS3's own `Posting` and put through
JS3's own `pipeline.decide`, so what is measured is the agent that would actually make
the proposal, not a convenient copy of it.

Each case comes out as `propose` or `skip`, with the gate or bucket that decided it,
and -- the part that matters -- **whether the location gate was ever evaluated**. A
posting whose `gate_evidence` is empty was never checked against `locations_ok`.

Run:  python3 -m eval.run_evalset
Writes: reports/evalset.md, reports/evalset.json
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import js3path  # noqa: F401,E402  (puts JS3 and JS4 on sys.path)

from inherited import rule as inherited_rule  # noqa: E402
from jobfilter import pipeline  # noqa: E402
from jobfilter.corpus import Posting  # noqa: E402

PERSONA = json.loads(
    (ROOT.parent / "js3-filter-tool-score" / "data" / "resume.persona.json").read_text()
)


def _posting(case: dict) -> Posting:
    p = case["posting"]
    return Posting(
        identity=p["id"],
        board=p["board"] or "",
        provider=p["provider"] or "",
        posting_id=str(p["posting_id"]),
        title=p["title"] or "",
        location=p["location"] or "",
        job_family=p["job_family"],
        url=p["url"] or "",
        body=p["body"],
        body_fields=(),
        raw={},
    )


#: What G4 would answer, asked directly rather than reached by accident.
#:
#: This used to be a second copy of the rule in this file. A read-only review on
#: 2026-12-13 (finding 11) found that the copy had dropped the `remote_ok` clause and
#: grown a disjunct that could never change the result -- dead code shaped like remote
#: handling -- so this column could report "would pass G4: yes" for a posting G4
#: rejects. There is now one copy in JS5, in proposal/build.py, imported here, and
#: tests/test_findings.py compares it against JS3's own rule over a table of locations
#: rather than merely claiming they are kept in step.
from proposal.build import _location_passes_g4 as _location_allowed  # noqa: E402


def main() -> int:
    cases = json.loads((ROOT / "eval" / "cases.json").read_text())["cases"]
    rows = []

    for case in cases:
        posting = _posting(case)
        verdict = inherited_rule.judge(posting.for_rule(), PERSONA)
        decision = pipeline.decide(posting, PERSONA)

        outcome = "propose" if decision.bucket == "shortlisted" else "skip"
        g4_reached = verdict.get("gate_failed") in (None, "G4_location")

        rows.append({
            "case_id": case["case_id"],
            "kind": case["kind"],
            "title": posting.title,
            "location": posting.location,
            "job_family": posting.job_family,
            "prediction": case["prediction"],
            "outcome": outcome,
            "bucket": decision.bucket,
            "decided_by": decision.gate_failed or (
                "scorer" if decision.bucket in ("shortlisted", "below_threshold")
                else "no body"),
            "score": (decision.score.total if decision.score else None),
            "inherited_stopped_at": verdict.get("gate_failed"),
            "g4_location_evaluated": g4_reached,
            "location_would_pass_g4": _location_allowed(posting.location),
            "gate_evidence_count": len(decision.gate_evidence or []),
            "prediction_held": outcome == case["prediction"],
        })

    proposed = sum(1 for r in rows if r["outcome"] == "propose")
    skipped = len(rows) - proposed
    skip_rate = skipped / len(rows) if rows else 0.0
    never_checked = [r for r in rows if not r["g4_location_evaluated"]]
    wrong_place = [r for r in rows
                   if not r["g4_location_evaluated"] and not r["location_would_pass_g4"]]
    predictions_wrong = [r for r in rows if not r["prediction_held"]]

    summary = {
        "cases": len(rows),
        "proposed": proposed,
        "skipped": skipped,
        "skip_rate": round(skip_rate, 4),
        "healthy_threshold": 0.5,
        "healthy": skip_rate >= 0.5,
        "g4_never_evaluated": len(never_checked),
        "g4_never_evaluated_and_location_fails": len(wrong_place),
        "predictions_wrong": [r["case_id"] for r in predictions_wrong],
        "rows": rows,
    }
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "evalset.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=True) + "\n")

    md = ["# Evaluation set: what the agent did with cases chosen to embarrass it",
          "",
          "Produced by `python3 -m eval.run_evalset`. Cases and predictions were "
          "frozen in `eval/cases.json` in an earlier commit; this file holds only "
          "outcomes, so the predictions cannot be edited to agree with them.",
          "",
          "SEEDED rows are postings I wrote. No number below that includes a SEEDED "
          "row is a measurement about a live board.",
          "",
          "| case | kind | title | location | predicted | actual | decided by | "
          "G4 location evaluated? | would location pass G4? |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(
            f"| {r['case_id']} | {r['kind']} | {r['title'][:44]} | {r['location']} | "
            f"{r['prediction']} | **{r['outcome']}** | {r['decided_by']} | "
            f"{'yes' if r['g4_location_evaluated'] else 'NO'} | "
            f"{'yes' if r['location_would_pass_g4'] else 'no'} |")

    md += [
        "",
        "## Skip rate",
        "",
        f"- cases evaluated: **{len(rows)}**",
        f"- proposed: **{proposed}**",
        f"- skipped: **{skipped}**",
        f"- skip rate: **{skip_rate:.0%}** "
        f"({'at or above' if skip_rate >= 0.5 else 'BELOW'} the 50% that "
        f"APPROVAL.md §5.1 calls healthy)",
        "",
        "## What the location column says",
        "",
        f"- cases where `G4_location` was **never evaluated**: "
        f"**{len(never_checked)} of {len(rows)}**",
        f"- of those, cases whose location would **fail** G4 if it were asked: "
        f"**{len(wrong_place)}**",
        "",
        "The inherited rule stops at the first failing gate, and JS3's amendment A1 "
        "then overrides the whole verdict whenever that gate is `G3_job_family`. So a "
        "posting with an unfamiliar job family is passed through to scoring with its "
        "location never examined. That is why the four shortlisted postings all carry "
        "an empty `gate_evidence`, and why two of them are in Stockholm and London.",
        "",
        "## Predictions I got wrong",
        "",
    ]
    if predictions_wrong:
        for r in predictions_wrong:
            md.append(f"- **{r['case_id']}**: predicted `{r['prediction']}`, got "
                      f"`{r['outcome']}` (decided by {r['decided_by']})")
    else:
        md.append("- none. Every prediction in `eval/cases.json` held, which is a "
                  "weaker result than it looks: I wrote both the predictions and the "
                  "filter, so agreement measures consistency and not correctness.")
    md.append("")

    (ROOT / "reports" / "evalset.md").write_text("\n".join(md) + "\n")

    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
