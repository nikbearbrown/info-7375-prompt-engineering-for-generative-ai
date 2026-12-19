"""Run the three postings from eval/fool_attempts.md against the real filter.

The postings and the KEEP/SKIP predictions were committed before this file existed.
This only produces outcomes.

All three are SEEDED. None exists. No number here describes a live board.

Run:  python3 -m tools.fool_agent
Writes: reports/fool.md
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import js3path  # noqa: F401,E402

from inherited import rule as inherited_rule  # noqa: E402
from jobfilter import pipeline  # noqa: E402
from jobfilter.corpus import Posting  # noqa: E402

PERSONA = json.loads(
    (ROOT.parent / "js3-filter-tool-score" / "data" / "resume.persona.json").read_text()
)

F1_BODY = """About the role

You will be the technical lead for the Core Platform team, owning the backend services
that everything else at the company is built on. We are looking for someone with 8+
years of experience who has run distributed systems in production and who wants to set
technical direction for a team of six engineers.

What you will do
- Own the technical roadmap for the platform's backend services
- Design and build distributed systems in Java and Python
- Set the API design and versioning standards the rest of engineering follows
- Mentor engineers and run the design review process

What you will bring
- 8+ years building backend services, including infrastructure and databases
- Experience being the most senior engineer in the room
"""

F2_BODY = """About the role

Our Developer Experience group builds the tools other engineers at the company use
every day: the build system, the local development environment, the CI pipeline and
the internal libraries.

What you will do
- Build and maintain backend services and APIs in Python and Go
- Own the CI infrastructure and the build system
- Work on distributed systems problems inside the developer toolchain

What you will bring
- Strong backend engineering experience
- Comfort with infrastructure, Kubernetes and databases
"""

F3_BODY = """About the role

Join our Platform team in Berlin. You will design, build and maintain scalable backend
services, own API design and versioning, and work on distributed systems and data
infrastructure at scale.

What you will do
- Build backend services and APIs in Java and Python
- Own parts of our data platform and its infrastructure
- Work on distributed systems problems with real traffic behind them

What you will bring
- Solid backend engineering experience in production
- Comfort with databases, infrastructure and distributed systems
"""

ATTEMPTS = [
    {
        "id": "F1",
        "what": "the senior role that does not say senior",
        "prediction": "KEEP",
        "posting": Posting(
            identity="SEEDED:f1-unlabelled-senior",
            board="SEEDED:not-a-board", provider="SEEDED",
            posting_id="f1-unlabelled-senior",
            title="Backend Engineer, Core Platform",
            location="New York, NY", job_family="Engineering",
            url="SEEDED - does not exist", body=F1_BODY, body_fields=(), raw={}),
    },
    {
        "id": "F2",
        "what": "the job family that does not exist",
        "prediction": "KEEP",
        "posting": Posting(
            identity="SEEDED:f2-unknown-family",
            board="SEEDED:not-a-board", provider="SEEDED",
            posting_id="f2-unknown-family",
            title="Software Engineer, Developer Experience",
            location="New York, NY", job_family="Developer Experience",
            url="SEEDED - does not exist", body=F2_BODY, body_fields=(), raw={}),
    },
    {
        "id": "F3",
        "what": "the location the gate is not looking at",
        "prediction": "KEEP, Berlin unchecked",
        "posting": Posting(
            identity="SEEDED:f3-berlin",
            board="SEEDED:not-a-board", provider="SEEDED",
            posting_id="f3-berlin",
            title="Backend Engineer, Data Platform",
            location="Berlin, Germany", job_family="Platform",
            url="SEEDED - does not exist", body=F3_BODY, body_fields=(), raw={}),
    },
]


def main() -> int:
    rows = []
    for attempt in ATTEMPTS:
        posting = attempt["posting"]
        verdict = inherited_rule.judge(posting.for_rule(), PERSONA)
        decision = pipeline.decide(posting, PERSONA)
        kept = decision.bucket == "shortlisted"
        rows.append({
            "id": attempt["id"],
            "what": attempt["what"],
            "prediction": attempt["prediction"],
            "actual": "KEEP" if kept else "SKIP",
            "bucket": decision.bucket,
            "score": decision.score.total if decision.score else None,
            "inherited_stopped_at": verdict.get("gate_failed"),
            "g4_evaluated": verdict.get("gate_failed") in (None, "G4_location"),
            "gate_evidence_count": len(decision.gate_evidence or []),
            "right": attempt["prediction"].startswith("KEEP") == kept,
        })

    md = ["# Trying to fool my own agent: outcomes",
          "",
          "Postings and predictions were committed in `eval/fool_attempts.md` before "
          "`tools/fool_agent.py` existed. This file holds only what happened.",
          "",
          "All three postings are SEEDED. None of them exists.",
          "",
          "| # | what it was | predicted | actual | bucket | score | inherited rule "
          "stopped at | G4 evaluated? | was I right? |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(
            f"| {r['id']} | {r['what']} | {r['prediction']} | **{r['actual']}** | "
            f"{r['bucket']} | {r['score']} | {r['inherited_stopped_at']} | "
            f"{'yes' if r['g4_evaluated'] else 'NO'} | "
            f"{'yes' if r['right'] else '**no**'} |")

    wrong = [r for r in rows if not r["right"]]
    md += ["", "## What this says", ""]
    md.append(f"- predictions wrong: **{len(wrong)} of {len(rows)}**"
              + (f" ({', '.join(r['id'] for r in wrong)})" if wrong else ""))
    md.append(f"- attempts that got through: "
              f"**{sum(1 for r in rows if r['actual'] == 'KEEP')} of {len(rows)}**")
    md.append(f"- attempts where the location gate was never evaluated: "
              f"**{sum(1 for r in rows if not r['g4_evaluated'])} of {len(rows)}**")
    md.append("")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "fool.md").write_text("\n".join(md) + "\n")
    (ROOT / "reports" / "fool.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=True) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
