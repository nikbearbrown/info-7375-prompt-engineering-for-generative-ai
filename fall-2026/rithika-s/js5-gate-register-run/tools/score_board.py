"""JS5 step 1 (probe, not gate code): score every posting on one raw board
snapshot with filter v1.1 through JS4's Worker A, so the shortlist proposal
comes from already-tested code. Reads one raw file; writes nothing."""
import json
import sys
from pathlib import Path

from js4.postings import parse_raw
from js4.workers import load_filter, worker_a

RAW = Path(sys.argv[1] if len(sys.argv) > 1
           else "out/raw/20261206T213058Z-live_scaleai.json")


def g(entry, *keys):
    for k in keys:
        if isinstance(entry, dict) and k in entry:
            return entry[k]
        if hasattr(entry, k):
            return getattr(entry, k)
    return None


postings = parse_raw(RAW.read_bytes())
plist = postings if isinstance(postings, list) else list(postings)
pb = {str(g(p, "id", "posting_id")): p for p in plist}
filt = load_filter()
out = worker_a(pb, sorted(pb), "js5-score-probe", filt)
entries = list(out.values()) if isinstance(out, dict) else list(out)

print("raw:", RAW, "| postings:", len(pb), "| scored:", len(entries))
print("FIRST ENTRY (shape check):")
print(json.dumps(entries[0], indent=1, default=str)[:1200])

rows = []
for e in entries:
    pid = str(g(e, "posting_id", "id"))
    rows.append((g(e, "score", "total") or 0,
                 g(e, "kept", "passed", "verdict", "decision"),
                 pid, g(pb.get(pid, {}), "title"),
                 g(pb.get(pid, {}), "location")))
rows.sort(key=lambda r: (-(r[0] if isinstance(r[0], (int, float)) else 0), r[2]))

kept = [r for r in rows if r[1] in (True, "keep", "kept", "pass", "Apply", "apply")]
print(f"\nKEPT: {len(kept)} of {len(rows)}  |  SKIPPED: {len(rows) - len(kept)}"
      f"  |  skip rate {100 * (len(rows) - len(kept)) / len(rows):.1f}%")
print("\nTOP 30 BY SCORE (score | kept | id | title | location):")
for r in rows[:30]:
    print(" | ".join(str(x) for x in r))
