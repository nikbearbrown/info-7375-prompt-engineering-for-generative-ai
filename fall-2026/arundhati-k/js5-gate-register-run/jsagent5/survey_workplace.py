"""Run the workplace claim + check over every posting in a saved snapshot. python3 -m jsagent5.survey_workplace DATE"""
import random
import sys
from collections import Counter

from jsagent4 import checks, claims, collect
from jsagent5 import workplace as w


def main(date):
    raw = f"data/raw/{date}"
    posts, _ = collect.collect(raw, offline=True)
    print(f"# Workplace survey on saved snapshot {date}, {len(posts)} postings")
    old, new, val, rows = Counter(), Counter(), Counter(), []
    for p in posts:
        job = collect.raw_job(raw, p["id"])
        oc = [c for c in claims.claims_for(p, True, False) if c["kind"] == "remote"][0]
        o = checks.check_remote(oc, job)["verdict"]
        c = w.claim(p)
        r = w.check(c, job)
        old[(p["board"], o)] += 1
        new[(p["board"], r["verdict"])] += 1
        val[(p["board"], c["value"])] += 1
        rows.append((p, c, r, o))
    print("\nOLD JS4 C-REMOTE verdicts:", dict(sorted(old.items())))
    print("NEW C-WORKPLACE verdicts: ", dict(sorted(new.items())))
    print("NEW claim values:         ", dict(sorted(val.items())))
    print("\nEvery NEW fail (claim and independent check disagree):")
    for p, c, r, o in rows:
        if r["verdict"] == "fail":
            print(f"  {p['id']} | {p['title'][:40]} | claim={c['value']} | {r['detail'][:150]}")
    random.seed(20261211)
    hyb = [x for x in rows if x[1]["value"] == "hybrid" and x[1]["basis"] == "posting text"]
    print(f"\nFor a by-hand check: 8 of {len(hyb)} postings classed hybrid from text (seed 20261211):")
    for p, c, r, o in random.sample(hyb, min(8, len(hyb))):
        print(f"  {p['id']} | {p['title'][:40]} | {p['url']}\n      quote: {c['quote'][:140]!r}")
    for pid in sys.argv[2:]:
        p, c, r, o = [x for x in rows if x[0]["id"] == pid][0]
        print(f"\n{pid}: old C-REMOTE {o}; new claim {c['value']} -> C-WORKPLACE {r['verdict']} ({r['detail'][:90]})")


if __name__ == "__main__":
    main(sys.argv[1])
