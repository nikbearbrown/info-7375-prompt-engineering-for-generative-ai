"""M1 -- day 1 of the memory store: F-v1's buckets, replayed from a record.

PLAN.md 2.2 and 9.2. F-v1 is not runnable code any more, so day 1 is read out
of the text file JS3 committed and every fact it produces carries the source
label `replayed`. It is not a second execution and this step does not claim
to be one.
"""

from __future__ import annotations

import re

from memory.store import Store

RECORD = "../js3-filter-tool-score/reports/f-v1-as-frozen.txt"
OBSERVED_AT = "2026-11-11"      # when the bytes behind these numbers were captured
MAX_AGE = 7                     # days; PLAN.md 10.4


def parse(text: str) -> dict:
    """Pull F-v1's numbers out of the committed record.

    Deliberately strict: if the record's shape changes, this raises rather
    than filling in a zero. A memory store whose day 1 silently became zeros
    would produce a two-day diff that looked like news.
    """
    def one(pattern: str, name: str) -> int:
        m = re.search(pattern, text)
        if not m:
            raise ValueError(f"{name} not found in {RECORD}")
        return int(m.group(1))

    out = {
        "filter_version": re.search(r"filter=(\S+)", text).group(1),
        "scorer_version": re.search(r"scorer=(\S+)", text).group(1),
        "threshold": one(r"threshold=(\d+)", "threshold"),
        "corpus_total": one(r"corpus: (\d+) postings", "corpus total"),
        "with_body": one(r"(\d+) with a body", "with_body"),
        "without_body": one(r"(\d+) without", "without_body"),
        "shortlisted": one(r"shortlisted\s+(\d+)", "shortlisted"),
        "below_threshold": one(r"below_threshold\s+(\d+)", "below_threshold"),
        "gated": one(r"gated\s+(\d+)", "gated"),
        "cannot_score": one(r"cannot_score\s+(\d+)", "cannot_score"),
        "scored": one(r"scored: (\d+)", "scored"),
    }
    gates = dict(re.findall(r"(G\d_\w+)=(\d+)", text))
    out["gates"] = {k: int(v) for k, v in gates.items()}
    return out


def run(caps, plan, step) -> dict:
    record = parse(caps.read_text(RECORD))
    verified = caps.read_json("evidence/bytes-verified.json")
    store = Store(caps, run="M1-day1")

    facts: list[dict] = []

    def add(key, value, source, **kw):
        facts.append({"key": key, "value": value, "source": source,
                      "observed_at": OBSERVED_AT, **kw})

    add("rule/filter_version", record["filter_version"], "replayed",
        note="F-v1, as recorded in reports/f-v1-as-frozen.txt")
    add("rule/scorer_version", record["scorer_version"], "replayed")
    add("rule/threshold", record["threshold"], "stated-by-me",
        note="FILTER.md section 5. A rule I chose; it does not go stale.")

    add("corpus/total", record["corpus_total"], "replayed", max_age_days=MAX_AGE)
    add("corpus/with_body", record["with_body"], "replayed", max_age_days=MAX_AGE)
    add("corpus/without_body", record["without_body"], "replayed",
        max_age_days=MAX_AGE,
        note="a property of Reddit's Greenhouse list endpoint, not of the "
             "postings")

    for bucket in ("shortlisted", "below_threshold", "gated", "cannot_score"):
        add(f"bucket/{bucket}", record[bucket], "replayed", max_age_days=MAX_AGE)
    add("scored/count", record["scored"], "replayed", max_age_days=MAX_AGE,
        note="F-v1's scorer never ran: every posting with a body was stopped "
             "by a gate")
    for gate, n in sorted(record["gates"].items()):
        add(f"gate/{gate}", n, "replayed", max_age_days=MAX_AGE)

    # The capture hashes behind day 1. The record itself names no hashes, so
    # these are measured from today's bytes and attached to day 1 on the
    # strength of the four files being unchanged in git since JS2 committed
    # them -- SOURCES.md records that check. Without them, M3 could not tell
    # a rules-change from a source-change for day 1 at all, and PLAN.md 10.5
    # would be an assertion instead of a computation.
    for row in verified["files"]:
        add(f"capture/{row['path'].rsplit('/', 1)[-1]}/sha256", row["sha256"],
            "measured",
            note="measured from today's bytes; reports/f-v1-as-frozen.txt "
                 "contains no hashes of its own")

    # M1 declares memory/facts.jsonl as an exclusive output (A3), so M1 owns
    # it and starts it empty. Without this, a second run would append a third
    # and fourth version and M3's "two-day diff" would quietly become a diff
    # of versions 1 and 4.
    caps.write_text("memory/facts.jsonl", "")
    caps.write_json("memory/head.json", {"version": 0, "written_at": None,
                                         "run": "M1-reset",
                                         "facts_in_this_version": 0})
    version = store.write(facts, expected_version=0)
    return {"version": version, "facts": len(facts),
            "all_replayed_or_stated": sorted({f["source"] for f in facts}),
            "day": 1}
