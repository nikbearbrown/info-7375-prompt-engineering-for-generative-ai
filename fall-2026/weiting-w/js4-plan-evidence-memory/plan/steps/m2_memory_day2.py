"""M2 -- day 2 of the memory store, and one stale write performed on purpose.

Day 2's facts come from F1, a run in this process, so the bucket counts are
`derived` rather than `replayed`. The board counts and the capture hashes are
`measured`: read out of the saved bytes. All of them carry
observed_at = 2026-11-11, because that is when the world they describe was
observed, and written_at = today. PLAN.md 10.4 is that gap.

The stale write at the end exercises the case premortem P5 says is easy to
miss: not a version that is ahead, but a version that was legitimately
current when the caller read it and is behind by the time the caller writes.
"""

from __future__ import annotations

import json

from memory.store import StaleWrite, Store

OBSERVED_AT = "2026-11-11"
MAX_AGE = 7


def run(caps, plan, step) -> dict:
    summary = caps.read_json("evidence/summary.json")
    decisions = caps.read_json("evidence/decisions.json")["decisions"]
    verified = caps.read_json("evidence/bytes-verified.json")
    store = Store(caps, run="M2-day2")

    facts: list[dict] = []

    def add(key, value, source, **kw):
        facts.append({"key": key, "value": value, "source": source,
                      "observed_at": OBSERVED_AT, **kw})

    add("rule/filter_version", summary["filter_version"], "derived",
        note="F-v2: F-v1 plus amendment A1 from JS3")
    add("rule/scorer_version", summary["scorer_version"], "derived")
    add("rule/threshold", summary["threshold"], "stated-by-me",
        note="FILTER.md section 5, unchanged")

    add("corpus/total", summary["corpus"]["total"], "measured", max_age_days=MAX_AGE)
    add("corpus/with_body", summary["corpus"]["with_body"], "measured",
        max_age_days=MAX_AGE)
    add("corpus/without_body", summary["corpus"]["without_body"], "measured",
        max_age_days=MAX_AGE)

    for bucket, n in summary["counts"].items():
        add(f"bucket/{bucket}", n, "derived", max_age_days=MAX_AGE)
    add("scored/count", summary["scored"], "derived", max_age_days=MAX_AGE)
    for gate, n in sorted(summary["gate_breakdown"].items()):
        add(f"gate/{gate}", n, "derived", max_age_days=MAX_AGE)

    for board, info in sorted(summary["corpus"]["boards"].items()):
        add(f"board/{board}/postings", info["postings"], "measured",
            max_age_days=MAX_AGE,
            note="a count of the postings in a file saved on 2026-11-11, not "
                 "a count of that board's open roles today")
        add(f"board/{board}/with_body", info["with_body"], "measured",
            max_age_days=MAX_AGE)

    for row in verified["files"]:
        add(f"capture/{row['path'].rsplit('/', 1)[-1]}/sha256", row["sha256"],
            "measured",
            note="the bytes behind every measured and derived fact in this "
                 "version. PLAN.md 10.5 uses it to label the two-day diff.")

    scored = [d for d in decisions if d["score"] is not None]
    for d in sorted(scored, key=lambda d: d["identity"]):
        add(f"posting/{d['identity']}/score", d["score"]["total"], "derived",
            max_age_days=MAX_AGE)
        add(f"posting/{d['identity']}/bucket", d["bucket"], "derived",
            max_age_days=MAX_AGE)

    # ---- A6: retract every key day 1 had and day 2 does not produce ------
    # `latest()` carries a key forward forever, so a gate that stopped
    # existing would keep reporting its old count as current. None is the
    # right value and not a zero: a gate that does not exist did not stop
    # nobody, it is not a gate. (JS3's wrong version W1, same reasoning.)
    day1_keys = {f.key for f in store.all()}
    day2_keys = {f["key"] for f in facts}
    retracted = sorted(day1_keys - day2_keys)
    for key in retracted:
        add(key, None, "derived",
            note="retracted: F-v2 does not produce this key. Not a zero -- "
                 "see PLAN.md 15, A6.")

    # ---- the honest write ------------------------------------------------
    head_before_everything = store.head()
    version = store.write(facts, expected_version=head_before_everything)

    # ---- the stale write, on purpose (PLAN.md 10.3, premortem P5) --------
    stale_expected = head_before_everything   # legitimately read, now behind
    head_before = store.head()
    lines_before = store.line_count()
    rejected = False
    message = ""
    try:
        store.write([{"key": "bucket/shortlisted", "value": 999,
                      "source": "derived", "observed_at": OBSERVED_AT}],
                    expected_version=stale_expected)
    except StaleWrite as exc:
        rejected = True
        message = str(exc)
    head_after = store.head()
    lines_after = store.line_count()

    report = {
        "what": "a write whose expected_version was the head when the caller "
                "read it and is behind by the time the caller writes",
        "expected_version_passed": stale_expected,
        "head_at_the_time": head_before,
        "rejected": rejected,
        "message": message,
        "head_before": head_before,
        "head_after": head_after,
        "lines_before": lines_before,
        "lines_after": lines_after,
        "value_it_tried_to_write": {"key": "bucket/shortlisted", "value": 999},
        "value_still_in_the_store":
            store.latest()["bucket/shortlisted"].value,
        "why_three_assertions": "a store that rejected the call and appended "
            "anyway would pass a check that read only the return value "
            "(premortem P5)",
    }
    caps.write_text("evidence/stale-write.txt", _render(report))
    return {"version": version, "facts": len(facts),
            "retracted": retracted,
            "stale_write_rejected": rejected,
            "head_unchanged": head_before == head_after,
            "no_line_appended": lines_before == lines_after,
            "day": 2}


def _render(report: dict) -> str:
    L = ["evidence/stale-write.txt",
         "one stale write, performed on purpose. PLAN.md 10.3, premortem P5.",
         "",
         report["what"],
         "",
         f"  expected_version passed : {report['expected_version_passed']}",
         f"  head at the time        : {report['head_at_the_time']}",
         f"  rejected                : {report['rejected']}",
         f"  head before / after     : {report['head_before']} / {report['head_after']}",
         f"  log lines before / after: {report['lines_before']} / {report['lines_after']}",
         "",
         "the store's answer, verbatim:",
         "",
         f"  {report['message']}",
         "",
         f"it tried to set bucket/shortlisted to "
         f"{report['value_it_tried_to_write']['value']}; the store still holds "
         f"{report['value_still_in_the_store']}.",
         "",
         report["why_three_assertions"],
         "",
         "--- json ---",
         json.dumps(report, indent=1, default=str)]
    return "\n".join(L) + "\n"
