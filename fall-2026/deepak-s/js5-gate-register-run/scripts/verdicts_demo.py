"""JS5 audit finding F7: show the gate's DEFER and ESCALATE on real postings.

The proposals are SEEDED (built here, never approved); the items and their fresh lookups are real.
- DEFER: the 3 real day-3 items, reviewed with an attention budget of 2. The third is over budget
  and deferred, never approved, and there is no approval yet.
- ESCALATE: the real posting lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278 (day-2 dataset,
  authorization text) as a proposal item in a scope naming its own run, with a real fresh lookup.
No approval record is created: approvals=[] in both.
Run: .venv/bin/python -B scripts/verdicts_demo.py
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import json
import sys
from datetime import datetime, timezone

sys.path.insert(0, ".")
from jobwatch import gate  # noqa: E402


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    tools = gate.gate_tools()
    boards = {f"{b['system']}:{b['slug']}": b for b in json.load(open("config/boards.json"))["boards"]}
    approvers = gate.read_approvers(tools)
    out = {"SEEDED": "proposals built for this demonstration; items and lookups are real; no approvals"}
    day3 = json.load(open("proposals/20261213T205808Z-v1.json"))
    created = now()
    expires = gate.expiry_for(created)
    p = gate.build_proposal(day3["items"], day3["scope"], created, expires, proposal_id="SEEDED-defer-demo", budget=10)
    at = now()
    lk = {it["key"]: gate.lookup_item(tools, it, boards, at)[0] for it in p["items"]}
    v = gate.decide(p, [], lk, now(), approvers, budget=2)
    out["defer"] = {"proposal_items": [it["key"] for it in p["items"]], "budget": 2,
                    "lookups": {k: x["status"] for k, x in lk.items()}, **v.to_json()}
    line = next(json.loads(l) for l in open("data/postings-20261206T190004Z.jsonl")
                if json.loads(l)["key"] == "lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278")
    it = gate.make_item(line["key"], line["title"], line["location"], line["url"], None, "20261206T190004Z", "",
                        auth_quote=gate.authorization_quote(line["text"]))
    day2_scope = {**day3["scope"], "collection_date": "2026-12-06", "source_run": "20261206T190004Z"}  # the item's own run
    q = gate.build_proposal([it], day2_scope, created, expires, proposal_id="SEEDED-escalate-demo")
    lk2 = {it["key"]: gate.lookup_item(tools, it, boards, now())[0]}
    v2 = gate.decide(q, [], lk2, now(), approvers)
    out["escalate"] = {"proposal_items": [it["key"]], "lookups": {k: x["status"] for k, x in lk2.items()}, **v2.to_json()}
    print(json.dumps(out, indent=1))
    return 0 if (v.verdict == "DEFER" and v2.verdict == "ESCALATE") else 1


if __name__ == "__main__":
    sys.exit(main())
