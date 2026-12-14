"""D1 -- load the 2026-10-31 capture of Reddit's Greenhouse board.

Amendment A9. This is the second real observation in the repository and the
only reason the two-day diff in `reports/liveness-diff.md` is about the world
rather than about my own rules. JS1 made the request; JS2 kept the response
verbatim as a fixture with its hash in JS2's `evidence/PROVENANCE.md`; `V2`
checks that hash before this step is allowed to use the file.

Greenhouse's list endpoint carries no description, which is why 157 of JS2's
452 postings have no body. So the board that gives me two days is the board
that gives me no text, and the board with text gives me one day. That
trade-off is not a defect of this step; it is the reason the claims matrix in
`reports/claims-matrix.md` has to abstain on whole columns.
"""

from __future__ import annotations

CAPTURE_SET = "js1-2026-10-31"
BOARD = "greenhouse:reddit"
OBSERVED_AT = "2026-10-31"


def run(caps, plan, step) -> dict:
    fixture = next(g["path"] for g in plan["givens"]
                   if g.get("set") == CAPTURE_SET)
    raw = caps.read_json(fixture)
    jobs = raw["jobs"]

    rows = [{
        "id": f"greenhouse:{j['id']}",
        "board": BOARD,
        "posting_id": str(j["id"]),
        "title": j.get("title"),
        "location": (j.get("location") or {}).get("name"),
        "first_published": j.get("first_published"),
        "updated_at": j.get("updated_at"),
        "url": j.get("absolute_url"),
        "requisition_id": j.get("requisition_id"),
        "body": None,          # the list endpoint ships none. Not an empty body.
    } for j in jobs]

    caps.write_json("evidence/board-day1.json", {
        "step": "D1",
        "from": fixture,
        "board": BOARD,
        "observed_at": OBSERVED_AT,
        "captured_by": "JS1, kept verbatim by JS2 as a fixture",
        "endpoint": "GET https://boards-api.greenhouse.io/v1/boards/reddit/jobs",
        "meta_total_the_board_reported": raw.get("meta", {}).get("total"),
        "postings": rows,
        "counts": {"total": len(rows),
                   "with_body": 0,
                   "without_body": len(rows)},
        "note": "body is None for every posting because Greenhouse's list "
                "endpoint does not ship one. None is not an empty body and "
                "not a score of zero -- JS3's wrong version W1.",
    })
    return {"postings": len(rows), "observed_at": OBSERVED_AT,
            "board_reported_total": raw.get("meta", {}).get("total")}
