"""Splits eval/cases/all_cases.json into dev.json and heldout.json.

Run once, before any checker code exists, and commit the result.
The split is stratified by category with a fixed seed, so it can be re-derived.
Rule for the rest of the project: tune only against dev.json.
heldout.json is opened only for the final reported evaluation.
"""
import json
import random
from collections import defaultdict
from pathlib import Path

SEED = 7375
HELDOUT_SHARE = 0.4

here = Path(__file__).parent / "cases"
cases = json.loads((here / "all_cases.json").read_text())

by_cat = defaultdict(list)
for c in cases:
    by_cat[c["category"]].append(c)

rng = random.Random(SEED)
dev, heldout = [], []
for cat in sorted(by_cat):
    group = sorted(by_cat[cat], key=lambda c: c["id"])
    rng.shuffle(group)
    n_hold = max(1, round(len(group) * HELDOUT_SHARE))
    heldout += group[:n_hold]
    dev += group[n_hold:]

(here / "dev.json").write_text(json.dumps(dev, indent=2) + "\n")
(here / "heldout.json").write_text(json.dumps(heldout, indent=2) + "\n")
print(f"dev: {len(dev)}  heldout: {len(heldout)}")
for name, part in (("dev", dev), ("heldout", heldout)):
    print(f"  {name}: " + ", ".join(sorted(c["id"] for c in part)))
