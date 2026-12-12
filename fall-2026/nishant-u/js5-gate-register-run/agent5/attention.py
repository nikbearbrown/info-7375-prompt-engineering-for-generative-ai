"""APPROVAL.md attention budget: one honest review covers at most 8 entries (an assumption, not a
measurement). Entries are shown whole, never shortened; the rest are deferred, listed by key."""

BUDGET = 8
ORDER = ("ascending posting key (plain string order); arrival order and any urgency, priority or "
         "other field the proposer sets are ignored")


def queue(entries, budget=BUDGET):
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 1:
        raise ValueError("budget must be a positive whole number")
    ordered = sorted(entries, key=lambda e: e["key"])
    shown, rest = ordered[:budget], ordered[budget:]
    return {"order": ORDER, "budget": budget, "shown": shown, "deferred": sorted(e["key"] for e in rest)}
