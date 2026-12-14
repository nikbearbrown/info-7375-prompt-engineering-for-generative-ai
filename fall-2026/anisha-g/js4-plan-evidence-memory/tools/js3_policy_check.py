"""Review criticism #5, re-runnable: does the COPIED-FROM JS3 policy allow a per-posting URL? (no network)
Usage: python3 tools/js3_policy_check.py"""
import sys
from pathlib import Path
js3 = Path(__file__).resolve().parent.parent.parent / "js3-filter-tool-score"
sys.path.insert(0, str(js3))
from js3.policy import Policy, Blocked
p = Policy(js3)
for u in ["https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8189909",
          "https://api.lever.co/v0/postings/palantir/abc-123?mode=json",
          "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true"]:
    try: p.check_request("GET", u); print("ALLOWED", u)
    except Blocked as e: print("BLOCKED", u, "->", e)
