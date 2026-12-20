"""Liveness re-checked immediately before release (reviewer finding 1; Siddi's decision, 2026-12-13 ~21:35 ET):
"I would recheck liveness immediately before release. If a posting is gone, its liveness cannot be confirmed, or the
approved evidence has changed, I would block the release and require a refreshed proposal and approval."

An approval is bound to the evidence as checked at `liveness_checked_at`. This looks again, with JS4's own rule (PLAN
v2 §6: live only if the board's list AND the per-posting lookup agree), and every raw response is saved.
"""
from __future__ import annotations

from js4 import collect, http, liveness

LISTERS = {"greenhouse": collect._greenhouse, "ashby": collect._ashby,
           "smartrecruiters": lambda run, slug: collect._smartrecruiters(run, slug)[0]}


def _split(key: str) -> tuple[str, str]:
    board, pid = key.split(":", 1)
    return board, pid


def list_ids(run, system: str, board: str) -> set[str]:
    return {str(p["id"]) for p in LISTERS[system](run, board)}


def recheck(prop: dict, out_dir, fetch=http.fetch, lister=list_ids, check=liveness.check) -> tuple[list[dict], dict]:
    """Returns (one liveness record per shortlisted posting, {board: error} for any board list that failed).
    out_dir must be an absolute path inside an allowed write root."""
    systems = dict(b.split(":", 1) for b in prop["boards"])            # "stripe:greenhouse" -> stripe: greenhouse
    items = [x for x in prop["items"] if x["key"] in prop["shortlist"]]
    run = collect.Run({"budget": {"requests": 2 * len(items) + 6, "seconds": 120}}, out_dir, fetch=fetch)
    on_list, errors = {}, {}
    for board in sorted({_split(x["key"])[0] for x in items}):
        try:
            listed = lister(run, systems[board], board)
        except Exception as e:                                          # an incomplete list cannot say "on the list"
            listed, errors[board] = None, f"{type(e).__name__}: {e}"
        for x in items:
            b, pid = _split(x["key"])
            if b == board:
                on_list[x["key"]] = None if listed is None else pid in listed
    postings = [{"board": _split(x["key"])[0], "id": _split(x["key"])[1], "system": systems[_split(x["key"])[0]],
                 "title": x["title"]} for x in items]
    return check(postings, on_list, out_dir, liveness.Budget(len(items)), fetch=fetch), errors
