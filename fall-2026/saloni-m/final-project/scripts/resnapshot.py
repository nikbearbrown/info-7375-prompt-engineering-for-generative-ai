"""Re-fetch the same 40 frozen postings and save key sentences with the evidence (2026-12-20).

The first snapshot (evidence-snapshot-2026-12-20.json, kept unchanged as the record) stored only the
extracted facts, so an extractor fix could not be re-run offline. This fetches the SAME uids again
(no re-selection, split unchanged) and prints only counts, so held-out text is not read here.

    python3 scripts/resnapshot.py      # network: 40 public GETs
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from optc import common, tools

cands = tools.read_json(common.EVAL / "candidates.json")["candidates"]
old = tools.read_json(common.EVAL / "evidence-snapshot-2026-12-20.json")
new = {c["uid"]: tools.fetch_posting(c["board"], c["job_id"]) for c in cands}
changed = [u for u in new if new[u]["http_status"] != old[u]["http_status"]]
print(f"{len(new)} fetched; status changed since first snapshot: {changed or 'none'}")
print("refusal matches v1.1:", sum(1 for e in new.values() if (e.get("facts") or {}).get("sponsorship_exclusion", {}).get("matched")))
tools.write_text(common.OUT / "collect" / "evidence-snapshot-2026-12-20-v2.json", common.dumps(new))
