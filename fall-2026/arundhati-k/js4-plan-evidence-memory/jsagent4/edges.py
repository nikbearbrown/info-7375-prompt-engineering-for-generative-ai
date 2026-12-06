"""PLAN s3 in code: each edge condition is a function a stranger can run. run.py calls them between steps and
stops (no memory write) when one fails. Each returns {"edge", "ok", "detail"}; details list the first offenders.
The wording of each condition is Arundhati's (PLAN.md s3); the code is Claude's.
"""
import json
from pathlib import Path

from . import collect


def _r(edge, bad, n, what):
    return {"edge": edge, "ok": not bad, "checked": n,
            "detail": f"all {n} {what} pass" if not bad else f"{len(bad)} of {n} {what} fail, e.g. {bad[:5]}"}


def s1_s2(raw_dir, report):
    """Every raw response being processed has a board identifier, retrieval status and valid JSON structure."""
    bad, n = [], 0
    for board, rep in report.items():
        if rep.get("status") != "ok":
            continue  # not processed; reported separately as a failed board (PLAN s2)
        n += 1
        if not board or "status" not in rep:
            bad.append(board or "<no board id>")
            continue
        try:
            raw = collect.load_raw(raw_dir, board)
            if not isinstance(raw, dict) or not isinstance(raw.get("jobs"), list):
                bad.append(f"{board}: no jobs list")
        except (OSError, ValueError) as e:
            bad.append(f"{board}: {type(e).__name__}")
    return _r("S1 -> S2", bad, n, "processed raw responses")


def s2_s3(postings):
    """Every normalised posting has a non-empty ID, title, source board and URL."""
    bad = [p.get("id") or "<no id>" for p in postings
           if not all((p.get(k) or "").strip() for k in ("id", "title", "board", "url"))]
    return _r("S2 -> S3", bad, len(postings), "postings")


def s3_s4(claims, postings):
    """Every generated claim references an existing posting ID in postings.json."""
    ids = {p["id"] for p in postings}
    bad = [c.get("posting") for c in claims if c.get("posting") not in ids]
    return _r("S3 -> S4", bad, len(claims), "claims")


def s1_s4(checked_claims, raw_dir):
    """Every claim being checked can be traced back to its original raw source response."""
    cache, bad = {}, []
    for c in checked_claims:
        pid = c["posting"]
        if pid not in cache:
            cache[pid] = collect.raw_job(raw_dir, pid) is not None
        if not cache[pid]:
            bad.append(pid)
    return _r("S1 -> S4", bad, len(checked_claims), "checked claims")


def s4_s5(summary_check, trace, results):
    """Every claim included in summary.md has a corresponding verification result in checks.json.
    Tested as: every check count in the summary recomputes from checks.json, and the counts add up to all results."""
    from collections import Counter
    by = Counter(f"{r['check']}.{r['verdict']}" for r in results)
    bad = [s["detail"] for s in summary_check if s["verdict"] != "pass"]
    shown = {k: v for k, v in trace.items() if k.startswith("C-")}
    bad += [f"{k}: summary {v}, checks.json {by.get(k, 0)}" for k, v in shown.items() if by.get(k, 0) != v]
    if sum(shown.values()) != len(results):
        bad.append(f"summary counts add to {sum(shown.values())}, checks.json has {len(results)}")
    return _r("S4 -> S5", bad, len(shown), "summary check counts")


def s4_s6(state, written_ids, date):
    """Every memory update has a corresponding check result. Unknown or failed checks cannot be treated as
    confirmed live or gone. Tested as: every posting written today carries a `checks` entry for today, and every
    `live_confirmed` fact came from a C-LIVE request that got an answer (never 'request failed')."""
    bad = []
    for pid in written_ids:
        r = state["postings"].get(pid, {})
        if r.get("checks", {}).get("as_of") != date:
            bad.append(f"{pid}: no check result for {date}")
    for pid, r in state["postings"].items():
        lc = r.get("live_confirmed")
        if lc and not (lc["source"].startswith("GET ") and "live now = " in lc["source"]):
            bad.append(f"{pid}: live_confirmed from {lc['source'][:40]!r}")
    return _r("S4 -> S6", bad, len(written_ids), "postings written")


def s6_s7(outcomes, notes):
    """Both watchers record the memory version they read, and each notes entry identifies which watcher produced it."""
    bad = [o.get("watcher", "<none>") for o in outcomes if not o.get("watcher") or "read_version" not in o]
    bad += [f"note {i}: watcher={n.get('watcher')!r} state_version={n.get('state_version')!r}"
            for i, n in enumerate(notes) if not n.get("watcher") or n.get("state_version") is None]
    return _r("S6 -> S7", bad, len(outcomes) + len(notes), "watcher writes + notes")
