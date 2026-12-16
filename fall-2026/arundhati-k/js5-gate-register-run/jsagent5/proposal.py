"""The PROPOSAL (not the gate): snapshot -> JS3 filter v1.1 -> JS4 checks on each kept posting -> proposal dict.

Built 2026-12-04 before APPROVAL.md was written; it contains no approval logic, no fingerprint and no expiry
(those are APPROVAL.md decisions and live in jsagent5/gate.py once APPROVAL.md is committed).
Every skipped posting keeps the filter's reason, so the skip rate is computed from records, not asserted.
"""
from collections import Counter
from pathlib import Path

from jsagent3.filter import decide, load_rules
from jsagent4 import checks, claims, collect

from . import workplace


def evidence_for(posting, job):
    """JS4 checks for one kept posting. Each result names the check that decided it."""
    out = []
    for c in claims.claims_for(posting, listed_today=True, seen_before=False):
        k = c["kind"]
        if k == "pay":
            out.append(checks.check_pay(c, job))
        elif k == "remote":  # JS4 yes/no remote + C-REMOTE replaced 2026-12-11 (see jsagent5/workplace.py)
            out.append(workplace.check(workplace.claim(posting), job))
        elif k == "work_auth" and c.get("value") == "mentions":
            out += [checks.check_quote(c, job), checks.check_mentions(c, job)]
        elif k == "work_auth" and c.get("value") == "silent":
            out.append(checks.check_silent(c, job))
    return out


def build(raw_dir, snapshot_date, seeded, rules_version="v1.1", persona="persona/rohan-desai.resume.example.json"):
    raw_dir = Path(raw_dir)
    postings, report = collect.collect(raw_dir, offline=True)
    rules = load_rules(rules_version)
    items, skipped = [], []
    for p in postings:
        d = decide(p, rules)
        if not d["keep"]:
            skipped.append({"id": p["id"], "title": p["title"], "reason": d["reason"]})
            continue
        job = collect.raw_job(raw_dir, p["id"])
        items.append({"id": p["id"], "title": p["title"], "location": p["location"], "url": p["url"],
                      "filter_reason": d["reason"], "rank": d["rank"], "topics": d["topics"],
                      "evidence": evidence_for(p, job)})
    items.sort(key=lambda x: (-x["rank"], x["id"]))
    return {
        "scope": {"boards": sorted(collect.BOARDS), "board_status": {b: r["status"] for b, r in report.items()},
                  "snapshot_date": snapshot_date, "seeded": bool(seeded), "filter_version": rules["version"],
                  "persona": persona},
        "items": items,
        "skipped": skipped,
        "counts": {"evaluated": len(postings), "kept": len(items), "skipped": len(skipped),
                   "skip_reasons": dict(Counter(s["reason"].split(":")[0].split(" <")[0] for s in skipped))},
    }
