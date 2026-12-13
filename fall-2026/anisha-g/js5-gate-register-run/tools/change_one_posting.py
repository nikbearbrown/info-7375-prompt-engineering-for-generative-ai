"""APPROVAL.md §3: what happens to my approval when one posting changes. CONSTRUCTED changes to a COPY of my approved
proposal (out/dec13/proposal_narrowed.json); the real files are not touched; no network. (This posting shows no pay, so the
change tested in its text is an added requirement, not a pay change.) The live check used is the one
from my approval run (still within 2 hours when this was run).
Usage: python3 tools/change_one_posting.py  ->  out/dec13/change_one_posting.json"""
import copy, json, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, ".")
from js5 import gate
prop = json.loads(Path("out/dec13/proposal_narrowed.json").read_text())
appr = [json.loads(l) for l in open("state/approvals.jsonl")][-1]
assert appr["fingerprint"] == prop["fingerprint"], "the last approval is not for this proposal"
live = {x["id"]: x for x in json.loads(Path("out/dec13/live_at_approval_narrowed.json").read_text())}
now = datetime.now().astimezone().isoformat(timespec="seconds")
cases = [("unchanged", lambda p: None),
         ("location changed to 'Remote' (constructed)", lambda p: p["postings"][0].update(location="Remote")),
         ("a requirement added to the text: 'Requires 3+ years of experience.' (constructed)", lambda p: p["postings"][0].update(text=p["postings"][0]["text"] + " Requires 3+ years of experience.")),
         ("only extra spaces and line breaks added (constructed)", lambda p: p["postings"][0].update(text="  " + p["postings"][0]["text"].replace(". ", ".\n\n  ", 3) + "  "))]
out = []
for name, change in cases:
    p = copy.deepcopy(prop); change(p)
    d = gate.decide(p, appr, live, set(), now)
    out.append({"case": name, "fingerprint": d["fingerprint_now"][:16], "approved_fingerprint": appr["fingerprint"][:16], "decision": d["decision"], "reasons": d["reasons"]})
    print(f"{name:55s} fingerprint {d['fingerprint_now'][:16]}  ->  {d['decision']}" + (f"  ({d['reasons']['refuse'][0]})" if d['reasons']['refuse'] else ""))
Path("out/dec13/change_one_posting.json").write_text(json.dumps({"at": now, "approval": appr, "cases": out}, indent=1))
