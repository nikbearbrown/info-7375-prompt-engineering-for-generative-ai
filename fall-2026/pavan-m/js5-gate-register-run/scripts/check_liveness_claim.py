"""Independent check from evidence/controlled_failure/PREDICTION.md.
Does NOT trust the run's liveness status line. Reads diff.json, decisions.jsonl and report.json,
and checks whether the validation files exist on disk."""
import json, sys, glob, os
run = sys.argv[1] if len(sys.argv) > 1 else sorted(d for d in glob.glob("out/js4/*/") if "SEEDED" not in d)[-1]
run = run.rstrip("/") + "/"
BOARDS = ("greenhouse:gleanwork", "lever:palantir")
diff = json.load(open(run + "diff.json"))["boards"]
gone = {b: len(diff.get(b, {}).get("gone", []) or []) for b in BOARDS}
keep = {b: 0 for b in BOARDS}
for d in map(json.loads, open(run + "decisions.jsonl")):
    if d["board"] in keep and d["decision"] == "KEEP": keep[d["board"]] += 1
def find(o, key):
    if isinstance(o, dict):
        if key in o: return o[key]
        for v in o.values():
            r = find(v, key)
            if r is not None: return r
    return None
rep = json.load(open(run + "report.json"))
req = find(rep, "requests.liveness")
if req is None:
    r = find(rep, "requests"); req = r.get("liveness") if isinstance(r, dict) else None
files = {b: os.path.exists(f"evidence/js4/liveness_endpoint_validation_{b.split(':')[1]}.json") for b in BOARDS}
eligible = sum(gone.values()) + sum(keep.values())
failed = eligible > 0 and (req or 0) == 0
print(json.dumps({"run": run, "gone": gone, "keep": keep, "eligible_for_liveness": eligible,
                  "liveness_requests": req, "validation_files_exist": files,
                  "VERDICT": "FAILURE CAUGHT: eligible postings but 0 liveness requests" if failed else "ok: liveness requests were sent"}, indent=1))
sys.exit(1 if failed else 0)
