"""F1 -- run JS3's F-v2 over the corpus.

Nothing here decides anything new. The point of running JS3's filter inside
JS4's plan is that day 2 of the memory store has to come from an execution
I can show, not from JS3's committed summary.json -- which would have made
day 2 a `replayed` fact like day 1, and the two-day diff a diff of two
records rather than of a record and a run.
"""

from __future__ import annotations

import js3path  # noqa: F401

from jobfilter import pipeline
from jobfilter.corpus import Posting


def run(caps, plan, step) -> dict:
    corpus = caps.read_json("evidence/corpus.json")
    persona_path = [g["path"] for g in plan["givens"]
                    if g["path"].endswith("resume.persona.json")][0]
    persona = caps.read_json(persona_path)

    postings = [
        Posting(
            identity=r["id"], board=r["board"], provider=r["provider"],
            posting_id=r["posting_id"], title=r["title"],
            location=r["location"], job_family=r["job_family"],
            url=r["url"], body=r["body"],
            body_fields=tuple(r["body_fields"]), raw={},
        )
        for r in corpus["postings"]
    ]

    decisions = pipeline.run(postings, persona)
    summary = pipeline.summary(decisions)

    caps.write_json("evidence/decisions.json",
                    {"step": "F1", "decisions": [d.as_dict() for d in decisions]})
    # jobfilter.pipeline.summary() reports the buckets; JS3's CLI was what
    # added the corpus block to audit/summary.json, so F1 adds it here from
    # C1's output rather than letting the key go missing and be defaulted
    # downstream.
    boards: dict[str, dict] = {}
    for r in corpus["postings"]:
        b = boards.setdefault(r["board"], {"postings": 0, "with_body": 0})
        b["postings"] += 1
        if r["body"]:
            b["with_body"] += 1
    summary["corpus"] = {
        "total": corpus["counts"]["total"],
        "with_body": corpus["counts"]["with_body"],
        "without_body": corpus["counts"]["without_body"],
        "boards": boards,
    }
    caps.write_json("evidence/summary.json", summary | {"step": "F1"})
    return {"filter_version": summary["filter_version"],
            "counts": summary["counts"], "scored": summary["scored"]}
