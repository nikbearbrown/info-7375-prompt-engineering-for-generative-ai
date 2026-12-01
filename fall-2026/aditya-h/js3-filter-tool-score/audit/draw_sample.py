"""Draw the reject-audit sample (seeded, so anyone can redraw the same rows). Judges nothing itself.

Part A  30 rejects drawn UNIFORMLY at random from all rejects: the only part that supports a rate.
Part B  closest calls near the threshold (purposive, not random-rate evidence):
          every kept posting at exactly the threshold score (4),
          6 random role-word rejects (rejected only for location),
          6 random no-role-word US rejects whose title contains product/program/growth/analyst/strategy.
Part C  10 kept postings drawn at random.
Usage: python3 audit/draw_sample.py runs/<run-id>
"""
import csv
import json
import pathlib
import random
import sys

SEED = 20261130
HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from evidence import _role_sentence, sentences  # noqa: E402
from filter import THRESHOLD, load_collection  # noqa: E402

run = pathlib.Path(sys.argv[1])
res = json.loads((run / "filter-v1.1.json").read_text())
posts = {p["id"]: p for p in load_collection(run)[0]}
rej, kept = res["rejected"], res["kept"]
rng = random.Random(SEED)
sorted_ids = lambda xs: sorted(xs, key=lambda s: s["id"])
A = rng.sample(sorted_ids(rej), 30)
used = {s["id"] for s in A}
pool = lambda xs: [s for s in sorted_ids(xs) if s["id"] not in used]
B = [s for s in sorted_ids(kept) if s["score"] == THRESHOLD]
B += rng.sample(pool([s for s in rej if s["role_word"]]), 6)
near = [s for s in rej if not s["role_word"] and s["us"] and
        any(w in s["title"].lower() for w in ("product", "program manager", "growth", "analyst", "strategy"))]
B += rng.sample(pool(near), 6)
used |= {s["id"] for s in B}
C = rng.sample(pool(kept), 10)


def snippet(p):
    role = [x for x in sentences(p["text"]) if _role_sentence(x)]
    return (role[0] if role else p["text"][:200])[:180]


rows = []
for part, items in (("A-random-reject", A), ("B-closest-call", B), ("C-random-kept", C)):
    for s in items:
        p = posts[s["id"]]
        rows.append({"n": len(rows) + 1, "part": part, "id": s["id"], "title": s["title"].strip(),
                     "location": p["location_name"][:80], "us_by_filter": s["us"], "filter_decision": s["decision"],
                     "filter_score": s["score"], "filter_reason": s["reason"], "snippet": snippet(p),
                     "hand_verdict": "", "hand_note": ""})
with (HERE / "audit" / "sample.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(rows)
print(f"seed {SEED}: A={len(A)} B={len(B)} C={len(C)} total={len(rows)} -> audit/sample.csv")
