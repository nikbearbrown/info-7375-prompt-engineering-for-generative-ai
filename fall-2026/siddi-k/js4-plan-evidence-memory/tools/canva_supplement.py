"""SUPPLEMENTARY LOOKUP, run after the main run and NOT part of PLAN v2's run (Siddi's go-ahead, 2026-12-06).

The main run's random liveness sample (seed 7377) drew 29 of the 82 not-listed postings, all of them Stripe, so the
two not-listed Canva postings were never looked up. This makes exactly those 2 read-only GETs to the allow-listed
SmartRecruiters host, using the same liveness code and rule, and writes evidence/canva-supplement/<stamp>/.
It does not change memory. Usage: python tools/canva_supplement.py RUN_ID"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import collect, liveness, memory, policy  # noqa: E402


def main() -> int:
    run = sys.argv[1]
    d = json.loads((policy.ROOT / "runs" / run / "diff.json").read_text(encoding="utf-8"))
    keys = d["boards"]["Canva"]["not_listed"]
    day1 = {memory.key(p): p for p in collect.load_postings(memory.DAY1_DIR)}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = policy.ROOT / "evidence" / "canva-supplement" / stamp
    recs = liveness.check([day1[k] for k in keys], {k: False for k in keys}, out, liveness.Budget(len(keys)))
    for r in recs:
        r["label"] = "SUPPLEMENTARY lookup after the main run; not part of PLAN v2's run; memory not changed"
        r["on_list_from"] = f"the complete Canva board list in run {run} (status ok)"
    policy.write_bytes(out / "liveness.jsonl", "".join(json.dumps(r) + "\n" for r in recs).encode("utf-8"))
    for r in recs:
        print(r["key"], r["verdict"], r.get("http_status"), r.get("lookup"), "|", r.get("reason"))
    print(f"wrote {out.relative_to(policy.ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
