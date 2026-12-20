"""Structured day-by-day diff between two plans."""


def _days(plan):
    return {d["day"]: d for d in plan.get("days", [])}


def diff_plans(old, new):
    od, nd = _days(old), _days(new)
    out = {"changed_days": [], "days": {}, "shared": []}
    for key in ("transport", "lodging", "currency"):
        if old.get(key) != new.get(key):
            out["shared"].append(key)
    for n in sorted(set(od) | set(nd)):
        ob = {b["id"]: b for b in od.get(n, {}).get("blocks", [])}
        nb = {b["id"]: b for b in nd.get(n, {}).get("blocks", [])}
        added = sorted(set(nb) - set(ob))
        removed = sorted(set(ob) - set(nb))
        modified = sorted(i for i in set(ob) & set(nb) if ob[i] != nb[i])
        day_meta_changed = ({k: v for k, v in od.get(n, {}).items() if k != "blocks"}
                            != {k: v for k, v in nd.get(n, {}).items() if k != "blocks"})
        if added or removed or modified or day_meta_changed:
            out["changed_days"].append(n)
            out["days"][n] = {
                "added": added, "removed": removed, "modified": modified,
                "detail": {i: {"before": ob.get(i), "after": nb.get(i)} for i in added + removed + modified},
            }
    return out
