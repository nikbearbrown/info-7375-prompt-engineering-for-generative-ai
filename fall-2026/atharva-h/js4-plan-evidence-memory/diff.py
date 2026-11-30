"""S4, the snapshot diff, with the suspect-snapshot rule (PLAN.md, finding #10, set before any run).

A fresh board snapshot is SUSPECT when:
- the board was non-empty in the baseline and returns 0 postings; or
- the baseline had at least 20 postings and the fresh count dropped by more than 80%.
A suspect or failed board makes no absence claims. "Absent" means absent from a successful,
non-suspect board response, never "confirmed closed".
"""
SUSPECT_MIN_BASELINE = 20
SUSPECT_DROP = 0.80


def suspect(baseline_count, fresh_count):
    if baseline_count > 0 and fresh_count == 0:
        return f"returned 0 postings; the baseline had {baseline_count}"
    if baseline_count >= SUSPECT_MIN_BASELINE and fresh_count < baseline_count * (1 - SUSPECT_DROP):
        return f"dropped from {baseline_count} to {fresh_count} postings (more than {SUSPECT_DROP:.0%})"
    return None


def diff(base, fresh):
    out = {}
    for key, b in base.items():
        f = fresh.get(key, {"status": "failed", "reason": "not collected", "ids": None})
        if f["status"] != "ok":
            out[key] = {"status": "failed", "reason": f.get("reason"), "new": [], "absent": [],
                        "baseline_fetched": b["fetched"]}
            continue
        why = suspect(len(b["ids"]), len(f["ids"]))
        if why:
            f["status"] = "suspect"
            f["label"] = "suspect snapshot (saved and labeled; no absence claims)"
            out[key] = {"status": "suspect", "reason": why, "new": [], "absent": [], "baseline_fetched": b["fetched"]}
            continue
        bs, fs = set(b["ids"]), set(f["ids"])
        out[key] = {"status": "ok", "new": sorted(fs - bs), "absent": sorted(bs - fs), "present": len(fs),
                    "baseline": len(bs), "baseline_fetched": b["fetched"], "fresh_fetched": f["fetched"]}
    return out
