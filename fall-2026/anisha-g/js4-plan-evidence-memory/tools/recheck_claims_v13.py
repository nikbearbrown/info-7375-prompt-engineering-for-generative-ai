"""PLAN v1.3 §12.5: re-check the SAVED Claude replies of a run under the v1.3 checker rules (no new Claude calls), next to
the v1.2b verdicts. The v1.3 rules were tuned on day 2, so for day 2 this shows what changed, not that the rules are right.
Usage: python3 tools/recheck_claims_v13.py day2  ->  out/<run>/verification_v13.json"""
import gzip, json, sys
from pathlib import Path
sys.path.insert(0, ".")
from js4 import claims
from js4.claims_run import check
run = sys.argv[1]; today = {}
for w in "AB":
    for l in gzip.open(f"data/{run}/corpus_{w}.jsonl.gz", "rt"): p = json.loads(l); today[p["id"]] = p
prev = Path(f"out/{run}/verification_v12b.json")
old = {r["id"]: r for r in json.loads(prev.read_text())["results"]} if prev.exists() else {}
out, changed = [], 0
for f in sorted(Path(f"out/{run}/claims_v12").glob("*.json")):
    rec = json.loads(f.read_text()); p = today[rec["id"]]; c = claims.parse(rec["result_text"])
    now = check(p, c) if c else None
    before = {k: v["verdict"] for k, v in ((old.get(rec["id"]) or {}).get("checks") or {}).items()}
    diffs = {k: f"{before.get(k)} -> {v['verdict']}" for k, v in (now or {}).items() if before and before.get(k) != v["verdict"]}
    changed += len(diffs)
    out.append({"id": rec["id"], "title": p["title"], "structured_location": p.get("location"), "claims": c, "checks": now, "v12b": before, "changed_in_v13": diffs})
    print(f"{rec['id']:34s} " + ", ".join(f"{k}={v['verdict']}" for k, v in (now or {}).items()) + (f"   CHANGED {diffs}" if diffs else ""))
print(f"{changed} verdicts changed from v1.2b")
Path(f"out/{run}/verification_v13.json").write_text(json.dumps({"note": "saved replies re-checked under the v1.3 rules; no new Claude calls", "results": out}, indent=1, ensure_ascii=False))
