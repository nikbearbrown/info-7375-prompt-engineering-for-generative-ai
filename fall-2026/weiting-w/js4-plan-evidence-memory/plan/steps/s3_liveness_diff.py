"""S3 -- the two-day diff of the seen state, and fresh-is-not-true by name.

Amendment A9, PLAN.md 10.6. Two real observations of one board, eleven days
apart, both with recorded hashes:

    version 1   2026-10-31   JS1's capture, kept by JS2 as a fixture
    version 2   2026-11-11   JS2's own capture of the same endpoint

This is the two-day diff the assignment asks for. PLAN.md 10.5's other diff
compares two *rule* versions over one set of bytes and stays, clearly
labelled as not being this.

The honest limit, stated here and in the report: a posting disappearing from
a board is not a role being filled. It can be unpublished, reposted under a
new id, or moved. Nothing in this repository can tell those apart.
"""

from __future__ import annotations

import json

from memory.store import Stale, Store

FACTS = "memory/seen.jsonl"
HEAD = "memory/seen-head.json"
BOARD = "greenhouse:reddit"


def run(caps, plan, step) -> dict:
    day1_board = caps.read_json("evidence/board-day1.json")
    store = Store(caps, facts=FACTS, head=HEAD, run="S3-liveness")
    facts = store.all()
    versions = sorted({f.version for f in facts})
    if len(versions) < 2:
        raise RuntimeError(f"the seen store has {len(versions)} version(s)")
    v1, v2 = versions[0], versions[-1]

    snap1 = store.latest(upto=v1)
    snap2 = store.latest(upto=v2)

    def live_ids(snap, want: bool) -> set[str]:
        return {k.split("/")[1] for k, f in snap.items()
                if k.endswith("/live") and f.value is want}

    live1 = live_ids(snap1, True)
    live2 = live_ids(snap2, True)
    retracted = live_ids(snap2, False)

    gone = sorted(live1 - live2)
    new = sorted(live2 - live1)
    both = sorted(live1 & live2)

    titles1 = {k.split("/")[1]: f.value for k, f in snap1.items()
               if k.endswith("/title")}

    # ---- fresh is not true, with a name ---------------------------------
    case = None
    if gone:
        pid = gone[0]
        before = snap1[f"seen/{pid}/live"]
        after = snap2[f"seen/{pid}/live"]
        case = {
            "id": pid,
            "title": titles1.get(pid),
            "memory_says_live_as_of": before.observed_at,
            "written_at": before.written_at,
            "absent_from": "the board's own response of 2026-11-11",
            "what_version_1_held": before.value,
            "what_version_2_holds": after.value,
            "url": next((p["url"] for p in day1_board["postings"]
                         if p["posting_id"] == pid), None),
            "why_it_matters": "version 1 says live and was written minutes "
                              "ago. Without the retraction in version 2, "
                              "latest() would still answer True, and a "
                              "shortlist built from it would send me at a "
                              "posting that is not there.",
        }

    # ---- what the store says about the retracted posting now ------------
    current = None
    if case:
        got = store.current(f"seen/{case['id']}/live")
        current = {"type": type(got).__name__,
                   "value": (got.fact.value if isinstance(got, Stale)
                             else getattr(got, "value", None)),
                   "age_days": got.age_days if isinstance(got, Stale) else None}

    diff = {
        "step": "S3",
        "board": BOARD,
        "day1": {"version": v1, "observed_at": "2026-10-31",
                 "live": len(live1)},
        "day2": {"version": v2, "observed_at": "2026-11-11",
                 "live": len(live2), "retracted": len(retracted)},
        "gone": len(gone), "new": len(new), "in_both": len(both),
        "arithmetic": f"{len(live1)} - {len(gone)} + {len(new)} = "
                      f"{len(live1) - len(gone) + len(new)}",
        "gone_ids": gone, "new_ids": new,
        "gone_titles": [{"id": p, "title": titles1.get(p)} for p in gone],
        "fresh_is_not_true": case,
        "what_the_store_answers_now": current,
        "what_this_is_not": "a count of roles filled. A posting can be "
            "unpublished, reposted under a new id, or moved between boards, "
            "and nothing in this repository can tell those apart.",
    }
    caps.write_json("evidence/liveness-diff.json", diff)
    caps.write_text("reports/liveness-diff.md", _markdown(diff))
    return {"gone": len(gone), "new": len(new), "in_both": len(both),
            "named_case": (case or {}).get("id")}


