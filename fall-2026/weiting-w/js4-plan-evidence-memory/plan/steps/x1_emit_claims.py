"""X1 -- emit every claim the agent makes about every posting.

Amendment A11. Seven claims per posting, 452 postings. Each claim carries the
basis it came from, so that the check for it in `X3` can be required to read
something else.
"""

from __future__ import annotations

import collections
import json

from claims import claims as cl

DAY1_BOARD = "greenhouse:reddit"


def run(caps, plan, step) -> dict:
    corpus = caps.read_json("evidence/corpus.json")["postings"]
    decisions = {d["identity"]: d for d in
                 caps.read_json("evidence/decisions.json")["decisions"]}
    day1 = caps.read_json("evidence/board-day1.json")["postings"]
    day1_live = {p["posting_id"]: True for p in day1}

    rows, by_kind, insufficient = [], collections.Counter(), collections.Counter()
    for p in corpus:
        for c in cl.for_posting(p, decisions[p["id"]], day1_live, DAY1_BOARD):
            rows.append(c.as_dict())
            by_kind[c.claim] += 1
            if c.value == cl.INSUFFICIENT:
                insufficient[c.claim] += 1

    caps.write_text("evidence/claims.jsonl",
                    "".join(json.dumps(r, ensure_ascii=False) + "\n"
                            for r in rows))
    caps.write_json("evidence/claims-summary.json", {
        "step": "X1",
        "postings": len(corpus),
        "claims": len(rows),
        "per_claim": dict(sorted(by_kind.items())),
        "insufficient_per_claim": dict(sorted(insufficient.items())),
        "note": "`insufficient` is a value, not a failure. Absence is not "
                "denial (JS3's rule E3): 277 postings say nothing about work "
                "authorization and none of them says no.",
    })
    return {"postings": len(corpus), "claims": len(rows),
            "insufficient": dict(sorted(insufficient.items()))}
