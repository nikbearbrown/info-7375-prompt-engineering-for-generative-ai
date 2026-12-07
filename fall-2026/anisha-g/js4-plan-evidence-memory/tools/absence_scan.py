"""An independent check of Claude's 'not_stated' claims (it fails differently: a keyword scan, not a model reading).
For each re-checked posting where Claude said work_authorization / remote is not_stated, does the text or the board's
structured location contain words that would state it?  Usage: python3 tools/absence_scan.py day2"""
import gzip, json, re, sys
from pathlib import Path
run = sys.argv[1]; today = {}
for w in "AB":
    for l in gzip.open(f"data/{run}/corpus_{w}.jsonl.gz", "rt"): p = json.loads(l); today[p["id"]] = p
KW = {"work_authorization": re.compile(r"sponsor|visa|work authori[sz]ation|authori[sz]ed to work|right to work", re.I),
      "remote": re.compile(r"\bremote\b|\bhybrid\b|telecommut|on-?site|in[- ]office", re.I)}
for r in json.loads(Path(f"out/{run}/verification_v12b.json").read_text())["results"]:
    p = today[r["id"]]
    for k, rx in KW.items():
        if (r["claims"][k]["value"] in (None, "not_stated")):
            hits = sorted({m.group(0).lower() for m in rx.finditer(p["text"])})
            loc_hit = bool(rx.search(p.get("location") or ""))
            flag = "DISAGREES" if hits or loc_hit else "agrees"
            print(f"{r['id']:34s} {k:18s} Claude: not_stated | text words {hits or '-'} | board location '{p.get('location')}' -> {flag}")
