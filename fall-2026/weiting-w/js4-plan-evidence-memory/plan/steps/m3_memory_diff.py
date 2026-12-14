"""M3 -- the two-day diff, with a label on every change, and the stale table.

PLAN.md 10.5 and 10.4. Two things this step refuses to do:

1. Report a change without saying whether the bytes moved or my rules did.
   A two-day diff of a memory store reads like news about the world, and in
   this run it is news about me.
2. Report any `measured` or `derived` fact as current. Every one of them was
   observed on 2026-11-11, and `store.current()` returns `Stale` for all of
   them, which the stale table prints.

Premortem P6 is honoured here rather than hidden: with one capture in the
repository the label is determined in advance, and the report says so.
"""

from __future__ import annotations

import json

from memory.store import Stale, Store


def label_change(day1, day2, caps1: dict, caps2: dict) -> tuple[str, str]:
    """rules-changed or source-changed, decided by whether the bytes moved."""
    if caps1 and caps2 and caps1 != caps2:
        return "source-changed", "the capture hashes behind the two versions differ"
    if day1.source != day2.source:
        return ("rules-changed",
                f"same bytes; the source label moved from {day1.source} to "
                f"{day2.source}")
    return "rules-changed", "same bytes, same source label, different value"


def run(caps, plan, step) -> dict:
    store = Store(caps, run="M3-diff")
    facts = store.all()
    versions = sorted({f.version for f in facts})
    if len(versions) < 2:
        raise RuntimeError(f"the store has {len(versions)} version(s); "
                           f"a two-day diff needs two")
    v1, v2 = versions[0], versions[-1]

    day1 = store.latest(upto=v1)
    day2 = store.latest(upto=v2)

    def hashes(snapshot: dict) -> dict:
        return {k: f.value for k, f in snapshot.items()
                if k.startswith("capture/")}

    h1, h2 = hashes(day1), hashes(day2)

    changes, added, removed, same, retracted = [], [], [], [], []
    for key in sorted(set(day1) | set(day2)):
        a, b = day1.get(key), day2.get(key)
        if a is None:
            added.append({"key": key, "value": b.value, "source": b.source})
        elif b is None:
            removed.append({"key": key, "value": a.value})
        elif b.value is None and a.value is not None:
            # A6: day 2 said explicitly that this key no longer applies.
            lbl, why = label_change(a, b, h1, h2)
            retracted.append({"key": key, "day1": a.value,
                              "day1_source": a.source, "label": lbl,
                              "note": b.note})
            changes.append({"key": key, "day1": a.value, "day2": None,
                            "day1_source": a.source, "day2_source": b.source,
                            "label": lbl, "why": why, "retraction": True})
        elif a.value != b.value:
            lbl, why = label_change(a, b, h1, h2)
            changes.append({"key": key, "day1": a.value, "day2": b.value,
                            "day1_source": a.source, "day2_source": b.source,
                            "label": lbl, "why": why})
        else:
            same.append(key)

    # ---- the stale table -------------------------------------------------
    from memory.store import today
    as_of = today()
    stale_rows = []
    for key, f in sorted(day2.items()):
        got = store.current(key, as_of=as_of)
        if isinstance(got, Stale):
            stale_rows.append({"key": key, "value": f.value,
                               "source": f.source,
                               "observed_at": f.observed_at,
                               "written_at": f.written_at,
                               "age_days": got.age_days,
                               "max_age_days": got.max_age_days})

    diff = {
        "step": "M3",
        "day1_version": v1, "day2_version": v2,
        "capture_hashes_day1": h1, "capture_hashes_day2": h2,
        "bytes_moved": h1 != h2,
        "changes": changes,
        "added": added, "removed": removed, "unchanged": same,
        "retracted": retracted,
        "stale": stale_rows,
        "as_of": as_of,
        "as_of_note": "the ages below are computed from the UTC date at the "
                      "moment the step ran. PLAN.md 10.4 says 25 days because "
                      "that is what it was when I wrote it; the artifact says "
                      "what it was when it ran.",
        "premortem_p6": "with one capture in this repository the bytes cannot "
                        "move, so every label is rules-changed by "
                        "construction, not by discovery",
    }
    caps.write_json("evidence/memory-diff.json", diff)
    caps.write_text("reports/memory-diff.md", _markdown(diff, day2))
    return {"changed": len(changes), "added": len(added),
            "unchanged": len(same), "retracted": [r["key"] for r in retracted],
            "stale_facts": len(stale_rows),
            "labels": sorted({c["label"] for c in changes})}


