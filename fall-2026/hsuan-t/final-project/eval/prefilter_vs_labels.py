"""Did the code prefilter (steps 1-2, no Claude) ever cut a posting Isaac would apply to?

Why: audit F11 says batch 2 cannot show this, because batch 2 was picked only from postings that
already passed the prefilter. Isaac asked (2026-12-20) for a separate check. Batch 1 was picked
from all postings, before any filter, so it can show it. This reads the saved evaluation rows
(dev and held-out, the official runs) and does not call Claude or change any result.
"""
import json
import sys
from pathlib import Path

RUNS = ["runs/eval-dev-2026-12-20T195613Z", "runs/eval-held_out-2026-12-20T195749Z"]


def main(root: Path) -> None:
    cut_apply, cut_skip, passed_but_isaac_cut = [], [], []
    for run in RUNS:
        for line in (root / run / "decisions.jsonl").open():
            row = json.loads(line)
            isaac = row["isaac"]["label"].lower()
            cut = not row["claude_called"]          # the prefilter decided it, Claude never saw it
            if cut:
                (cut_apply if isaac == "apply" else cut_skip).append(row)
            elif str(row["isaac"]["step"]) in ("1", "2"):
                passed_but_isaac_cut.append(row)    # prefilter too loose: Isaac cut it at step 1-2
    total = len(cut_apply) + len(cut_skip)
    print(f"rows read: dev + held-out, {RUNS}")
    print(f"cut by the prefilter: {total} (all from batch 1: "
          f"{sum(r['key'].startswith('b1:') for r in cut_apply + cut_skip)})")
    print(f"  of these, Isaac labeled apply: {len(cut_apply)}  <- a prefilter miss")
    print(f"  of these, Isaac labeled skip:  {len(cut_skip)}")
    for r in cut_apply:
        print("   MISS", r["key"], r["title"])
    print(f"passed the prefilter but Isaac cut at step 1 or 2 (too loose, Claude caught or not): {len(passed_but_isaac_cut)}")
    for r in passed_but_isaac_cut:
        print("   ", r["key"], r["title"], "| agent:", r["agent"]["label"], r["agent"]["step"])
    print("limit: batch 1 has only 2 apply labels, so 0 misses is weak evidence, not proof.")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."))
