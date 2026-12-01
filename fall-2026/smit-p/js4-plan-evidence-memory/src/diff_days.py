"""The two-day diff and one case where fresh is not true, from the saved memory versions.

    python3 src/diff_days.py          # writes evidence/two-day-diff.md

Day 1 = memory version 2 (replay of the saved 2026-11-14 live responses). Day 2 = memory version 4
(live run 2026-11-28). Both files are kept as memory/state.v2.json and memory/state.v4.json.
"""
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(v):
    with open(os.path.join(ROOT, "memory", f"state.v{v}.json"), encoding="utf-8") as f:
        doc = json.load(f)
    return doc, doc["data"]["boards"]


def main():
    d1doc, d1 = load(2)
    d2doc, d2 = load(4)
    lines = ["# Two-day diff", "",
             f"Day 1: memory **v2**, written {d1doc['written_at']} by {d1doc['written_by']} in run `{d1doc['run_id']}` "
             "(a replay of the saved 2026-11-14 live responses).  ",
             f"Day 2: memory **v4**, written {d2doc['written_at']} by {d2doc['written_by']} in run `{d2doc['run_id']}` (live).", "",
             "| board | listed day 1 | listed day 2 | new | gone (404 + board 200) | missing, not checked (budget) | missing, cannot verify |",
             "|---|---|---|---|---|---|---|"]
    for b in sorted(d2):
        p1, p2 = d1[b]["postings"], d2[b]["postings"]
        st = Counter(p["status"] for p in p2.values())
        new = sum(1 for i in p2 if i not in p1)
        lines.append(f"| {b} | {sum(1 for p in p1.values() if p['status'] == 'listed')} | {st['listed']} | {new} | "
                     f"{st['gone']} | {st['missing_not_checked']} | {st['missing_unverified']} |")
    gone = [(b, i, p) for b in sorted(d2) for i, p in sorted(d2[b]["postings"].items()) if p["status"] == "gone"]
    b, i, p = gone[0]
    was = d1[b]["postings"][i]
    lines += ["", "## Fresh is not true: one posting", "",
              f"**{b} · {i} · «{p['title']}»**", "",
              "| when | what memory said | where it came from |", "|---|---|---|",
              f"| day 1 (v2) | status **{was['status']}** | {was['last_seen']['source']} `{was['last_seen']['url']}`, fetched "
              f"{was['last_seen']['fetched_at']}, raw sha256 `{was['last_seen']['raw_sha256'][:16]}…`, run `{was['last_seen']['run_id']}` |",
              f"| day 2 (v4) | status **{p['status']}** | absent from the board list fetched {p['status_evidence']['board_list']['fetched_at']}; "
              f"single-posting lookup `{p['status_evidence']['lookup']['url']}` → HTTP {p['status_evidence']['lookup']['http']} "
              f"at {p['status_evidence']['lookup']['checked_at']} |", "",
              "Until day 2, memory said this job was open. Nothing in memory was stale by its own clock: it was the latest "
              "thing the agent had seen. Fresh means recently written. It does not mean true.", "",
              f"All {len(gone)} postings marked gone on day 2 have the same evidence (check C4). The postings counted as "
              "\"missing, not checked\" are the honest opposite: memory knows they left the board list, but no lookup "
              "proved they are gone, so they are not called gone."]
    out = os.path.join(ROOT, "evidence", "two-day-diff.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
