"""Splits Isaac's 60 hand labels into dev (30) and held-out (30), before anything is tuned (R29, D24).

Why stratified by batch and label: batch 1 is mostly title / location cuts, batch 2 is decided by
steps 3-6, and apply is rare (11 of 60). A plain random split could put almost every apply on one
side and leave the held-out set unable to measure the D12 lines. Within each (batch, label) group
the order is shuffled with a fixed seed and alternated dev / held-out, so anyone can rerun it.

Labels are read case-insensitively ("Apply" = apply); Isaac's files are not changed.
Run: python3 labels/split.py   (writes labels/split.json)
"""

import csv
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 7375


def main() -> None:
    groups = defaultdict(list)
    for batch, name in (("b1", "labels.csv"), ("b2", "labels_b2.csv")):
        with open(HERE / name, newline="") as f:
            for r in csv.DictReader(f):
                label = r["label"].strip().lower()
                assert label in ("apply", "skip"), (name, r["n"], r["label"])
                groups[(batch, label)].append(f"{batch}:{r['board']}:{r['posting_id']}")
    rng = random.Random(SEED)
    dev, held = [], []
    flip = False                    # carried across groups so odd-sized groups balance out
    for key in sorted(groups):
        ids = sorted(groups[key])
        rng.shuffle(ids)
        for i in ids:
            (held if flip else dev).append(i)
            flip = not flip
    out = {"seed": SEED, "method": "stratified by batch and label, shuffled, alternated (labels/split.py)",
           "dev": sorted(dev), "held_out": sorted(held),
           "counts": {f"{b}/{l}": len(v) for (b, l), v in sorted(groups.items())}}
    (HERE / "split.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"dev {len(dev)}, held-out {len(held)}", out["counts"])


if __name__ == "__main__":
    main()
