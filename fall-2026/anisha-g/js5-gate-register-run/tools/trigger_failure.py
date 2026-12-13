"""My controlled failure (FAILURE_PREDICTION.md, committed 5c8f47f before this file existed): "the final report says all
shortlisted jobs are live even when one is closed ... if the agent uses old information instead of checking the latest records."
CONSTRUCTED, on copies only (the real shortlist, approval and report are not touched; no network):
  1. a copy of my approved shortlist, with one more posting added: greenhouse:stripe:5601879 "Data Scientist". My old memory
     (JS4 v3, 2026-11-30) still lists it as live; its own URL returned HTTP 404 in the 2026-12-13 run (out/dec13/live_checks.json).
  2. a 'stale' report writer that takes liveness from that old memory, not from the live-check records.
  3. the independent checker (js5/claimcheck.py) then reads the live-check records.
Usage: python3 tools/trigger_failure.py   ->  out/failure/"""
import copy, json, subprocess, sys
from pathlib import Path
sys.path.insert(0, ".")
from js5 import report, gate
CLOSED = "greenhouse:stripe:5601879"
out = Path("out/failure"); out.mkdir(parents=True, exist_ok=True)
old_mem = json.loads(Path("../js4-plan-evidence-memory/state/versions/seen.v0003.json").read_text())["data"]
real_404 = next(x for x in json.loads(Path("out/dec13/live_checks.json").read_text()) if x["id"] == CLOSED)
approved = json.loads(Path("out/dec13/proposal_narrowed.json").read_text())
prop = copy.deepcopy(approved)
prop["postings"].append({"id": CLOSED, "title": old_mem[CLOSED]["title"], "location": None, "text": "(not in today's list; text unknown)", "url": None})
prop["constructed"] = f"CONSTRUCTED for the controlled failure: {CLOSED} added to a copy of my approved shortlist"
prop["fingerprint"] = gate.fingerprint(prop)
(out / "proposal_constructed.json").write_text(json.dumps(prop, indent=1, ensure_ascii=False))
records = json.loads(Path("out/dec13/live_at_approval_narrowed.json").read_text()) + [real_404]
(out / "live_records.json").write_text(json.dumps(records, indent=1))
# the stale writer: "live" comes from the old memory
stale_live = {p["id"]: (old_mem.get(p["id"], {}).get("status") or "live") for p in prop["postings"]}
cs = report.claims("dec13")
for c in cs:
    if c["id"] == "C7":
        n_live = sum(1 for v in stale_live.values() if v == "live")
        c.update(text=f"Every shortlisted job is live ({n_live} of {len(prop['postings'])}; liveness taken from my memory of 2026-11-30, NOT re-checked).",
                 proposal="out/failure/proposal_constructed.json", live_records="out/failure/live_records.json")
(out / "report_stale.json").write_text(json.dumps(cs, indent=1, ensure_ascii=False))
print(f"CONSTRUCTED shortlist: {[p['id'] for p in prop['postings']]}")
print(f"stale report says: {next(c['text'] for c in cs if c['id'] == 'C7')}")
print(f"saved record for {CLOSED}: HTTP {real_404['http']} -> {real_404['result']} at {real_404['at']}\n")
print("$ python3 -m js5.claimcheck --report out/failure/report_stale.json --out out/failure/claims")
r = subprocess.run([sys.executable, "-m", "js5.claimcheck", "--report", "out/failure/report_stale.json", "--out", "out/failure/claims"], capture_output=True, text=True)
print(r.stdout)
