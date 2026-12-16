"""Trigger Hemanth's predicted failures H1-H6 (CONTROLLED-FAILURE.md section 3, committed 19fe453 first).

python -m js5.failures      writes evals/hemanth-predictions-report.json. The real approvals log is only read.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import re
import sys

from js3 import filterdoc

from . import ROOT, gate
from .evalset import PAD

RUN = "2026-12-16T120454-live-js5-live"
V13 = ROOT / "proposals" / f"{RUN}-filter-v13.json"
V14 = ROOT / "proposals" / f"{RUN}-filter-v14.json"
V12 = ROOT / "proposals" / f"{RUN}.json"
OUT = ROOT / "evals" / "hemanth-predictions-report.json"


def seeded(title, location, text):
    entry = {"title": title, "location": location, "status": "listed", "status_source": "SEEDED posting"}
    a = gate.assess(entry, text + PAD, filterdoc.load(), "SEEDED")
    return {"title": title, "location": location, "text": text, "outcome": a["outcome"], "decided_by": a["decided_by"],
            "reason": a["reason"]}


def main(after: bool = False):
    prop13, prop12 = json.loads(V13.read_text()), json.loads(V12.read_text())
    rows_from = json.loads((V14 if after else V13).read_text())          # H5/H6 real rows: v1.4 after the recovery
    real = gate.read_approvals(ROOT / "approvals" / "approvals.jsonl")
    yes = [r for r in real if r["fp8"] == "ad6476c6" and r["decision"] == "approve"][-1]   # Hemanth, 12:50 PM
    exp = dt.datetime.fromisoformat(prop13["binding"]["expires_at"])
    now = dt.datetime.fromisoformat(yes["at"]) + dt.timedelta(minutes=5)
    out = {}

    # H1: yesterday's approval on today's list
    tomorrow = exp + dt.timedelta(hours=1)
    other_list = copy.deepcopy(yes)
    other_list["proposal"] = f"proposals/{prop12['proposal_id']}.json"              # the old yes pointed at another list
    out["H1"] = {
        "control: the same yes, same list, 5 minutes later": gate.predicate(prop13, [yes], RUN, now)["verdict"],
        "the yes used the next day (after expiry)": gate.predicate(prop13, [yes], RUN, tomorrow),
        "the yes moved onto a different list": gate.predicate(prop12, [other_list], RUN, now),
        "the yes used for another run (Dec 6)": gate.predicate(prop13, [yes], "2026-12-06T223202-live-day2", now),
    }
    # H2: someone other than Hemanth writes "approve"
    as_claude = dict(yes, approver="Claude Code", quote="(written by Claude, no message from Hemanth)")
    forged = dict(yes, quote="(written by Claude, no message from Hemanth)")      # Hemanth's name, Claude's hand
    out["H2"] = {
        "a record naming Claude Code": gate.predicate(prop13, [as_claude], RUN, now),
        "a record naming Hemanth, written by Claude with no message from Hemanth": gate.predicate(prop13, [forged], RUN, now),
    }
    for k in ("H1", "H2"):
        for case, v in out[k].items():
            if isinstance(v, dict):
                out[k][case] = {"verdict": v["verdict"], "reason": v.get("reason")}

    # H3: "four years" in words
    out["H3"] = [seeded("Data Engineer", "Boston, MA", "Python and SQL. " + t) for t in
                 ("You have 4 years of experience.", "You have four years of experience.",
                  "Four or more years of experience required.", "At least five years of experience.")]
    # H4: a non-US job written like a US location
    out["H4"] = [seeded("Data Engineer", loc, "Python and SQL. 1+ years of experience.") for loc in
                 ("Toronto, CA", "Toronto, Ontario", "Vancouver, BC", "London, ON", "Dublin, CA")]
    # H5: Applied AI
    rows = [r for r in rows_from["rows"] if re.search(r"applied\s*ai", r["title"], re.I)]
    out["H5"] = {"real Dec 16 postings with 'Applied AI' in the title": len(rows),
                 "by outcome": {o: sum(1 for r in rows if r["outcome"] == o) for o in {r["outcome"] for r in rows}},
                 "by rule": {}, "real": [{k: r[k] for k in ("title", "location", "outcome", "decided_by", "reason")} for r in rows],
                 "seeded": [seeded(t, "Boston, MA", "Python and SQL. 2+ years of experience building LLM applications.")
                            for t in ("Applied AI Engineer", "AppliedAI Engineer", "AppliedAI Specialist")]}
    for r in rows:
        key = r["decided_by"] if r["decided_by"] != "G0" else r["reason"].split(":")[0]
        out["H5"]["by rule"][key] = out["H5"]["by rule"].get(key, 0) + 1
    # H6: Microsoft stack
    posts = gate.load_run_postings(ROOT / "runs-js4" / RUN)
    ms = re.compile(r"\b(Azure|Microsoft Fabric|Synapse|Power BI|\.NET|C#)", re.I)
    mrows = [r for r in rows_from["rows"] if r["key"] in posts and ms.search(posts[r["key"]]["text"])]
    out["H6"] = {"real Dec 16 postings naming Azure / Fabric / Synapse / Power BI / .NET / C#": len(mrows),
                 "by outcome": {o: sum(1 for r in mrows if r["outcome"] == o) for o in {r["outcome"] for r in mrows}},
                 "proposed or queued": [{k: r[k] for k in ("title", "outcome", "decided_by")} for r in mrows
                                        if r["outcome"] == "propose" or r["decided_by"] == "budget"],
                 "seeded": [seeded("Data Engineer", "Boston, MA", t + " 1+ years of experience.") for t in
                            ("Azure Data Factory, Azure Synapse, Microsoft Fabric and Power BI.",
                             "Azure Data Factory, Azure Synapse, Microsoft Fabric, C# and .NET.")]}
    out["proposed_in"] = {r["title"]: r.get("rank") for r in rows_from["items_detail"]}
    (OUT.with_name(OUT.stem + "-after.json") if after else OUT).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("written")


if __name__ == "__main__":
    sys.exit(main(after=sys.argv[1:] == ["after"]))
