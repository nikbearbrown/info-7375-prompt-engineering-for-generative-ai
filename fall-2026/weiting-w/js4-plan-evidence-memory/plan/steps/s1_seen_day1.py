"""S1 -- the seen-postings state at version 1: the board as it was on 2026-10-31.

Amendment A9, PLAN.md 10.6. Three keys per posting, every one `measured` from
the capture bytes and carrying `observed_at: 2026-10-31`, which is 37 days
before this was written. `max_age_days` is 7, so `store.current()` calls all
of them stale -- correctly, and that is a different problem from the one
`S3` is about.
"""

from __future__ import annotations

from memory.store import Store

OBSERVED_AT = "2026-10-31"
MAX_AGE = 7
FACTS = "memory/seen.jsonl"
HEAD = "memory/seen-head.json"


def run(caps, plan, step) -> dict:
    board = caps.read_json("evidence/board-day1.json")
    store = Store(caps, facts=FACTS, head=HEAD, run="S1-seen-day1")

    # S1 owns this store and starts it empty, as M1 does for the facts store.
    caps.write_text(FACTS, "")
    caps.write_json(HEAD, {"version": 0, "written_at": None,
                           "run": "S1-reset", "facts_in_this_version": 0})

    facts = []
    for p in board["postings"]:
        pid = p["posting_id"]
        facts.append({"key": f"seen/{pid}/live", "value": True,
                      "source": "measured", "observed_at": OBSERVED_AT,
                      "max_age_days": MAX_AGE,
                      "note": "present in the board's own response of "
                              "2026-10-31. Not a claim that it is live today."})
        facts.append({"key": f"seen/{pid}/title", "value": p["title"],
                      "source": "stated-by-source", "observed_at": OBSERVED_AT,
                      "note": "the employer's own words for the role"})
        facts.append({"key": f"seen/{pid}/first_published",
                      "value": p["first_published"],
                      "source": "stated-by-source", "observed_at": OBSERVED_AT})

    version = store.write(facts, expected_version=0)
    return {"version": version, "postings": len(board["postings"]),
            "facts": len(facts), "observed_at": OBSERVED_AT,
            "store": FACTS}
