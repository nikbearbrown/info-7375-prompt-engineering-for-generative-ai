"""C1 -- normalise JS2's captures to 452 postings, using JS3's loader.

JS3's `jobfilter.corpus.load` opens the capture files itself, so the
capability check here covers the paths and not every read inside JS3's code.
That is a real limit on what PLAN.md 3 claims, and the step is explicit about
it: each of the four files is put through `caps.read_path` so the declaration
is enforced per file, and the bytes are charged to the budget by hand.
"""

from __future__ import annotations

import js3path  # noqa: F401

from jobfilter import corpus as js3corpus


def run(caps, plan, step) -> dict:
    paths = []
    for given in plan["givens"]:
        if given["kind"] == "capture":
            paths.append(caps.read_path(given["path"]))
            caps.budget.spend("bytes_read", given["bytes"], step["id"])

    raw_dir = paths[0].parent
    postings = js3corpus.load(raw_dir)

    rows = [{
        "id": p.identity,
        "board": p.board,
        "provider": p.provider,
        "posting_id": p.posting_id,
        "title": p.title,
        "location": p.location,
        "job_family": p.job_family,
        "url": p.url,
        "body": p.body,
        "body_fields": list(p.body_fields),
    } for p in postings]

    bodyless = sum(1 for r in rows if r["body"] is None)
    boards: dict[str, int] = {}
    for r in rows:
        boards[r["board"]] = boards.get(r["board"], 0) + 1

    caps.write_json("evidence/corpus.json", {
        "step": "C1",
        "observed_at": "2026-11-11T00:18Z",
        "note": "observed_at is when JS2 captured these, not when C1 ran. "
                "PLAN.md 10.4.",
        "postings": rows,
        "counts": {"total": len(rows), "with_body": len(rows) - bodyless,
                   "without_body": bodyless, "per_board": boards},
    })
    return {"postings": len(rows), "without_body": bodyless,
            "boards": len(boards)}
