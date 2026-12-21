"""Builds the evaluation postings and reads Isaac's labels for one side of the split (F9).

Why its own module: run_eval.py (which calls the agent) and recompute.py (which must not) both need
the labels, and the agent must see exactly the Posting text it sees in a real run. So postings are
rebuilt from the saved raw job objects through the agent's own board adapters (Ashby pay included),
never from the label sheets, which were reformatted for reading.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "evidence" / "raw" / "2026-12-19T225055Z"
ATS = {"stripe": "greenhouse", "cloudflare": "greenhouse", "openai": "ashby"}


def labels() -> dict[str, dict]:
    """key 'b1:board:id' -> {label, step, reason}. Case-insensitive ('Apply' = apply); files unchanged."""
    out = {}
    for batch, name in (("b1", "labels.csv"), ("b2", "labels_b2.csv")):
        with open(ROOT / "labels" / name, newline="") as f:
            for r in csv.DictReader(f):
                out[f"{batch}:{r['board']}:{r['posting_id']}"] = {
                    "label": r["label"].strip().lower(), "step": r["step"].strip(), "reason": r["reason"].strip()}
    return out


def side_keys(side: str) -> list[str]:
    split = json.loads((ROOT / "labels" / "split.json").read_text())
    return split[{"dev": "dev", "held_out": "held_out"}[side]]


def postings(keys: list[str]) -> dict:
    """key -> Posting, through the agent's adapters on the committed raw job objects."""
    import sys
    sys.path.insert(0, str(ROOT))
    from agent.boards import ashby, greenhouse
    parsers = {"greenhouse": greenhouse, "ashby": ashby}
    out = {}
    for batch, fname in (("b1", "picked.json"), ("b2", "picked_b2.json")):
        picked = json.loads((RAW / fname).read_text())
        for board, jobs in picked.items():
            body = json.dumps({"jobs": jobs}).encode()
            for p in parsers[ATS[board]].parse(body):
                k = f"{batch}:{board}:{p.id}"
                if k in keys:
                    out[k] = p
    missing = set(keys) - set(out)
    assert not missing, f"no raw posting for {sorted(missing)}"
    return out
