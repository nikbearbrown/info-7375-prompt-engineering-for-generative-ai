"""Liveness re-checked immediately before release (reviewer finding 1; Siddi's decision, 2026-12-13 ~21:35 ET):
"I would recheck liveness immediately before release. If a posting is gone, its liveness cannot be confirmed, or the
approved evidence has changed, I would block the release and require a refreshed proposal and approval."

An approval is bound to the evidence as checked at `liveness_checked_at`. This looks again, with JS4's own rule (PLAN
v2 §6: live only if the board's list AND the per-posting lookup agree), and every raw response is saved.
"""
from __future__ import annotations

import hashlib

from js4 import collect, http, liveness

LISTERS = {"greenhouse": collect._greenhouse, "ashby": collect._ashby,
           "smartrecruiters": lambda run, slug: collect._smartrecruiters(run, slug)[0]}


def _split(key: str) -> tuple[str, str]:
    board, pid = key.split(":", 1)
    return board, pid


def list_ids(run, system: str, board: str) -> set[str]:
    return {str(p["id"]) for p in LISTERS[system](run, board)}


def list_postings(run, system: str, board: str) -> dict[str, dict]:
    """The board list as js4.collect returns it, by posting id. Greenhouse and Ashby lists carry each posting's text;
    SmartRecruiters lists do not (its text needs a detail request), so those postings cannot be compared."""
    return {str(p["id"]): p for p in LISTERS[system](run, board)}


def text_sha256(posting: dict | None) -> str | None:
    """The same hash js5/proposal.py gives a posting's text; None when the board list gave no text to hash."""
    if not posting or not posting.get("text"):
        return None
    return hashlib.sha256(posting["text"].encode("utf-8")).hexdigest()


def recheck(prop: dict, out_dir, fetch=http.fetch, lister=list_postings, check=liveness.check) -> tuple[list[dict], dict]:
    """Returns (one liveness record per shortlisted posting, {board: error} for any board list that failed).
    out_dir must be an absolute path inside an allowed write root.
    Review finding 1 (Siddi, D22): each record also carries the approved text hash and the hash of the text on the
    board list now (None if the list gave no text), so release can refuse a posting whose text changed."""
    systems = dict(b.split(":", 1) for b in prop["boards"])            # "stripe:greenhouse" -> stripe: greenhouse
    items = [x for x in prop["items"] if x["key"] in prop["shortlist"]]
    run = collect.Run({"budget": {"requests": 2 * len(items) + 6, "seconds": 120}}, out_dir, fetch=fetch)
    on_list, errors, now_text = {}, {}, {}
    for board in sorted({_split(x["key"])[0] for x in items}):
        try:
            listed = lister(run, systems[board], board)
        except Exception as e:                                          # an incomplete list cannot say "on the list"
            listed, errors[board] = None, f"{type(e).__name__}: {e}"
        for x in items:
            b, pid = _split(x["key"])
            if b == board:
                on_list[x["key"]] = None if listed is None else pid in listed
                if isinstance(listed, dict):
                    now_text[x["key"]] = text_sha256(listed.get(pid))
    postings = [{"board": _split(x["key"])[0], "id": _split(x["key"])[1], "system": systems[_split(x["key"])[0]],
                 "title": x["title"]} for x in items]
    recs = check(postings, on_list, out_dir, liveness.Budget(len(items)), fetch=fetch)
    approved = {x["key"]: x.get("content_sha256") for x in items}
    for r in recs:
        r["content_sha256_approved"] = approved.get(r["key"])
        r["content_sha256_now"] = now_text.get(r["key"])
    return recs, errors
