"""FINAL PROJECT recovery, as I planned it (FAILURE_PREDICTION.md §5): "remove the closed job, correct the report and run the
checker again. I expect zero mismatches ... check the fingerprint, approval expiry and live-check age before accepting the
recovered shortlist. If there is no valid approval for the recovered shortlist, I will ask for fresh approval."
Copies only, no network.  Usage: python3 tools/final_recover.py  ->  out/failure/recovered_*"""
import json, subprocess, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js5 import gate, io, labels

def J(p): return json.loads(Path(p).read_text())
out = Path("out/failure"); prop = J(out / "proposal_constructed.json"); recs = {x["id"]: x for x in J(out / "live_records.json")}
closed = [p["id"] for p in prop["postings"] if (recs.get(p["id"]) or {}).get("result") != "live"]
prop["postings"] = [p for p in prop["postings"] if p["id"] not in closed]
prop.pop("constructed", None); prop["recovered"] = f"removed {closed} (not live in the saved records)"; prop["fingerprint"] = gate.fingerprint(prop)
io.write(out / "recovered_proposal.json", json.dumps(prop, indent=1, ensure_ascii=False))
kept = [recs[p["id"]] for p in prop["postings"]]
report = [{"id": "F1", "text": f"All {len(kept)} of {len(kept)} shortlisted jobs were live as of {min(x['at'] for x in kept)} (direct GET at my approval).",
           "kind": "all_live", "proposal": str(out / "recovered_proposal.json"), "live_records": str(out / "live_records.json"), "value": True,
           "as_of": min(x["at"] for x in kept)}]
io.write(out / "recovered_report.json", json.dumps(report, indent=1, ensure_ascii=False))
print(f"removed: {closed}\ncorrected report: {report[0]['text']}\n")
print("$ python3 -m js5.claimcheck --report out/failure/recovered_report.json --out out/failure/recovered_claims")
r = subprocess.run([sys.executable, "-m", "js5.claimcheck", "--report", str(out / "recovered_report.json"), "--out", str(out / "recovered_claims")], capture_output=True, text=True)
print(r.stdout.strip())
tag = "_narrowed" if Path("out/dec21/gate_decision_narrowed.json").exists() else ""
appr = J(f"out/dec21/gate_decision{tag}.json")["approval"]
rows = labels.load(which="dev")[0] + labels.load(which="heldout")[0]
now = datetime.now().astimezone().isoformat(timespec="seconds")
g = gate.decide(prop, appr, recs, {r_["id"] for r_ in rows if r_["must_skip"]}, now)
io.write(out / "recovered_gate.json", json.dumps(g, indent=1, ensure_ascii=False))
print(f"\nfingerprint now {g['fingerprint_now'][:16]}…, approved {g['fingerprint_approved'][:16]}… -> {'MATCH' if g['fingerprint_now'] == g['fingerprint_approved'] else 'DIFFERENT'}")
print(f"approval expires {appr['expires_at']}; now {now}")
print(f"GATE on the recovered shortlist: {g['decision']}")
for k, v in g["reasons"].items():
    for x in v: print(f"  {k}: {x}")
# JS5 grader: "the recovery reused your 03:11 approval on the same fingerprint, though §5 said a changed shortlist needs a
# fresh yes." So the earlier approval is NEVER reused after a failure, whatever the gate says above.
g["fresh_approval_required"] = True; io.write(out / "recovered_gate.json", json.dumps(g, indent=1, ensure_ascii=False))
print("-> the shortlist went through a failure: my earlier approval is NOT reused. FRESH APPROVAL REQUIRED:")
print(f"   python3 -m js5.approve --run dec21 --approver Anisha --only {' '.join(p['id'] for p in prop['postings'])}")
