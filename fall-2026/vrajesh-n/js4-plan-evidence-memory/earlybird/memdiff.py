"""S4 diff with the drop guard, and S9 build-memory-candidate (PLAN.md v2 table rows 2, 3, 4).

Memory is a belief about the past. A listing that lacks a remembered posting is evidence, not proof, so:
- a board that returns nothing, or loses more than half of at least 10 remembered live postings, is `suspect`:
  its memory is left alone and nothing on it becomes gone (review finding 4);
- a lookup that answers 200 for a "missing" posting overrides the listing: it stays live and the board is `suspect`;
- only a lookup 404 makes a clean `gone`; any other gone carries a label saying the evidence is weaker.
"""
import copy

GUARD_MIN, GUARD_FRAC = 10, 0.5


def _empty(status, baseline, remembered):
    return {"status": status, "baseline": baseline, "count": None, "new": [], "reappeared": [], "still_live": [],
            "missing": [], "lookup_live": [], "suspect_reason": None, "remembered_live": remembered}


def diff(memory, board_states, guard_min=GUARD_MIN, guard_frac=GUARD_FRAC):
    out = {}
    for key, st in board_states.items():
        mem_board = (memory.get("boards") or {}).get(key)
        remembered = {} if mem_board is None else mem_board["postings"]
        live = {i for i, r in remembered.items() if r["status"] == "live"}
        d = _empty("ok", mem_board is None, len(live))
        if st["status"] != "ok":
            d["status"] = "error"
            out[key] = d
            continue
        ids = {p["id"] for p in st["postings"]}
        d["count"] = len(ids)
        if mem_board is not None:
            d["new"] = sorted(ids - set(remembered))
            d["reappeared"] = sorted(i for i in ids if i in remembered and remembered[i]["status"] == "gone")
            d["still_live"] = sorted(live & ids)
            d["missing"] = sorted(live - ids)
            if live and not ids:
                d["status"], d["suspect_reason"] = "suspect", f"0 postings now, but memory holds {len(live)} live"
            elif len(live) >= guard_min and len(d["missing"]) > guard_frac * len(live):
                d["status"] = "suspect"
                d["suspect_reason"] = (f"{len(d['missing'])} of {len(live)} remembered live postings are absent "
                                       f"(more than {int(guard_frac * 100)}%)")
        out[key] = d
    return out


def apply_lookups(d, evidence):
    """A 200 from the posting's own endpoint beats absence from the listing: keep it live, distrust the board."""
    d = copy.deepcopy(d)
    for e in evidence:
        if e["evidence"] != "lookup-200":
            continue
        b = d[e["board"]]
        if e["id"] in b["missing"]:
            b["missing"].remove(e["id"])
            b["lookup_live"].append(e["id"])
            b["status"] = "suspect"
            n = len(b["lookup_live"])
            note = f"lookup returned 200 for {n} posting(s) the listing omitted"
            b["suspect_reason"] = note if not b["suspect_reason"] else f"{b['suspect_reason']}; {note}"
    return d


WEAK = {"no-endpoint": "no lookup endpoint", "budget-spent": "lookup budget spent",
        "lookup-error": "lookup failed", "skipped-replay": "lookup skipped on a replay day"}


def _rec(posting, day, source):
    return {"title": posting.get("title", ""), "url": posting.get("url"), "status": "live",
            "first_seen": {"day": day, "source": source}, "last_seen": {"day": day, "source": source}}


def build_candidate(memory, d, evidence, board_states, day, source_for):
    """Return the next memory (not yet versioned). The input is never mutated; postings are never deleted."""
    new = copy.deepcopy(memory)
    new.setdefault("boards", {})
    ev = {(e["board"], e["id"]): e for e in evidence}
    for key, info in d.items():
        if info["status"] == "error":
            continue
        board = new["boards"].setdefault(key, {"postings": {}})
        posts = board["postings"]
        if info["status"] == "suspect":
            for pid in info["lookup_live"]:
                posts[pid]["last_seen"] = {"day": day, "source": ev[(key, pid)]["source"]}
            continue
        source = source_for(key)
        by_id = {p["id"]: p for p in board_states[key]["postings"]}
        if info["baseline"]:
            for pid, p in by_id.items():
                posts[pid] = _rec(p, day, source)
            continue
        for pid in info["new"]:
            posts[pid] = _rec(by_id[pid], day, source)
        for pid in info["reappeared"]:
            posts[pid]["status"] = "live"
            posts[pid].pop("gone", None)
            posts[pid]["last_seen"] = {"day": day, "source": source}
        for pid in info["still_live"]:
            posts[pid]["last_seen"] = {"day": day, "source": source}
        for pid in info["missing"]:
            e = ev.get((key, pid))
            kind = e["evidence"] if e else "skipped-replay"
            if kind == "lookup-404":
                posts[pid]["status"] = "gone"
                posts[pid]["gone"] = {"day": day, "source": e["source"], "evidence": "lookup-404"}
            else:
                posts[pid]["status"] = "gone"
                posts[pid]["gone"] = {"day": day, "source": source,
                                      "evidence": f"listing-absent (weaker: {WEAK.get(kind, kind)})"}
    return new
