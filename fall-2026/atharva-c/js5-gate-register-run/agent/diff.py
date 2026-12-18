"""S4: compare today's postings with remembered ones, per board, only for boards
whose S2 status is `ok` (PLAN v1.1, the failed-board counterexample).

    new          today, never remembered
    relisted     today, remembered as not listed
    still_listed today, remembered as listed
    not_listed   remembered as listed, missing today, on an `ok` board
    unobserved   remembered as listed, on a board that was not `ok` today
                 (failed, flagged, skipped): no new fact is recorded for these
"""

from __future__ import annotations


def ok_boards(report: dict) -> set[str]:
    return {b["board"] for b in report["boards"] if b["status"] == "ok"}


def remembered_listed(mem: dict) -> set[str]:
    return {u for u, r in mem.items() if (r.get("listed") or {}).get("value") is True}


def compute(mem: dict, postings: list[dict], report: dict) -> dict:
    ok = ok_boards(report)
    today = {p["uid"] for p in postings}
    listed = remembered_listed(mem)
    d = {
        "new": sorted(u for u in today if u not in mem),
        "relisted": sorted(u for u in today if u in mem and u not in listed),
        "still_listed": sorted(u for u in today if u in listed),
        "not_listed": sorted(u for u in listed - today if mem[u]["board"] in ok),
        "unobserved": sorted(u for u in listed - today if mem[u]["board"] not in ok),
    }
    boards = sorted({b["board"] for b in report["boards"]})
    d["per_board"] = {
        b: {k: sum(1 for u in d[k] if u.split(":", 1)[0] == b)
            for k in ("new", "relisted", "still_listed", "not_listed", "unobserved")}
        for b in boards
    }
    d["ok_boards"] = sorted(ok)
    return d
