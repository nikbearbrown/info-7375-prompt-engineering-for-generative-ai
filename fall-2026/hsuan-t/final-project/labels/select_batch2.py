"""Picks batch 2: 20 more postings for Isaac to hand-label, from those that pass rule steps 1-2.

Why: in batch 1, 29 of 40 postings were cut at steps 1-2 (title, location), which the code
prefilter decides before Claude is ever called, and only 2 were labeled apply (Isaac, 2026-12-20).
A held-out set built from that cannot measure the D12 lines or tell Claude-reads + code-decides
from the rule-only baseline. Batch 2 takes postings the prefilter lets through, so every one is
decided by steps 3-6, where Claude's reading matters (D24).

Fair to the evaluation: the pick uses only the code prefilter (title words and location, no Claude,
no agent verdict at steps 3-6) and a fixed seed; batch-1 postings are excluded. Same raw capture as
batch 1 (evidence/raw/2026-12-19T225055Z, full files kept on this machine, SHA-256 in MANIFEST.txt).

Run: python3 labels/select_batch2.py
"""

import csv
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from agent.boards import ashby, greenhouse     # noqa: E402
from agent.decide import prefilter              # noqa: E402
from select_postings import BOARDS, postings    # noqa: E402

RAW = ROOT / "evidence" / "raw" / "2026-12-19T225055Z"
SEED = 20261220
N = 20


def main() -> None:
    out_csv = HERE / "labels_b2.csv"
    if out_csv.exists():
        with open(out_csv, newline="") as f:
            if any(r.get("label") for r in csv.DictReader(f)):
                raise SystemExit("labels_b2.csv already has labels; not overwriting it")
    profile = json.loads((ROOT / "personas" / "aarav-patel.profile.json").read_text())
    with open(HERE / "labels.csv", newline="") as f:
        batch1 = {(r["board"], r["posting_id"]) for r in csv.DictReader(f)}

    passing = set()
    for board, (ats, _) in BOARDS.items():
        body = (RAW / f"{board}.json").read_bytes()
        parser = greenhouse if ats == "greenhouse" else ashby
        for p in parser.parse(body):
            if prefilter(p, profile) is None:
                passing.add((board, str(p.id)))
    pool = []
    for board, (ats, _) in BOARDS.items():
        pool += [p for p in postings(board, ats, (RAW / f"{board}.json").read_bytes())
                 if (board, p["id"]) in passing and (board, p["id"]) not in batch1]
    pool.sort(key=lambda p: (p["board"], p["id"]))      # same order every run
    chosen = random.Random(SEED).sample(pool, N)

    lines = ["# Batch 2: 20 postings to label (final project)", "",
             f"Source: `{RAW.relative_to(ROOT)}/` (same capture as batch 1). Picked by `labels/select_batch2.py`, seed {SEED}.",
             f"Pool: {len(pool)} postings that pass steps 1-2 (code prefilter), batch 1 excluded.",
             "Label each one in `labels/labels_b2.csv` with `labels/LABELING_RULE.md`. The agent's verdicts are not shown.", ""]
    for i, p in enumerate(chosen, 1):
        lines += [f"## {i}. {p['title']}  ({p['board']}, id {p['id']})", "",
                  f"- **location:** {p['location'] or '(none written)'}", f"- **link:** {p['url']}", "",
                  p["text"], "", "---", ""]
    (HERE / "postings_to_label_b2.md").write_text("\n".join(lines))
    rows = ["n,board,posting_id,title,label,step,missing_required,reason"]
    for i, p in enumerate(chosen, 1):
        rows.append(f'{i},{p["board"]},{p["id"]},"{p["title"].replace(chr(34), chr(34) * 2)}",,,,')
    out_csv.write_text("\n".join(rows) + "\n")

    keep = {(p["board"], p["id"]) for p in chosen}
    picked = {b: [j for j in json.loads((RAW / f"{b}.json").read_bytes())["jobs"] if (b, str(j["id"])) in keep]
              for b in BOARDS}
    (RAW / "picked_b2.json").write_text(json.dumps(picked, indent=1, ensure_ascii=False))
    print(f"pool {len(pool)}, picked {len(chosen)}:", {b: len(v) for b, v in picked.items()})


if __name__ == "__main__":
    main()
