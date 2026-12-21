"""FINAL PROJECT controlled failure, built from MY prediction (FAILURE_PREDICTION.md §1-5, commit 3ae1d65, written before
this file existed): "a copy of the shortlist containing one active job and one closed job ... a report that incorrectly says
both jobs are live without changing the original data."  CONSTRUCTED, on copies only, no network:
  1. copy my approved dec21 shortlist (out/dec21/proposal[_narrowed].json) and add ONE closed job: a real dec21 posting whose
     own URL returned HTTP 404 today (out/dec21/live_checks.json) and that memory v4 (read by the run) still listed as live;
  2. a STALE report writer that takes 'live' from memory v4 instead of the live-check records;
  3. the INDEPENDENT checker (js5/claimcheck.py, separate code) reads the saved live-check records;
  4. the gate (js5/gate.py) judges the changed shortlist against my real approval.
Usage: python3 tools/final_trigger.py   ->  out/failure/"""
import copy, json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js5 import gate, io, labels

def J(p): return json.loads(Path(p).read_text())
tag = "_narrowed" if Path("out/dec21/gate_decision_narrowed.json").exists() else ""
dec = J(f"out/dec21/gate_decision{tag}.json"); approved = J(f"out/dec21/proposal{tag}.json")
live_at_appr = J(f"out/dec21/live_at_approval{tag}.json")
mem = J("state/versions/seen.v0004.json")["data"]
labelled = set(json.loads(Path("eval/dev/candidates_ids.json").read_text())["rows"]) | set(J("eval/heldout/candidates_ids.json")["rows"])
real_404 = next(x for x in J("out/dec21/live_checks.json")
                if x["result"] == "gone" and x["http"] == 404 and x["id"] not in labelled and (mem.get(x["id"]) or {}).get("status") == "live")
CLOSED = real_404["id"]
prop = copy.deepcopy(approved)
prop["postings"].append({"id": CLOSED, "title": mem[CLOSED].get("title"), "location": None, "text": "(not in today's list)", "url": None})
prop["constructed"] = f"CONSTRUCTED for the controlled failure: {CLOSED} (HTTP 404 on 2026-12-21) added to a COPY of my approved shortlist"
prop["fingerprint"] = gate.fingerprint(prop)
out = Path("out/failure")
io.write(out / "approval_used.json", json.dumps(dec["approval"], indent=1))   # the approval in force; final_recover.py judges THIS one
io.write(out / "proposal_constructed.json", json.dumps(prop, indent=1, ensure_ascii=False))
io.write(out / "live_records.json", json.dumps(live_at_appr + [real_404], indent=1))
stale = {p["id"]: (mem.get(p["id"]) or {}).get("status", "live") for p in prop["postings"]}   # the bug: memory, not records
n = len(prop["postings"])
report = [{"id": "F1", "text": f"All {sum(v == 'live' for v in stale.values())} of {n} shortlisted jobs are live (STALE writer: from memory v4, not re-checked).",
           "kind": "all_live", "proposal": str(out / "proposal_constructed.json"), "live_records": str(out / "live_records.json"),
           "value": True, "as_of": min(x["at"] for x in live_at_appr)}]
io.write(out / "report_stale.json", json.dumps(report, indent=1, ensure_ascii=False))
print(f"approved shortlist ({tag or 'full'}): {[p['id'] for p in approved['postings']]}")
print(f"CONSTRUCTED copy adds closed job {CLOSED} ({mem[CLOSED].get('title')}): saved record HTTP {real_404['http']} -> {real_404['result']} at {real_404['at']}")
print(f"stale report says: {report[0]['text']}\n")
print("$ python3 -m js5.claimcheck --report out/failure/report_stale.json --out out/failure/claims")
r = subprocess.run([sys.executable, "-m", "js5.claimcheck", "--report", "out/failure/report_stale.json", "--out", "out/failure/claims"], capture_output=True, text=True)
print(r.stdout.strip())
rows = labels.load(which="dev")[0] + labels.load(which="heldout")[0]
g = gate.decide(prop, dec["approval"], {x["id"]: x for x in live_at_appr + [real_404]}, {r_["id"] for r_ in rows if r_["must_skip"]}, dec["at"])
io.write(out / "gate_on_constructed.json", json.dumps(g, indent=1, ensure_ascii=False))
print(f"\nGATE on the changed shortlist (my approval of {dec['approval']['approved_at']}): {g['decision']}")
for k, v in g["reasons"].items():
    for x in v: print(f"  {k}: {x}")
# Review finding #2 (Anisha, fcbaa11): the failure was caught, so the approval that was in force is REVOKED for good.
if r.returncode:
    from datetime import datetime
    rv = gate.revoke(dec["approval"], "controlled failure: a stale report claimed a closed job was live (tools/final_trigger.py)",
                     datetime.now().astimezone().isoformat(timespec="seconds"))
    io.append("state/revoked.jsonl", json.dumps(rv) + "\n")
    print(f"\nREVOKED my approval of {rv['approved_at']} (state/revoked.jsonl): it can never be reused")
print(f"\nmismatches caught by the independent checker: {r.returncode and sum(1 for c in J('out/failure/claims/graph.json') if c['verdict'] != 'SUPPORTED')}")
