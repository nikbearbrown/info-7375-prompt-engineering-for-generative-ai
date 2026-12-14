"""Re-check the SAVED day-2 Claude replies with the fixed parser/checker (no new Claude calls).
Usage: python3 tools/recheck_claims.py day2  ->  out/<run>/verification_v12b.json"""
import gzip, json, sys
from pathlib import Path
sys.path.insert(0, ".")
from js4 import claims
from js4.claims_run import check
run = sys.argv[1]; today = {}
for w in "AB":
    for l in gzip.open(f"data/{run}/corpus_{w}.jsonl.gz", "rt"): p = json.loads(l); today[p["id"]] = p
old = {r["id"]: r for r in json.loads(Path(f"out/{run}/verification_v12.json").read_text())["results"]}
out = []
for f in sorted(Path(f"out/{run}/claims_v12").glob("*.json")):
    rec = json.loads(f.read_text()); p = today[rec["id"]]; c = claims.parse(rec["result_text"])
    r = {"id": rec["id"], "title": p["title"], "structured_location": p.get("location"), "claude_date": rec["date"], "claims": c,
         "checks": check(p, c) if c else None, "before_fix": (old[rec["id"]].get("checks") and {k: v["verdict"] for k, v in old[rec["id"]]["checks"].items()}) or old[rec["id"]].get("parse")}
    out.append(r)
    print(f"{rec['id']:34s} " + ", ".join(f"{k}={v['verdict']}" for k, v in r["checks"].items()) + f"   (before fix: {r['before_fix']})")
Path(f"out/{run}/verification_v12b.json").write_text(json.dumps({"note": "saved replies re-checked after the day-2 regression fix; no new Claude calls", "results": out}, indent=1, ensure_ascii=False))
