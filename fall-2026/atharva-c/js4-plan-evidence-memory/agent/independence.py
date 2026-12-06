"""How independent are workers A and B? Measured, not asserted.

    python3 -m agent.independence

Uses the notes each worker wrote on Day 1 (notes/history/notes-v0002.json, seeded
Nov 23 data) and my 90 hand labels from JS3 (labels/dev.csv + labels/heldout.csv,
committed in JS3 before any filter code). Also reports A/B agreement on all
Day 2 postings (notes-v0004.json). Writes out/independence.txt.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path


def load_notes(v):
    return json.loads(Path(f"notes/history/notes-v{v:04d}.json").read_text())["data"]["notes"]


def main() -> int:
    n1 = load_notes(2)
    labels = []
    for f in ("labels/dev.csv", "labels/heldout.csv"):
        labels += list(csv.DictReader(open(f, encoding="utf-8")))
    out = []
    P = lambda *a: out.append(" ".join(str(x) for x in a))
    P("Independence of worker A (rules-v1.2: title+location+text) and worker B (title-loc-v1: title+location only)")
    P(f"Day 1 notes v2 (SEEDED Nov 23 data) vs {len(labels)} hand labels (JS3 dev 45 + heldout 45)")
    wrong = {"A": set(), "B": set()}
    for w in ("A", "B"):
        c = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        for r in labels:
            mine, got = r["my_label"] == "keep", n1[r["uid"]][w]["keep"]
            k = ("t" if mine == got else "f") + ("p" if got else "n")
            c[k] += 1
            if mine != got:
                wrong[w].add(r["uid"])
        P(f"  {w}: tp {c['tp']} fp {c['fp']} fn {c['fn']} tn {c['tn']}  errors {len(wrong[w])}")
    both = wrong["A"] & wrong["B"]
    P(f"  errors made by both: {len(both)};  only A: {len(wrong['A'] - wrong['B'])};  only B: {len(wrong['B'] - wrong['A'])}")
    pa, pb = len(wrong["A"]) / len(labels), len(wrong["B"]) / len(labels)
    P(f"  if errors were independent, expected both-wrong ≈ {pa * pb * len(labels):.1f} of {len(labels)}; observed {len(both)}")
    if wrong["B"]:
        P(f"  P(A wrong | B wrong) = {len(both)}/{len(wrong['B'])}   vs   P(A wrong) = {len(wrong['A'])}/{len(labels)}")
    for u in sorted(both):
        r = next(x for x in labels if x["uid"] == u)
        P(f"    both wrong: {u}  my label {r['my_label']}  A keep {n1[u]['A']['keep']}  B keep {n1[u]['B']['keep']}  | {r['title']}")
    agree = sum(1 for r in labels if n1[r["uid"]]["A"]["keep"] == n1[r["uid"]]["B"]["keep"])
    P(f"  A and B agree on {agree}/{len(labels)} labeled postings")
    n2 = load_notes(4)
    day2 = [u for u, ws in n2.items() if ws.get("A", {}).get("run_id", "").startswith("run-")]
    ag2 = sum(1 for u in day2 if n2[u]["A"]["keep"] == n2[u]["B"]["keep"])
    ak = sum(1 for u in day2 if n2[u]["A"]["keep"])
    bk = sum(1 for u in day2 if n2[u]["B"]["keep"])
    bothk = sum(1 for u in day2 if n2[u]["A"]["keep"] and n2[u]["B"]["keep"])
    P(f"Day 2 live (notes v4, {len(day2)} postings): A keeps {ak}, B keeps {bk}, both keep {bothk}, agree on {ag2}/{len(day2)}")
    Path("out/independence.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
