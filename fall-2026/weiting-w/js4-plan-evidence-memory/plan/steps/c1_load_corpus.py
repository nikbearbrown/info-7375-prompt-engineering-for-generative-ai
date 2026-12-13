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


# A9/A11: a declared, per-provider whitelist of the structured fields the
# board itself ships. The claims matrix needs them, because a check on a
# claim read out of the prose has to come from somewhere other than the
# prose. The whole `raw` record is not carried: it would triple
# evidence/corpus.json and most of it is not a claim I would rely on.
CAPTURE_SET = "js2-2026-11-11"

STRUCTURED = {
    "greenhouse": ("first_published", "updated_at", "requisition_id"),
    "ashby": ("isRemote", "workplaceType", "isListed", "publishedAt",
              "employmentType", "location", "secondaryLocations"),
    "lever": ("workplaceType", "country", "createdAt", "categories"),
}


def structured(posting) -> dict:
    """The board's own structured fields, as the board sent them."""
    out = {}
    for name in STRUCTURED.get(posting.provider, ()):
        if name not in posting.raw:
            continue
        value = posting.raw[name]
        if name == "secondaryLocations" and isinstance(value, list):
            value = [x.get("location") for x in value if isinstance(x, dict)]
        if name == "categories" and isinstance(value, dict):
            value = {k: value.get(k) for k in
                     ("location", "allLocations", "commitment", "department")}
        out[name] = value
    return out


def run(caps, plan, step) -> dict:
    # A9: there are two capture sets now. C1 loads JS2's 2026-11-11 set and
    # nothing else; D1 loads JS1's 2026-10-31 capture. The runner caught this
    # as R-CAP on the first run after A9, because C1 was iterating every
    # `capture` given and the new one lives in a directory C1 cannot read.
    paths = []
    for given in plan["givens"]:
        if given["kind"] == "capture" and given.get("set") == CAPTURE_SET:
            paths.append(caps.read_path(given["path"]))
            caps.budget.spend("bytes_read", given["bytes"], step["id"])
    if len(paths) != 4:
        raise RuntimeError(f"expected 4 captures in set {CAPTURE_SET}, "
                           f"found {len(paths)}")

    raw_dir = paths[0].parent
    postings = js3corpus.load(raw_dir)

    rows = [{
        "fields": structured(p),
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
