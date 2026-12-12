"""APPROVAL.md attention budget: one honest review covers at most 8 entries (an assumption, not a
measurement). Entries are shown whole, never shortened; the rest are deferred, listed by key.

Amendment 2026-12-12 (Nishant U): the order is round-robin across boards (faire, instacart, poshmark),
then by key within each board, so no board is starved; and an approval covers only the reviewed batch
(batch() below), never the deferred entries.
"""

BUDGET = 8
BOARD_ORDER = ("faire", "instacart", "poshmark")
ORDER = ("round-robin across boards (faire, instacart, poshmark; any other board after them, by name), "
         "then ascending posting key within each board; arrival order and any urgency, priority or other "
         "field the proposer sets are ignored")
BATCH_FIELDS = ("run_id", "run_date", "scope", "created_at", "expires_at")


def _board(key):
    parts = key.split(":")
    return parts[1] if len(parts) >= 3 else key


def _board_rank(board):
    return (BOARD_ORDER.index(board), "") if board in BOARD_ORDER else (len(BOARD_ORDER), board)


def review_order(entries):
    lanes = {}
    for e in sorted(entries, key=lambda e: e["key"]):
        lanes.setdefault(_board(e["key"]), []).append(e)
    boards = sorted(lanes, key=_board_rank)
    ordered, i = [], 0
    while any(i < len(lanes[b]) for b in boards):
        ordered += [lanes[b][i] for b in boards if i < len(lanes[b])]
        i += 1
    return ordered


def queue(entries, budget=BUDGET):
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 1:
        raise ValueError("budget must be a positive whole number")
    ordered = review_order(entries)
    shown, rest = ordered[:budget], ordered[budget:]
    return {"order": ORDER, "budget": budget, "shown": shown, "deferred": sorted(e["key"] for e in rest)}


def batch(proposal, budget=BUDGET):
    """The reviewed batch as its own proposal: the shown entries only, with the run, scope and times.
    A yes binds to this batch's fingerprint; the deferred entries are not in it and are not approved."""
    q = queue(proposal["entries"], budget)
    out = {k: proposal[k] for k in BATCH_FIELDS if k in proposal}
    out["batch"] = {"order": q["order"], "budget": budget, "size": len(q["shown"])}
    out["entries"] = q["shown"]
    return out
