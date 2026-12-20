"""Does this project's classify() reproduce the JS5 agent's outcomes? Checked on REMOVED postings only.

NEW, written by Claude Code on 2026-12-17. A regression check of the reused rules (REUSE-MAP.md), not an evaluation:

    python3 -B evaluation/js5_agreement.py

It classifies the 1,090 postings of the JS5 run of 2026-12-12 that EVALUATION-DESIGN.md section 2 removed from the
pool (JS3 tuning postings and JS5 cases), and compares each outcome with the one the JS5 agent recorded. It never
classifies a posting from the 532-posting pool, so no agent outcome exists for a possible held-out posting
(section 3.3). It prints counts, and the keys of removed postings whose outcome differs.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import build_pool as POOL      # noqa: E402
import proposal as PROP        # noqa: E402

RUN_ID = "js5-live-2026-12-12"


def main():
    pool, counts = POOL.build()
    if counts != POOL.EXPECTED:
        print(f"REFUSED: the pool differs from the design: {counts}", file=sys.stderr)
        return 1
    prop = json.loads(POOL.read_pinned(*POOL.PROPOSAL))
    js5 = {}
    for item in prop["items"]:
        js5[item["key"]] = "propose"
    for item in prop["deferred"]["items"]:
        js5.setdefault(item["key"], "propose")
    for item in prop["pre_review"]:
        js5.setdefault(item["key"], item["outcome"])
    rules = PROP.load_rules(HERE.parent)
    pairs, differ = Counter(), []
    for board, (rel, sha) in POOL.RAW.items():
        doc = json.loads(POOL.read_pinned(rel, sha))
        for i, job in enumerate(doc["jobs"]):
            key = f"{board}:{job['id']}"
            if key in pool:                       # never: a pool posting could be held out
                continue
            ours = PROP.classify(job, board, i, doc, rel, sha, RUN_ID, rules)["outcome"]
            pairs[(js5[key], ours)] += 1
            if ours != js5[key]:
                differ.append(f"{key}: JS5 {js5[key]}, now {ours}")
    total = sum(pairs.values())
    same = sum(n for (a, b), n in pairs.items() if a == b)
    print(f"removed postings classified: {total} (pool postings classified: 0)")
    print(f"same outcome as JS5: {same} of {total}")
    for (a, b), n in sorted(pairs.items()):
        print(f"  JS5 {a:8} -> now {b:8} {n}")
    for d in differ:
        print(f"  DIFFERS {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
