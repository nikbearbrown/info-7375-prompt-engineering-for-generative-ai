"""Diff two saved memory versions (logs/memory_history/v<N>.json).

    python3 tools/memory_diff.py 1 2

Prints per-board seen/last-fetch counts, the run JS4 recorded, every status
change with its source, and the check-2 rows from the newer version's
checks file where JS2's report and memory disagree.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
H = ROOT / "logs" / "memory_history"


def load(n):
    return json.loads((H / f"v{n}.json").read_text())


def main(a, b):
    A, B = load(a), load(b)
    print(f"memory v{a} (written {A['written_at']} by {A['written_by']})")
    print(f"memory v{b} (written {B['written_at']} by {B['written_by']})")
    print()
    print(f"{'board':<10}{'seen v' + str(a):>10}{'seen v' + str(b):>10}{'fetch v' + str(a):>10}{'fetch v' + str(b):>10}"
          f"{'new':>6}{'removed':>9}")
    for bd in sorted(set(A["boards"]) | set(B["boards"])):
        x, y = A["boards"].get(bd), B["boards"].get(bd)
        r = y["runs"][-1]
        print(f"{bd:<10}{len(x['seen_ids']) if x else 0:>10}{len(y['seen_ids']):>10}"
              f"{len(x['last_fetch_ids']) if x else 0:>10}{len(y['last_fetch_ids']):>10}"
              f"{len(r.get('new_ids', [])):>6}{len(r.get('removed_ids', [])):>9}   (run {r['run']}, baseline={r.get('baseline')})")
    print()
    changes = Counter()
    gone = []
    for k, p in B["postings"].items():
        q = A["postings"].get(k)
        if q is None:
            changes["added (first seen in v%d)" % b] += 1
        elif q["status"] != p["status"]:
            changes[f"{q['status']} -> {p['status']}"] += 1
            if p["status"] == "gone":
                gone.append((q, p))
        elif q.get("last_seen_live") != p.get("last_seen_live"):
            changes["still live, last_seen_live refreshed"] += 1
    print("posting-level changes:")
    for c, n in sorted(changes.items()):
        print(f"  {c}: {n}")
    print()
    print(f"live -> gone ({len(gone)}), by board:", dict(Counter(p["board"] for _, p in gone)))
    for q, p in gone[:6]:
        print(f"  {p['board']}:{p['id']}  {p['title']!r}")
        print(f"     v{a}: status {q['status']}  since {q['status_source']['run']} ({q['status_source']['at']}),"
              f" evidence {q['status_source']['evidence_file'].split('/')[-1]}")
        print(f"     v{b}: status {p['status']}  by check {p['status_source']['check']!r} in run "
              f"{p['status_source']['run']}: {p['status_source'].get('detail')}")
    run = B["written_by"].split(":")[0]
    cf = ROOT / "logs" / f"checks_{run}.json"
    if cf.exists():
        rows = [r for r in json.loads(cf.read_text())["rows"] if r["check"] == "new"]
        print()
        print(f"check 2 (new) on run {run}'s relevant postings, JS2 report vs memory v{a}:")
        for r in rows:
            print(f"  {r['board']}:{r['id']}  {r['claim']}  memory says new={r['memory_says_new']}  -> {r['result']}")


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
