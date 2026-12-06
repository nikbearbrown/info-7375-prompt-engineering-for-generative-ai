"""Held-out labels for the score experiment, drawn 2026-11-30 BEFORE any rule change after the audit,
and judged by Aditya without seeing any experiment result. Excludes every audited posting.
10 kept (v1.1), 10 rejects with product/program/strategy/growth/analyst/designer/engineer titles, 10 uniform rejects.
Usage: python3 audit/draw_heldout.py runs/<run-id>
"""
import csv
import json
import pathlib
import random
import sys

SEED = 20261201
HERE = pathlib.Path(__file__).resolve().parents[1]
run = pathlib.Path(sys.argv[1])
res = json.loads((run / "filter-v1.1.json").read_text())
seen = {r["id"] for r in csv.DictReader((HERE / "audit" / "sample.csv").open())}
srt = lambda xs: sorted([s for s in xs if s["id"] not in seen], key=lambda s: s["id"])
rng = random.Random(SEED)
words = ("product", "program", "strategy", "growth", "analyst", "designer", "engineer")
k = rng.sample(srt(res["kept"]), 10)
near_pool = [s for s in srt(res["rejected"]) if any(w in s["title"].lower() for w in words) and s["us"]]
n = rng.sample(near_pool, 10)
used = {s["id"] for s in k + n}
u = rng.sample([s for s in srt(res["rejected"]) if s["id"] not in used], 10)
rows = [{"n": i + 1, "id": s["id"], "title": s["title"].strip()} for i, s in enumerate(sorted(k + n + u, key=lambda s: s["id"]))]
rng.shuffle(rows)
for i, r in enumerate(rows):
    r["n"] = i + 1
    r["hand_verdict"] = ""
with (HERE / "audit" / "heldout.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["n", "id", "title", "hand_verdict"], quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(rows)
print(f"seed {SEED}: {len(rows)} held-out postings -> audit/heldout.csv (shuffled; filter decision not shown)")
