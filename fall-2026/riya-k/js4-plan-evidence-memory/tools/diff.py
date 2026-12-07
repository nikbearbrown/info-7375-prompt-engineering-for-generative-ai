"""Diff two memory versions (PLAN.md §6: diffs are by version pair, not by day name).

    python3 tools/diff.py --from 2 --to 4 [--out runs/diffs/v2-v4.md]

Both version files are loaded from disk and sha256-verified. Every row says where the fact came from.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4.vstore import VStore  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def diff(a, b):
    rows, out = {}, []
    for board in sorted(set(a["boards"]) | set(b["boards"])):
        pa, pb = a["boards"].get(board, {}).get("postings", {}), b["boards"].get(board, {}).get("postings", {})
        listed_a = {i for i, r in pa.items() if r["status"] == "listed" or r["status"].endswith("lookup_live")}
        added = sorted(i for i in pb if i not in pa)
        changed = sorted(i for i in pb if i in pa and pa[i]["status"] != pb[i]["status"])
        rows[board] = {"in_a": len(pa), "in_b": len(pb), "listed_a": len(listed_a), "added": added, "changed": changed}
        out.append((board, rows[board], pa, pb))
    return out


def markdown(va, vb, a, b, d, sample=5):
    L = [f"# Memory diff v{va} -> v{vb}", "",
         f"- v{va}: {a.get('day_label')} · written by {a.get('written_by')} at {a.get('written_at')}",
         f"- v{vb}: {b.get('day_label')} · written by {b.get('written_by')} at {b.get('written_at')}",
         "- Both files loaded from `runs/memory/versions/` and sha256-verified.", "",
         "| board | postings remembered v%s | v%s | added (first seen in v%s) | status changed |" % (va, vb, vb),
         "|---|---|---|---|---|"]
    for board, r, pa, pb in d:
        L.append(f"| {board} | {r['in_a']} | {r['in_b']} | {len(r['added'])} | {len(r['changed'])} |")
    L += ["", "## Status changes, by kind", ""]
    for board, r, pa, pb in d:
        kinds = {}
        for i in r["changed"]:
            kinds.setdefault((pa[i]["status"], pb[i]["status"]), []).append(i)
        for (s1, s2), ids in sorted(kinds.items()):
            L.append(f"- **{board}**: `{s1}` -> `{s2}`: {len(ids)}")
    L += ["", f"## Examples (first {sample} per board and kind, with sources)", "",
          "| board | id | title | v%s status | v%s status | source of the v%s fact |" % (va, vb, vb), "|---|---|---|---|---|---|"]
    for board, r, pa, pb in d:
        for i in r["added"][:sample]:
            s = pb[i]["first_seen"]
            L.append(f"| {board} | {i} | {pb[i]['title']} | (absent) | {pb[i]['status']} | first_seen: {s['run_id']} ({s['kind']}) `{s['raw']}` |")
        for i in r["changed"][:sample]:
            p = pb[i]
            src = p.get("gone_source") or p.get("missing_source") or p.get("live_source") or {}
            L.append(f"| {board} | {i} | {p['title']} | {pa[i]['status']} | {p['status']} | {src} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="va", type=int, required=True)
    ap.add_argument("--to", dest="vb", type=int, required=True)
    ap.add_argument("--mem", default=str(ROOT / "runs" / "memory"))
    ap.add_argument("--out")
    x = ap.parse_args()
    s = VStore(x.mem, "memory")
    a, _ = s.load_version(x.va)
    b, _ = s.load_version(x.vb)
    md = markdown(x.va, x.vb, a, b, diff(a, b))
    if x.out:
        Path(x.out).parent.mkdir(parents=True, exist_ok=True)
        Path(x.out).write_text(md)
    print(md)


if __name__ == "__main__":
    main()
