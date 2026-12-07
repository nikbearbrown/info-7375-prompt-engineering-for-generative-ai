"""S2 -- version 2 of the seen state: the same board eleven days later.

Amendment A9. Three things happen here, and the third is the one the
assignment asks for.

1. Every posting in the 2026-11-11 capture is written as live, `measured`,
   `observed_at: 2026-11-11`.
2. **Every posting that was in version 1 and is not in this capture is
   retracted** -- `seen/<id>/live = false`, with the reason. Deleting the key
   would lose that I had ever seen it; leaving it `true` is the failure the
   assignment calls *fresh is not true*, and `S3` names the posting where
   that would have happened.
3. One stale write, on purpose, on this store. PLAN.md 10.3 and premortem
   P5: the seen state is the shared memory the assignment is about, so the
   rejection has to be shown on it and not only on the facts store.
"""

from __future__ import annotations

import json

from memory.store import StaleWrite, Store

OBSERVED_AT = "2026-11-11"
MAX_AGE = 7
BOARD = "greenhouse:reddit"
FACTS = "memory/seen.jsonl"
HEAD = "memory/seen-head.json"


def run(caps, plan, step) -> dict:
    day1 = caps.read_json("evidence/board-day1.json")
    corpus = caps.read_json("evidence/corpus.json")
    day2 = [p for p in corpus["postings"] if p["board"] == BOARD]

    store = Store(caps, facts=FACTS, head=HEAD, run="S2-seen-day2")
    seen_before = {f.key for f in store.all()}

    facts = []
    for p in day2:
        pid = p["posting_id"]
        facts.append({"key": f"seen/{pid}/live", "value": True,
                      "source": "measured", "observed_at": OBSERVED_AT,
                      "max_age_days": MAX_AGE,
                      "note": "present in the board's own response of "
                              "2026-11-11"})
        facts.append({"key": f"seen/{pid}/title", "value": p["title"],
                      "source": "stated-by-source", "observed_at": OBSERVED_AT})
        facts.append({"key": f"seen/{pid}/first_published",
                      "value": p.get("fields", {}).get("first_published"),
                      "source": "stated-by-source", "observed_at": OBSERVED_AT})

    # ---- the retractions: present on day 1, absent on day 2 --------------
    ids2 = {p["posting_id"] for p in day2}
    gone = sorted(p["posting_id"] for p in day1["postings"]
                  if p["posting_id"] not in ids2)
    for pid in gone:
        facts.append({
            "key": f"seen/{pid}/live", "value": False,
            "source": "measured", "observed_at": OBSERVED_AT,
            "max_age_days": MAX_AGE,
            "note": "absent from the board's own response of 2026-11-11, "
                    "having been present on 2026-10-31. False, not a deleted "
                    "key: deleting it would lose that I had seen it.",
        })

    head_before_everything = store.head()
    version = store.write(facts, expected_version=head_before_everything)

    # ---- the stale write, on purpose, on THIS store ----------------------
    stale_expected = head_before_everything
    head_before = store.head()
    lines_before = store.line_count()
    rejected, message = False, ""
    victim = gone[0] if gone else day2[0]["posting_id"]
    try:
        store.write([{"key": f"seen/{victim}/live", "value": True,
                      "source": "measured", "observed_at": OBSERVED_AT,
                      "note": "a second writer that read the head before S2 "
                              "moved it, trying to mark a closed posting live "
                              "again"}],
                    expected_version=stale_expected)
    except StaleWrite as exc:
        rejected, message = True, str(exc)
    head_after = store.head()
    lines_after = store.line_count()
    still = store.latest()[f"seen/{victim}/live"].value

    report = {
        "what": "a second writer on the seen-postings state, holding a version "
                "that was the head when it read it and is behind by the time "
                "it writes. The value it tries to write would mark a closed "
                "posting live again.",
        "store": FACTS,
        "posting_it_tried_to_revive": victim,
        "expected_version_passed": stale_expected,
        "head_at_the_time": head_before,
        "rejected": rejected,
        "message": message,
        "head_before": head_before, "head_after": head_after,
        "lines_before": lines_before, "lines_after": lines_after,
        "value_it_tried_to_write": True,
        "value_still_in_the_store": still,
        "why_three_assertions": "a store that rejected the call and appended "
            "anyway would pass a check that read only the return value "
            "(premortem P5)",
    }
    caps.write_text("evidence/stale-write-seen.txt", _render(report))
    return {"version": version, "live": len(day2), "retracted": len(gone),
            "facts": len(facts), "new_keys": len(
                {f["key"] for f in facts} - seen_before),
            "stale_write_rejected": rejected,
            "head_unchanged": head_before == head_after,
            "no_line_appended": lines_before == lines_after}


def _render(r: dict) -> str:
    L = ["evidence/stale-write-seen.txt",
         "one stale write on the seen-postings state, on purpose.",
         "PLAN.md 10.3 and 10.6, premortem P5.",
         "",
         r["what"],
         "",
         f"  store                   : {r['store']}",
         f"  posting it tried to revive: {r['posting_it_tried_to_revive']}",
         f"  expected_version passed : {r['expected_version_passed']}",
         f"  head at the time        : {r['head_at_the_time']}",
         f"  rejected                : {r['rejected']}",
         f"  head before / after     : {r['head_before']} / {r['head_after']}",
         f"  log lines before / after: {r['lines_before']} / {r['lines_after']}",
         "",
         "the store's answer, verbatim:",
         "",
         f"  {r['message']}",
         "",
         f"it tried to set seen/{r['posting_it_tried_to_revive']}/live back to "
         f"True; the store still holds {r['value_still_in_the_store']}.",
         "",
         "That is the whole point of the version. The posting is gone from the",
         "board, S2 wrote that down, and a writer holding a stale head cannot",
         "undo it by arriving late.",
         "",
         r["why_three_assertions"],
         "",
         "--- json ---",
         json.dumps(r, indent=1, default=str)]
    return "\n".join(L) + "\n"
