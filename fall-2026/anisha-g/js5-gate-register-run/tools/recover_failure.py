"""The recovery from my controlled failure, as FAILURE_PREDICTION.md §5 says: "correct the report and remove the closed job from
the shortlist ... check that the checker finds no mismatch. Any changed shortlist should need fresh approval."
Reads out/failure/ (from tools/trigger_failure.py). No network; copies only.
Usage: python3 tools/recover_failure.py  ->  out/failure/recovered/"""
import copy, json, subprocess, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, ".")
from js5 import report, gate, labels, io
src = Path("out/failure"); out = src / "recovered"; out.mkdir(parents=True, exist_ok=True)
prop = json.loads((src / "proposal_constructed.json").read_text())
rec = {x["id"]: x for x in json.loads((src / "live_records.json").read_text())}
closed = [p["id"] for p in prop["postings"] if rec.get(p["id"], {}).get("result") != "live"]
fixed = copy.deepcopy(prop); fixed["postings"] = [p for p in prop["postings"] if p["id"] not in closed]
fixed.pop("constructed", None); fixed["recovered_from"] = "out/failure/proposal_constructed.json"; fixed["removed_closed"] = closed
fixed["fingerprint"] = gate.fingerprint(fixed)
io.write(out / "proposal_recovered.json", json.dumps(fixed, indent=1, ensure_ascii=False))
cs = report.claims("dec13")
for c in cs:
    if c["id"] == "C7":
        as_of = min(rec[p["id"]]["at"] for p in fixed["postings"])
        c.update(text=f"Every shortlisted job was live as of {as_of} ({len(fixed['postings'])} of {len(fixed['postings'])}, from the live-check records).",
                 proposal=str(out / "proposal_recovered.json"), live_records=str(src / "live_records.json"), as_of=as_of)
io.write(out / "report_recovered.json", json.dumps(cs, indent=1, ensure_ascii=False))
print(f"removed as closed (from the live-check records): {closed}")
print(f"recovered shortlist: {[p['id'] for p in fixed['postings']]}\n")
print("$ python3 -m js5.claimcheck --report out/failure/recovered/report_recovered.json --out out/failure/recovered/claims")
r = subprocess.run([sys.executable, "-m", "js5.claimcheck", "--report", str(out / "report_recovered.json"), "--out", str(out / "claims")], capture_output=True, text=True)
print(r.stdout.splitlines()[-1] if r.stdout else r.stderr)
# fresh approval: which shortlist does my existing approval cover?
appr = [json.loads(l) for l in open("state/approvals.jsonl")][-1]
live = {k: v for k, v in rec.items()}; must = {r_["id"] for r_ in labels.load()[0] if r_["must_skip"]}
now = datetime.now().astimezone().isoformat(timespec="seconds")
res = {}
for name, p in (("constructed shortlist (with the closed job)", prop), ("recovered shortlist", fixed)):
    d = gate.decide(p, appr, live, must, now); res[name] = d
    print(f"gate on the {name} with my existing approval ({appr['approved_at']}): {d['decision']}  {d['reasons']['refuse'] or d['reasons']['defer'] or ''}")
print(f"\nrecovered fingerprint {fixed['fingerprint'][:16]} vs my approved {appr['fingerprint'][:16]}: {'the same shortlist I approved' if fixed['fingerprint'] == appr['fingerprint'] else 'a different shortlist: needs fresh approval'}")
io.write(out / "gate_after_recovery.json", json.dumps({"at": now, "approval": appr, "decisions": res}, indent=1, ensure_ascii=False))
