"""Show what changed between two versions of the memory file, with the source of every changed fact.

    python scripts/memory_diff.py results/memory-v1-after-seeded.json data/state/memory.json results/two-day-diff.md

Reads only. "Fresh is not true" shows up here: a posting memory version 1 listed as live (source: the seeded snapshot) that
version 2 lists as gone (source: a lookup that returned HTTP 404, or the weaker listing-absent label).
"""
import json
import sys
from collections import Counter
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(old_path, new_path, out_path):
    old, new = load(old_path), load(new_path)
    lines = [f"# Memory diff: version {old['version']} -> version {new['version']}", "",
             "Titles are posting text, shown as data in backticks.", ""]
    total = Counter()
    sections = []
    for key in sorted(new["boards"]):
        ob = old["boards"].get(key, {"postings": {}})["postings"]
        nb = new["boards"][key]["postings"]
        c = Counter()
        rows = {"new": [], "gone-404": [], "gone-weak": [], "revived": [], "kept-live-200": []}
        for pid, rec in nb.items():
            before = ob.get(pid)
            if before is None:
                c["new"] += 1
                rows["new"].append((pid, rec))
            elif before["status"] == "live" and rec["status"] == "gone":
                kind = "gone-404" if rec["gone"]["evidence"] == "lookup-404" else "gone-weak"
                c[kind] += 1
                rows[kind].append((pid, rec))
            elif before["status"] == "gone" and rec["status"] == "live":
                c["revived"] += 1
            elif before["status"] == "live" and rec["status"] == "live" and \
                    rec["last_seen"]["source"].startswith("lookup:") and before["last_seen"] != rec["last_seen"]:
                c["kept-live-200"] += 1
            elif before["status"] == "live" and rec["status"] == "live" and rec["last_seen"] == before["last_seen"]:
                c["unchanged (not seen today)"] += 1
        total.update(c)
        sections.append((key, c, rows, len(ob), len(nb)))

    lines += ["## Totals", "", "| What | Postings |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(total.items())] + [""]
    lines += ["## Per board", "", "| Board | In v1 | In v2 | new | gone (lookup 404) | gone (weaker) | unchanged, not seen today |",
              "|---|---|---|---|---|---|---|"]
    for key, c, rows, n_old, n_new in sections:
        lines.append(f"| {key} | {n_old} | {n_new} | {c['new']} | {c['gone-404']} | {c['gone-weak']} | {c['unchanged (not seen today)']} |")
    lines += ["", "## Fresh is not true: memory v1 said live, the source says gone (lookup HTTP 404)", ""]
    for key, c, rows, *_ in sections:
        for pid, rec in rows["gone-404"]:
            lines.append(f"- `{key}` #{pid} `{rec['title']}`")
            lines.append(f"  - v1 said live, source: {old['boards'][key]['postings'][pid]['last_seen']['source']}")
            lines.append(f"  - v2 says gone, source: {rec['gone']['source']}")
    lines += ["", "## Boards where the drop guard left memory untouched (suspect)", ""]
    for key, c, rows, n_old, n_new in sections:
        if c["unchanged (not seen today)"] and not (c["new"] or c["gone-404"] or c["gone-weak"]):
            lines.append(f"- `{key}`: {c['unchanged (not seen today)']} remembered postings unchanged, no new, no gone recorded")
    Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
