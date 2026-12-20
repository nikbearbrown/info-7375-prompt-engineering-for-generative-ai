"""One-off, run once on 2026-12-19: copy my JS5 item verdicts (#1, #4, #9 of the 2026-12-13 proposal) into the final
agent's live memory, so R-MEMORY starts from decisions I actually made. Source: my JS5 decision record (made before
the passphrase existed). Nothing else is imported.   python runs/import_js5_rejections.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import final as FN  # noqa: E402

REC = "runs/approvals/day3-live-20261213-a5243cb60dc5-2026-12-13T210234Z.json"
PROP = "runs/day3-live-20261213/proposal.json"
rec = FN.rjson(FN.path(REC))
prop = FN.rjson(FN.path(PROP))
notes = {1: "degree mismatch (requires a current Bachelor's student)", 4: "role mismatch (finance, 2-4 years)",
         9: "application deadline passed (closed 2026-12-11)"}
assert all(f"#{n}" in rec["note"] for n in notes), "the record's note must name every imported item"
mem = FN.memory_store()
v, data = mem.read(first_run=True)
data = dict(data)
rej = dict(data.get("rejected", {}))
for n, why in notes.items():
    it = prop["items"][n - 1]
    rej[it["key"]] = {"by": rec["by"], "at": rec["at"], "fingerprint": rec["fingerprint"], "n": n, "title": it["title"],
                      "note": why, "record": REC, "imported": "from JS5 (no passphrase existed then)"}
data["rejected"] = rej
data.setdefault("seen", {})
print("memory version", mem.write(data, v, "import:js5-record"), "rejected:", sorted(rej))