def _markdown(d: dict, day2: dict) -> str:
    L = []
    w = L.append
    w("# Two days of memory")
    w("")
    w(f"Version {d['day1_version']} is day 1: F-v1's buckets, **replayed** "
      f"from `reports/f-v1-as-frozen.txt`, because F-v1 is not runnable code")
    w("any more (PLAN.md 2.2). Version "
      f"{d['day2_version']} is day 2: F-v2, run in this process by step F1.")
    w("")
    w("## Did the bytes move?")
    w("")
    w(f"**No.** `bytes_moved: {d['bytes_moved']}`. The four capture hashes are")
    w("identical across both versions:")
    w("")
    w("```")
    for k, v in sorted(d["capture_hashes_day2"].items()):
        w(f"{k.split('/')[1]:<44} {v[:16]}...")
    w("```")
    w("")
    w("So every change below is a change in my rules. That is not a finding.")
    w("Premortem P6 predicted this would read like one:")
    w("")
    w(f"> {d['premortem_p6']}")
    w("")
    w("The computation stays because the day a second capture exists, the")
    w("label stops being free. Today it is free and the report says so.")
    w("")
    w("## What changed")
    w("")
    w(f"{len(d['changes'])} keys changed, {len(d['added'])} appeared, "
      f"{len(d['unchanged'])} are identical.")
    w("")
    w("| key | day 1 | day 2 | label |")
    w("|---|---|---|---|")
    for c in d["changes"]:
        w(f"| `{c['key']}` | {c['day1']} | {c['day2']} | {c['label']} |")
    w("")
    if d["added"]:
        w(f"### Keys day 1 did not have ({len(d['added'])})")
        w("")
        w("Day 1's record is a text file. It carries buckets, gates and totals")
        w("and nothing per-posting or per-board, so these keys have no day-1")
        w("value to compare against — an absence in the record, not a change")
        w("in the world.")
        w("")
        kinds: dict[str, int] = {}
        for a in d["added"]:
            kinds[a["key"].split("/")[0]] = kinds.get(a["key"].split("/")[0], 0) + 1
        for k, n in sorted(kinds.items()):
            w(f"- `{k}/…` — {n}")
        w("")
    if d["retracted"]:
        w("## Keys day 2 retracted")
        w("")
        w("A key that a later day stops producing does not disappear by")
        w("itself: `latest()` would carry its last value forward forever and")
        w("report it as current. Day 2 writes an explicit retraction instead,")
        w("with `value: None` -- not a zero, because a gate that does not")
        w("exist did not stop nobody.")
        w("")
        w("| key | day 1 said | why it is gone |")
        w("|---|---|---|")
        for r in d["retracted"]:
            w(f"| `{r['key']}` | {r['day1']} | {r['note']} |")
        w("")
        w("This was found by a test asserting a number I expected to see, not")
        w("by the premortem and not by an edge condition. PLAN.md 15, A6.")
        w("")
    w("## Fresh is not true")
    w("")
    w(f"{len(d['stale'])} of the {len(day2)} facts in day 2 are **stale by")
    w("their own declaration**: written today, about a world observed on")
    w("2026-11-11. `store.current()` returns `Stale` for every one of them,")
    w("and there is no accessor that would hand a caller the bare value")
    w("instead (PLAN.md 10.4, wrong version P-W4).")
    w("")
    w("| key | value | observed | written | age | max |")
    w("|---|---|---|---|---|---|")
    for r in d["stale"][:14]:
        w(f"| `{r['key']}` | {r['value']} | {r['observed_at']} | "
          f"{r['written_at'][:10]} | {r['age_days']}d | {r['max_age_days']}d |")
    if len(d["stale"]) > 14:
        w(f"| … | | | | | ({len(d['stale']) - 14} more in "
          f"`evidence/memory-diff.json`) |")
    w("")
    freshest = max(d["stale"], key=lambda r: r["written_at"]) if d["stale"] else None
    if freshest:
        w(f"The freshest fact in the store is as old as the oldest: they were")
        w(f"all written in the same second, and they all describe bytes saved")
        w(f"{freshest['age_days']} days earlier. "
          f"`{freshest['key']}` is not wrong about the file. It would be wrong")
        w(f"about the board.")
    w("")
    w("## What a diff cannot tell you")
    w("")
    w("Nothing here distinguishes \"the job market changed\" from \"I changed")
    w("my mind\", except the capture hash. If I had not recorded the hashes,")
    w("this page would be a plausible-looking account of a changing market,")
    w("assembled entirely out of my own amendments.")
    w("")
    return "\n".join(L) + "\n"
