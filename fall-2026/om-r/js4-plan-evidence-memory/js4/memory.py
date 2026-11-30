"""Memory content (state/memory.json) - PLAN.md section 7. The VersionedStore
(js4/store.py) owns `version`; this module computes the content of v+1 from
v, one run's S1 fetch, and that run's check rows. Pure; no I/O.

Per board, JS2's state format, unchanged in meaning:
    seen_ids, last_fetch_ids, runs[] (baseline, new_ids, removed_ids, ...)
computed with JS2's rules: identity (board, id); new = not in seen_ids;
removed = in the previous successful fetch, absent from this one; a failed
fetch changes nothing.

Per posting ("board:id"), facts, EACH with a source
    {run, check, at, evidence_file}:
    first_seen      the run whose fetch first contained it
    last_seen_live  the latest run whose fetch contained it
    status          "live" | "gone", with status_source
    last_check      the latest check-1 result that did NOT change status
                    (cannot_verify), so an unverifiable posting keeps its old
                    status AND its old timestamp, visibly.
"""
from js4.postings import ATS

FACT_KEYS = ("first_seen", "last_seen_live", "status_source", "last_check")
SOURCE_KEYS = {"run", "check", "at", "evidence_file"}


def pkey(board, id_):
    return f"{board}:{id_}"


def _src(src, check, f):
    ev = sorted((f or {}).get("evidence_files", {}).items())
    return {"run": src["run"], "check": check, "at": src["at"],
            "evidence_file": ev[0][0] if ev else None, "evidence_sha256": ev[0][1] if ev else None}


def apply_run(prev, fetch_by_board, check_rows, src):
    m = {"schema": "js4-memory-1", "boards": {}, "postings": {}}
    if prev:
        m["boards"] = {b: {**v, "seen_ids": list(v["seen_ids"]), "last_fetch_ids": list(v["last_fetch_ids"]),
                           "runs": list(v["runs"])} for b, v in prev["boards"].items()}
        m["postings"] = {k: dict(v) for k, v in prev["postings"].items()}

    # Check 1 results first. Only rows for postings memory v listed as live count.
    for r in check_rows:
        if r.get("check") != "live":
            continue
        k = pkey(r["board"], r["id"])
        p = m["postings"].get(k)
        if not p or p["status"] != "live":
            continue
        f = fetch_by_board.get(r["board"])
        if r["result"] == "gone":
            m["postings"][k] = {**p, "status": "gone", "status_source": {**_src(src, "live", f), "detail": r.get("detail")}}
        elif r["result"] == "cannot_verify":
            m["postings"][k] = {**p, "last_check": {**_src(src, "live", f), "result": "cannot_verify",
                                                    "detail": r.get("detail")}}

    live_checked = {pkey(r["board"], r["id"]) for r in check_rows if r.get("check") == "live" and r["result"] == "live"}
    for board, f in fetch_by_board.items():
        b = m["boards"].get(board)
        if f["status"] != "ok":
            if b is not None:
                b["runs"].append({"run": src["run"], "at": src["at"], "status": f["status"], "error": f.get("error"),
                                  "state_changed": False})
            continue
        ids = list(dict.fromkeys(f["ids"]))
        baseline = b is None
        if baseline:
            b = m["boards"][board] = {"ats": ATS[board], "seen_ids": [], "last_fetch_ids": [], "runs": []}
            new, removed = [], []
        else:
            seen = set(b["seen_ids"])
            new = [i for i in ids if i not in seen]
            removed = sorted(set(b["last_fetch_ids"]) - set(ids), key=str)
        b["seen_ids"] = sorted(set(b["seen_ids"]) | set(ids), key=str)
        b["last_fetch_ids"] = sorted(ids, key=str)
        b["runs"].append({"run": src["run"], "at": src["at"], "status": "ok", "baseline": baseline,
                          "evidence_files": f["evidence_files"], "postings_in_response": len(ids),
                          "new_ids": sorted(new, key=str), "removed_ids": removed})
        for i in ids:
            k = pkey(board, i)
            check = "live" if k in live_checked else "collect"
            p = m["postings"].get(k)
            seen_now = _src(src, check, f)
            if p is None:
                p = {"board": board, "id": i, "title": f.get("titles", {}).get(i), "first_seen": _src(src, "collect", f)}
            p = {**p, "last_seen_live": seen_now}
            if p.get("status") != "live":
                p["status"], p["status_source"] = "live", seen_now
            m["postings"][k] = p
    return m


def unsourced_facts(m):
    """Every fact without a full source. Empty list = every fact traceable."""
    bad = []
    for k, p in m["postings"].items():
        for fk in FACT_KEYS:
            if fk in p and not (isinstance(p[fk], dict) and SOURCE_KEYS <= set(p[fk]) and p[fk]["run"]):
                bad.append(f"{k}.{fk}")
        for fk in ("first_seen", "status_source"):
            if fk not in p:
                bad.append(f"{k}.{fk}")
    return bad


def remembered_live(m):
    return [] if not m else [(p["board"], p["id"]) for p in m["postings"].values() if p["status"] == "live"]


def seen_ids(m, board):
    """Memory v's seen ids for check 2, or None if memory has no such board."""
    if not m or board not in m["boards"]:
        return None
    return set(m["boards"][board]["seen_ids"])
