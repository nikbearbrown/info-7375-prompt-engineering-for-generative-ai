"""PLAN.md §7 summary counts and the planted error (R6).

`build_summary` writes what the agent will say. `check_summary` requires every successful trace board in
the summary, then re-reads each included raw body, re-parses it with `claims.raw_index`, and recomputes
postings and the new/gone/retained sets without trusting trace counts or memory. It also requires the
prose to equal the rendered fields.
"""
import copy

from . import claims

FIELDS = ("postings", "new", "gone", "retained")


def render(boards):
    lines = []
    for board, f in boards.items():
        line = f"{board}: {f['postings']} postings"
        if "new" in f:
            line += f", {f['new']} new, {f['gone']} gone, {f['retained']} retained since 2026-11-10"
        lines.append(line)
    return "\n".join(lines)


def build_summary(trace):
    boards = {}
    for b in trace["boards"]:
        if b.get("outcome") != "ok":
            continue
        f = {"postings": b["postings"]}
        diff = (trace.get("diff") or {}).get(b["board"])
        if diff:
            f.update(new=len(diff["new"]), gone=len(diff["gone"]), retained=len(diff["retained"]))
        boards[b["board"]] = f
    return {"run_id": trace.get("run_id"), "day": trace.get("day"), "planted": False,
            "boards": boards, "text": render(boards)}


def plant(summary, *, board, field, value):
    """A LABELED planted error for the demonstration: one number changed in fields and prose."""
    s = copy.deepcopy(summary)
    s["boards"][board][field] = value
    s["text"] = render(s["boards"])
    s["planted"] = True
    s["label"] = f"PLANTED ERROR (demonstration only): {board}.{field} set to {value}"
    return s


def check_summary(summary, trace, ws):
    mismatches = []
    by_board = {b["board"]: b for b in trace["boards"] if b.get("outcome") == "ok"}
    for board in sorted(by_board.keys() - summary["boards"].keys()):
        mismatches.append({"board": board, "field": "board", "summary": "absent", "recomputed": "present"})
    for board, fields in summary["boards"].items():
        entry = by_board.get(board)
        if entry is None:
            mismatches.append({"board": board, "field": "board", "summary": "present", "recomputed": "absent"})
            continue
        ids = set(claims.raw_index(entry["ats"], ws.read_bytes(entry["raw_path"])))
        recomputed = {"postings": len(ids)}
        if entry.get("baseline_raw_path"):
            day1 = set(claims.raw_index(entry["ats"], ws.read_bytes(entry["baseline_raw_path"])))
            sets = claims.recompute_sets(day1, ids)
            recomputed.update({k: len(v) for k, v in sets.items()})
        for field in FIELDS:
            if field in fields or field in recomputed:
                if fields.get(field) != recomputed.get(field):
                    mismatches.append({"board": board, "field": field, "summary": fields.get(field),
                                       "recomputed": recomputed.get(field)})
    if summary.get("text") != render(summary["boards"]):
        mismatches.append({"board": None, "field": "text", "summary": summary.get("text"),
                           "recomputed": render(summary["boards"])})
    return {"ok": not mismatches, "check": "raw_recount", "mismatches": mismatches}
