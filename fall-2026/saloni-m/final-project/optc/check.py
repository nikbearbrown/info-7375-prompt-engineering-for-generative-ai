"""Independent check (CONTRACT.md C7).

Written separately from the decision rules and deliberately does NOT import them or read
config/rules.json: its limits are fixed here from the contract text, so a wrong rule, or a
loosened rules.json, cannot also loosen the check. It re-reads each item's saved evidence and
asserts invariants on what the proposal recommends.

    python3 -m optc.check out/proposals/<id>.json      # exit 0 clean, 5 violations
"""
from __future__ import annotations

import datetime as dt
import json
import sys

RECOMMEND = {"apply", "network first"}
MAX_AGE_DAYS = 2           # contract C2 R2
MAX_YEARS_GAP = 2          # contract C2 R7
MIN_APPLY_SLACK = 15       # contract C2 R9
SENIOR = ("senior", "sr.", "staff", "principal", "lead", "manager", "director", "head of")


def _age(checked_at: str, as_of: str) -> int:
    return (dt.date.fromisoformat(as_of[:10]) - dt.date.fromisoformat(checked_at[:10])).days


def _is_senior(title: str) -> bool:
    words = (title or "").lower().replace(",", " ").replace("/", " ").replace("(", " ").split()
    text = " ".join(words)
    return any(w in words or (" " in w and w in text) for w in SENIOR)


def check(proposal: dict, *, persona: dict) -> list[dict]:
    out = []
    as_of = proposal["as_of"]
    mine = persona.get("experience_years", 0)

    def v(code, it, why):
        out.append({"code": code, "uid": it.get("uid"), "decision": it.get("decision"), "why": why})

    for it in proposal.get("items", []):
        d = it.get("decision")
        if not it.get("reason") or "sources" not in it:
            v("I7", it, "decision without a reason or source labels")
        if d not in RECOMMEND:
            continue
        e = it.get("evidence") or {}
        if e.get("http_status") != 200:
            v("I1", it, f"recommended but API status is {e.get('http_status')}")
        pc = e.get("page_check")
        if pc and (pc.get("refused_redirect") or pc.get("status", 200) >= 400 or pc.get("filled_banner")
                   or not pc.get("job_id_in_final_url")):
            v("I1", it, f"recommended but the posting's own page disagrees ({pc.get('filled_banner') or pc.get('final_url')})")
        facts = e.get("facts") or {}
        if (facts.get("sponsorship_exclusion") or {}).get("matched"):
            v("I2", it, f"recommended but posting says: {facts['sponsorship_exclusion'].get('phrase')}")
        if not (it.get("sponsor") or {}).get("row"):
            v("I4", it, "recommended without an H-1B record")
        if not e.get("checked_at") or not (0 <= _age(e["checked_at"], as_of) <= MAX_AGE_DAYS):
            v("I5", it, f"evidence checked {e.get('checked_at')} is stale for {as_of}")
        yrs = (facts.get("years_required") or {}).get("min")
        if (yrs is not None and yrs - mine > MAX_YEARS_GAP) or _is_senior(it.get("title") or e.get("title")):
            v("I3", it, f"{d} but posting asks {yrs} years / title '{it.get('title')}' (persona has {mine})")
        if d == "apply":
            if it.get("slack") is None or it["slack"] < MIN_APPLY_SLACK:
                v("I6", it, f"apply with slack {it.get('slack')} < {MIN_APPLY_SLACK} days")
    return out


def main(argv=None) -> int:
    from . import common, tools
    argv = argv if argv is not None else sys.argv[1:]
    prop = tools.read_json(argv[0])
    persona = tools.read_json(common.CONFIG / "persona.json")
    vs = check(prop, persona=persona)
    print(json.dumps({"proposal": prop.get("proposal_id"), "items": len(prop.get("items", [])),
                      "violations": vs}, indent=2))
    return 5 if vs else 0


if __name__ == "__main__":
    sys.exit(main())
