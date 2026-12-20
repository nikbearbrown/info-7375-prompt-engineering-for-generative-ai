"""v1.2: add the posting-page liveness check to the frozen v2 snapshot -> v3 (2026-12-20).

Same 40 uids and split; API evidence unchanged; one GET per open posting to its own public page.
Prints counts only, so held-out results are not read here.

    python3 scripts/add_page_checks.py      # network: about 31 public GETs
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from optc import common, tools

snap = tools.read_json(common.EVAL / "evidence-snapshot-2026-12-20-v2.json")
n = conflicts = 0
for uid, e in snap.items():
    if e.get("http_status") == 200 and e.get("absolute_url"):
        e["page_check"] = tools.check_page(e["absolute_url"], e["job_id"])
        n += 1
        conflicts += tools.page_conflict(e["page_check"]) is not None
print(f"{n} page checks added; {conflicts} disagree with the API")
tools.write_text(common.OUT / "collect" / "evidence-snapshot-2026-12-20-v3.json", common.dumps(snap))
