"""The JS4 diff and summary (PLAN.md v0.2 sections 2 and 7).

The diff compares today's listing with the frozen pre-run memory, per board:
new (present, not in pre-run memory), still_present (present, pre-run status live),
reappeared (present, pre-run status gone or unknown), absent (in pre-run memory, not present),
confirmed_gone (absent, lookup 404), lookup_live (absent, lookup 200 with matching id),
unresolved (absent and neither confirmed gone nor found live, and not already gone),
previously_gone_absent (absent and already gone before the run), and changed (present in
both with a different compared field).

"new" means new to JS4 memory since the imported JS3 baseline (memory.SCOPE). A board whose
listing failed or was flagged anomalous gets diff_available = false and null aggregate counts;
individual lookup results are still reported, with the listing outcome beside them.
"""

from . import js4limits
from .listing_gate import ACCEPTED, posting_facts
from .memory import SCOPE

COUNTED = ("new", "still_present", "reappeared", "absent", "confirmed_gone", "lookup_live",
           "unresolved", "previously_gone_absent", "changed")


def _sorted(ids):
    return sorted(ids, key=lambda x: (str(type(x)), x))


def board_diff(result: dict, pre_doc: dict) -> dict:
    key, provider = result["board"], result["provider"]
    prerun = {rec["posting_id"]: rec for rec in pre_doc["postings"].values()
              if f"{rec['provider']}/{rec['board']}" == key}
    gate = result.get("_gate_obj")
    lookups = result.get("lookups") or {}
    looked = lookups.get("results", {})
    gone = _sorted(pid for pid, r in looked.items() if r["result"] == "gone")
    live = _sorted(pid for pid, r in looked.items() if r["result"] == "live")
    diff = {"board": key, "listing_outcome": result["listing_outcome"],
            "listing_reasons": gate.reasons if gate is not None else ["not attempted"],
            "diff_available": gate is not None and gate.outcome == ACCEPTED,
            "lookups": {"candidates": lookups.get("candidates"), "selected": lookups.get("selected"),
                        "not_selected_cap": lookups.get("not_selected_cap"),
                        "unchecked": lookups.get("unchecked"), "stopped_by": lookups.get("stopped_by"),
                        "results": {str(pid): r for pid, r in looked.items()}} if result.get("lookups") else None,
            "confirmed_gone": gone, "lookup_live": live}
    if not diff["diff_available"]:
        for name in COUNTED:
            if name not in ("confirmed_gone", "lookup_live"):
                diff[name] = None
        diff["unavailable_reason"] = (f"listing {result['listing_outcome']}: "
                                      + "; ".join(diff["listing_reasons"]))
        return diff
    present = set(gate.unique_ids)
    absent = set(prerun) - present
    diff["new"] = _sorted(present - set(prerun))
    diff["still_present"] = _sorted(p for p in present & set(prerun) if prerun[p]["status"]["value"] == "live")
    diff["reappeared"] = _sorted(p for p in present & set(prerun) if prerun[p]["status"]["value"] != "live")
    diff["absent"] = _sorted(absent)
    diff["previously_gone_absent"] = _sorted(p for p in absent if prerun[p]["status"]["value"] == "gone")
    diff["unresolved"] = _sorted(absent - set(gone) - set(live) - set(diff["previously_gone_absent"]))
    changed = {}
    for pid in _sorted(present & set(prerun)):
        now = posting_facts(provider, gate.records[pid])
        before = {k: f["value"] for k, f in prerun[pid]["facts"].items()}
        fields = sorted(f for f in set(now) | set(before) if (f in now) != (f in before) or now.get(f) != before.get(f))
        if fields:
            changed[str(pid)] = fields
    diff["changed"] = changed
    return diff


def build(*, run_id, mode, started_at, exit_name, exit_code, budget, elapsed_s, pre, board_results,
          pre_doc, workers, final_version, fatal, threads_unfinished) -> tuple[dict, dict]:
    diffs = [board_diff(r, pre_doc) for r in board_results]
    boards = []
    for r, d in zip(board_results, diffs):
        gate = r.get("gate") or {}
        lk = d["lookups"]
        entry = {
            "board": r["board"], "worker": r["worker"], "listing_outcome": r["listing_outcome"],
            "listing_reasons": d["listing_reasons"], "raw_path": (r.get("fetch") or {}).get("raw_path"),
            "unique_ids": gate.get("unique_ids"), "jobs_in_response": gate.get("jobs_in_response"),
            "exact_duplicates_removed": gate.get("exact_duplicates_removed"),
            "conflicting_ids": len(gate["conflicting_ids"]) if gate.get("conflicting_ids") is not None else None,
            "declared_total": gate.get("declared_total"), "total_check": gate.get("total_check"),
            "baseline_count": gate.get("baseline_count"),
            "diff_available": d["diff_available"],
        }
        for name in COUNTED:
            value = d[name]
            entry[name] = None if value is None else len(value)
        entry["new_ids"] = d["new"]
        entry["lookups"] = None if lk is None else {
            "candidates": len(lk["candidates"]), "selected": len(lk["selected"]),
            "not_selected_cap": len(lk["not_selected_cap"]), "checked": len(lk["results"]),
            "unchecked": len(lk["unchecked"]), "unchecked_ids": lk["unchecked"],
            "results": {pid: v["result"] for pid, v in lk["results"].items()}}
        boards.append(entry)
    commits = [s for w in workers for s in w.write["submissions"] if s["result"] == "committed"]
    rejected = [s for w in workers for s in w.write["submissions"] if s["result"] == "rejected"]
    summary = {
        "run_id": run_id, "mode": mode, "scope": SCOPE, "started_at": started_at,
        "exit": exit_name, "exit_code": exit_code, "error": fatal,
        "limits": {k: v for k, v in js4limits.as_dict().items() if not isinstance(v, str)},
        "attempts_used": budget.attempts_used, "budget_limit_hit": budget.limit_hit,
        "elapsed_s": elapsed_s,
        "threads_unfinished": threads_unfinished,
        "pre_run_memory": pre,
        "memory": {"final_version": final_version,
                   "commits": len(commits), "rejected_writes": len(rejected),
                   "workers": {w.name: w.write["status"] for w in workers}},
        "boards": boards,
    }
    diff = {"run_id": run_id, "mode": mode, "scope": SCOPE, "pre_run_memory": pre, "boards": diffs}
    return summary, diff
