"""S3W liveness + S4W diff for ONE board (PLAN.md v2): live / gone / unknown, new, reappeared, baseline."""
SUSPECT_RATIO = 0.5  # PLAN.md v2 §1: today's count < 50% of the remembered live count => suspect


def assess(board, remembered, today, run, raw_file, sha, reason=None):
    """remembered: {key: record} for this board. today: normalized postings, or None if the board failed."""
    src = {"run": run, "file": raw_file, "sha256": sha}
    out = {"board": board, "postings": {}, "new": [], "gone": [], "reappeared": [], "unknown": [],
           "baseline": False, "suspect": False, "reason": reason}
    live_before = [k for k, r in remembered.items() if r["status"] in ("live", "unknown")]
    if today is None or (remembered and (len(today) == 0 or len(today) < SUSPECT_RATIO * len(live_before))):
        out["suspect"] = today is not None
        out["reason"] = reason or f"suspect: {len(today or [])} today vs {len(live_before)} remembered live"
        for k in live_before:
            out["postings"][k] = {**remembered[k], "status": "unknown", "last_checked_run": run}
            out["unknown"].append(k)
        return out
    ts = run
    today_ids = {p["id"]: p for p in today}
    if not remembered:
        out["baseline"] = True
        for k in today_ids:
            out["postings"][k] = {"status": "live", "first_seen": ts, "last_seen": ts, "last_checked_run": run,
                                  "seeded": False, "reappeared": False, "source": src}
        return out
    for k, r in remembered.items():
        if k in today_ids:
            reap = r["status"] == "gone"
            out["postings"][k] = {**r, "status": "live", "last_seen": ts, "last_checked_run": run,
                                  "reappeared": reap or r.get("reappeared", False), "source": src}
            if reap:
                out["reappeared"].append(k)
        elif r["status"] != "gone":
            out["postings"][k] = {**r, "status": "gone", "last_checked_run": run, "source": src}
            out["gone"].append(k)
    for k in today_ids:
        if k not in remembered:
            out["postings"][k] = {"status": "live", "first_seen": ts, "last_seen": ts, "last_checked_run": run,
                                  "seeded": False, "reappeared": False, "source": src}
            out["new"].append(k)
    return out