def _markdown(d: dict) -> str:
    L = []
    w = L.append
    w("# Two days of one board")
    w("")
    w(f"`{d['board']}`, the same endpoint, eleven days apart. Both captures "
      f"are real")
    w("responses with hashes recorded before this run read them — `V1` and")
    w("`V2` check them, and `R-BYTES` / `R-GIVEN` stop the run on a mismatch.")
    w("")
    w("| | version | observed | live postings |")
    w("|---|---|---|---|")
    w(f"| day 1 | {d['day1']['version']} | {d['day1']['observed_at']} | "
      f"{d['day1']['live']} |")
    w(f"| day 2 | {d['day2']['version']} | {d['day2']['observed_at']} | "
      f"{d['day2']['live']} |")
    w("")
    w("## The diff")
    w("")
    w(f"- **{d['gone']} gone** — in the board's response on 2026-10-31, not in "
      f"its response on 2026-11-11")
    w(f"- **{d['new']} new** — the other way round")
    w(f"- **{d['in_both']} in both**")
    w("")
    w(f"`{d['arithmetic']}`")
    w("")
    w(f"The {d['gone']} are not deleted from memory. Each one is written as")
    w("`seen/<id>/live = false` at version 2, with the reason. Deleting the key")
    w("would lose that I had ever seen the posting; leaving it `true` is the")
    w("next section.")
    w("")
    c = d["fresh_is_not_true"]
    if c:
        w("## Fresh is not true")
        w("")
        w("A posting my memory lists as live, which is gone.")
        w("")
        w(f"- **id** `{c['id']}`")
        w(f"- **title** {c['title']}")
        w(f"- version 1 holds `live = {c['what_version_1_held']}`, observed "
          f"**{c['memory_says_live_as_of']}**, written "
          f"**{c['written_at'][:10]}**")
        w(f"- version 2 holds `live = {c['what_version_2_holds']}`, because the "
          f"board's own response of 2026-11-11 does not contain it")
        w("")
        w(f"> {c['why_it_matters']}")
        w("")
        cur = d["what_the_store_answers_now"]
        if cur:
            w(f"Asked for that key today, the store returns a `{cur['type']}` "
              f"wrapping the value `{cur['value']}`"
              + (f", {cur['age_days']} days past its `max_age_days`."
                 if cur["age_days"] is not None else "."))
            w("")
            w("So there are two separate failures here and the store "
              "distinguishes them:")
            w("the value was **wrong** (the posting had closed), and the "
              "observation is")
            w("**old** (eleven days before the second capture, and weeks "
              "before today).")
            w("A store that only tracked age would have reported the first "
              "one as fresh")
            w("for the eleven days in between.")
            w("")
    w("## What this is not")
    w("")
    w(f"{d['what_this_is_not']}")
    w("")
    w("`seen/<id>/live = false` means exactly \"absent from the board's "
      "response on")
    w("2026-11-11\". It does not mean filled, withdrawn, or closed to "
      "applicants, and")
    w("the claims matrix abstains on all three.")
    w("")
    w("## The postings that went")
    w("")
    w("| id | title on 2026-10-31 |")
    w("|---|---|")
    for row in d["gone_titles"]:
        w(f"| `{row['id']}` | {str(row['title']).replace('|', '-')} |")
    w("")
    return "\n".join(L) + "\n"
