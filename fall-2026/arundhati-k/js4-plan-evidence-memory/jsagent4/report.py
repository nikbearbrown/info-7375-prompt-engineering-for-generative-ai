"""S5 summarise + the two-day diff. Every number in the summary is tagged with the trace key it came from,
so C-SUMMARY can recompute it. `plant` deliberately changes one shown number (the planted-error test)."""
from collections import Counter
from pathlib import Path

from . import collect


def diff(day1, day2):
    """day1/day2: lists of normalised postings. Changed = same id, different title or location."""
    a, b = {p["id"]: p for p in day1}, {p["id"]: p for p in day2}
    changed = [{"id": i, "field": f, "day1": a[i][f], "day2": b[i][f]}
               for i in sorted(a.keys() & b.keys()) for f in ("title", "location") if a[i][f] != b[i][f]]
    return {"added": sorted(b.keys() - a.keys()), "removed": sorted(a.keys() - b.keys()), "changed": changed,
            "kept": len(a.keys() & b.keys())}


def _snapshot(raw_root, board, day, earlier_ok):
    """Postings for one board on `day`; if that day failed and earlier_ok, the last successful earlier day."""
    days = sorted(d.name for d in Path(raw_root).iterdir() if d.is_dir() and d.name <= day)
    for d in reversed(days if earlier_ok else [day]):
        if d not in days:
            continue
        posts, rep = collect.collect(Path(raw_root) / d, offline=True, boards=[board])
        if rep.get(board, {}).get("status") == "ok":
            return d, posts
        if not earlier_ok:
            return None, rep.get(board, {}).get("error", "missing")
    return None, "no successful snapshot on or before " + day


def diff_days(raw_root, day1, day2):
    """PLAN s4 rule added 2026-11-30 (review R1): per board, day 1 side = the last successful snapshot on or before
    day1; day 2 side = day2 only. A board failed on day2, or with no earlier success, is 'incomplete': it adds
    nothing to added/removed/changed, so a failure never reads as postings removed."""
    a, b, boards = [], [], {}
    for board in collect.BOARDS:
        d2, p2 = _snapshot(raw_root, board, day2, earlier_ok=False)
        d1, p1 = _snapshot(raw_root, board, day1, earlier_ok=True)
        if d1 is None or d2 is None:
            boards[board] = {"status": "incomplete",
                             "reason": f"day2 ({day2}): {p2}" if d2 is None else f"day1 side: {p1}"}
            continue
        boards[board] = {"status": "compared", "day1_snapshot": d1, "day2_snapshot": d2}
        a += p1
        b += p2
    out = diff(a, b)
    out["boards"] = boards
    return out


def trace_numbers(postings, checks, d=None):
    t = {"postings": len(postings), "checks": len(checks)}
    by = Counter((c["check"], c["verdict"]) for c in checks)
    for (chk, v), n in by.items():
        t[f"{chk}.{v}"] = n
    if d:
        t.update({"diff.added": len(d["added"]), "diff.removed": len(d["removed"]), "diff.changed": len(d["changed"]),
                  "diff.kept": d["kept"]})
    return t


def render(trace, label, plant=None):
    """plant=(key, wrong_value) writes a wrong number for that key: the generator's mistake, on purpose."""
    shown = dict(trace)
    if plant:
        shown[plant[0]] = plant[1]
    lines = [f"# Run summary: {label}", ""]
    for k in sorted(shown):
        lines.append(f"- <!-- key:{k} --> {k}: {shown[k]}")
    return "\n".join(lines) + "\n"
