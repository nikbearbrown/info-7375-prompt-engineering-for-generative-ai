"""S4 (the diff, per board usable on both days) and S5 (the memory, through the versioned writer)."""

from js4.common import DAY1, StopRun
from js4.store import Store, write_merging


def diff(day1, day2, statuses):
    """S4. Only boards usable on both days are compared (PLAN.md section 10, counterexample #2)."""
    included, excluded = {}, []
    for key in list(DAY1) + [k for k in statuses if k not in DAY1]:
        d1, d2 = day1.get(key), day2.get(key)
        if d1 and d1["usable"] and d2 and d2["usable"]:
            a, b = set(d1["unique_ids"]), set(d2["unique_ids"])
            new, gone, still = sorted(b - a), sorted(a - b), sorted(a & b)
            if len(new) + len(still) != len(b) or len(gone) + len(still) != len(a):
                raise StopRun("S4 -> S5, S6", "%s: new %d + still %d vs Day 2 %d; gone %d + still %d vs Day 1 %d"
                              % (key, len(new), len(still), len(b), len(gone), len(still), len(a)))
            included[key] = {"day1_unique": len(a), "day2_unique": len(b), "new_count": len(new),
                             "gone_count": len(gone), "still_count": len(still),
                             "day1_duplicates": d1["duplicate_ids"], "day2_duplicates": d2["duplicate_ids"],
                             "day1_body_sha256": d1["body_sha256"], "day2_body_sha256": d2["body_sha256"],
                             "new": new, "gone": gone, "still": still}
            continue
        reasons = []
        if not (d1 and d1["usable"]):
            reasons.append("Day 1: no usable saved response (JS2's Day 1 data has only the three real boards)")
        if not (d2 and d2["usable"]):
            status = statuses.get(key) or {}
            reasons.append("Day 2: %s (%s)%s" % (status.get("status", "not in the run"), status.get("reason"),
                                                 ", HTTP %s" % status["http_status"] if status.get("http_status")
                                                 else ""))
        excluded.append({"board": key, "reason": "; ".join(reasons)})
    return {"included": included, "excluded": excluded}


def _observe(views):
    """The memory change for one day's usable boards: it replaces only those boards' live sets."""
    def change(data):
        data = data or {"about": "JS4 shared memory of seen postings (PLAN.md section 6). Every board entry "
                                 "and every first-seen id names its source run and body hash.", "boards": {}}
        for view in views:
            entry = data["boards"].get(view["key"]) or {"seen": [], "first_seen": {}, "observations": []}
            ids = view["unique_ids"]
            entry["seen"] = sorted(set(entry["seen"]) | set(ids))
            for i in ids:
                entry["first_seen"].setdefault(i, view["run_id"])
            source = {"label": view["label"], "run_id": view["run_id"], "day": view["day"],
                      "body_sha256": view["body_sha256"], "raw_file": view["raw_file"]}
            entry["live"], entry["live_as_of"], entry["source"] = ids, view["day"], source
            entry["observations"].append(dict(source, unique_ids=len(ids)))
            data["boards"][view["key"]] = entry
        return data
    return change


def write_memory(root, day1, day2, run_id):
    """S5. Day 1 (historical) is written first if the memory does not have it yet, then Day 2 (live)."""
    store = Store(root / "state" / "memory.json", "memory")
    writes = []
    version, data = store.read()
    has_day1 = data is not None and all(
        any(o["run_id"] == v["run_id"] for o in data["boards"].get(k, {}).get("observations", []))
        for k, v in day1.items())
    if not has_day1:
        stored, stale = write_merging(store, version, data, _observe(list(day1.values())), "S5",
                                      "Day 1 observations (%s)" % next(iter(day1.values()))["label"])
        writes.append({"read": version, "stored": stored["version"], "stale": None if stale is None else
                       [stale.read, stale.found], "what": "Day 1"})
        version, data = store.read()
    stored, stale = write_merging(store, version, data, _observe([day2[k] for k in day2]), "S5",
                                  "Day 2 observations (live: JS4 run %s)" % run_id)
    writes.append({"read": version, "stored": stored["version"], "stale": None if stale is None else
                   [stale.read, stale.found], "what": "Day 2"})
    check_memory(store, writes)
    return store, writes


def check_memory(store, writes):
    """Section 8, row S5: final = last read + 1, every version in the history, every fact with a source."""
    final, data = store.read()
    last = writes[-1]
    if last["stale"] is None and final != last["read"] + 1:
        raise StopRun("S5 -> S10, S11", "final v%d is not the version last read (v%d) + 1" % (final, last["read"]))
    missing = [v for v in range(1, final + 1) if not (store.history / ("memory.v%d.json" % v)).exists()]
    if missing:
        raise StopRun("S5 -> S10, S11", "history is missing versions %s" % missing)
    unsourced = []
    for key, entry in data["boards"].items():
        source = entry.get("source") or {}
        if not (source.get("run_id") and source.get("body_sha256")):
            unsourced.append(key)
        runs = {o["run_id"] for o in entry["observations"]}
        unsourced += ["%s first_seen %s" % (key, i) for i, r in entry["first_seen"].items() if r not in runs][:3]
    if unsourced:
        raise StopRun("S5 -> S10, S11", "facts without a source: %s" % unsourced)
    return final
