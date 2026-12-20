"""Recompute every number in claims/REPORT.md from the run records, without importing the agent's code.
It reads JSON and counts; it shares no rule, parser or fingerprint code with js5.py.

  python3 -I scripts/recompute_claims.py > claims/recompute.txt
"""
import collections
import glob
import gzip
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
j = lambda p: json.loads((R / p).read_text())
out = []
say = lambda k, v: out.append(f"{k}: {v}")

ev = [json.loads(l) for l in open(R / "runs/2026-12-10T09-48-26Z-recovery-live-2/evaluated.jsonl")]
c = collections.Counter(e["outcome"] for e in ev)
fk = [e for e in ev if e["filter"]["verdict"] == "keep"]
say("R1 live run evaluated", len(ev))
say("R1 outcomes", dict(sorted(c.items())))
say("R1 skip rate all", f"{c['skip']}/{len(ev)} = {c['skip'] / len(ev):.1%}")
say("R2 JS4-filter keeps", len(fk))
say("R2 of those skipped by JS5 rules", f"{sum(e['outcome'] == 'skip' for e in fk)}/{len(fk)}")
say("R2 by JS5 rule", dict(collections.Counter(e["rule"] for e in fk if e["outcome"] != "keep")))

p = j("proposals/P-20261210T094826Z-2.json")
say("R3 proposal items/queued/held", f"{len(p['items'])}/{len(p['queued'])}/{len(p['held'])}")
f1 = j("runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json")
by = collections.defaultdict(set)
for ch in f1["changes"]:
    by[ch["id"]].add(ch["field"])
say("R4 F1 outcome", f1["outcome"])
say("R4 F1 requests", len(f1["requests"]))
say("R4 F1 postings with any change", len(by))
say("R4 F1 dead (status changed)", sum("status" in v for v in by.values()))
say("R4 F1 updated-only", sum(v == {"updated"} for v in by.values()))
stale = j("proposals/P-20261210T092014Z-replay.json")
say("R4 F1 approved items changed only in 'updated'", sum(by.get(i["id"]) == {"updated"} for i in stale["items"]))
rx = j("runs/2026-12-10T10-03-49Z-recovery-execute/execute.json")
say("R5 recovery outcome", rx["outcome"])
say("R5 recovery requests / non-200", f"{len(rx['requests'])} / {sum(r['http_status'] != 200 for r in rx['requests'])}")
say("R5 recovery changes", len(rx["changes"]))
say("R5 approved fp == fresh fp", rx["approved_fingerprint"] == rx["fresh_fingerprint"])
sl = j("shortlist/approved-2026-12-10.json")
say("R5 shortlist approved/queued/held", f"{len(sl['approved_items'])}/{len(sl['queued_not_reviewed'])}/{len(sl['held_by_agent'])}")
say("R5 shortlist ids == proposal item ids", [i["id"] for i in sl["approved_items"]] == [i["id"] for i in p["items"]])
ra = j("runs/2026-12-10T10-04-07Z-replay-attempt/execute.json")
say("R6 second use", f"{ra['outcome']}: {ra['reasons']}")
for lab in ("eval-locked", "eval-post-fix"):
    e = j(glob.glob(str(R / f"runs/*-{lab}/eval-result.json"))[0].replace(str(R) + "/", ""))
    s = e["summary"]
    say(f"R7 {lab}", f"outcome {s['outcome_matches']}/{s['evaluated']}, skipped {s['skipped']}, held {s['held']}, kept {s['kept']}, gate {s['gate_passed']}/{s['gate_total']}")
    say(f"R7 {lab} mismatches", [r["case"] for r in e["postings"] if not r["outcome_match"]])
    say(f"R7 {lab} E8", [(r["got"], r["got_rule"]) for r in e["postings"] if r["case"] == "E8"])
for f in sorted(glob.glob(str(R / "decisions/D-*.json"))):
    d = json.loads(Path(f).read_text())
    if f.endswith(".revoked.json"):
        continue
    say("R8 decision", f"{d['decision_id']} {d['outcome']} approved={d['approved']!r} by {d['approver']!r} recorded_by {d['recorded_by']!r} simulated={d['simulated']}")
emails = set()
n = 0
for f in glob.glob(str(R / "runs/*/raw/*.json.gz")):
    for job in json.load(gzip.open(f)).get("jobs", []):
        n += 1
        emails |= set(m.lower() for m in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", json.dumps(job)))
say("R9 JS5 raw postings scanned for email addresses", n)
say("R9 distinct email addresses found", sorted(emails))
print("\n".join(out))
