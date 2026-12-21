"""read_deploys -- read deploy history from a service run folder.

On-disk shape (CONTRACT.md 2.6):
    deploys/deploys.json   [{"deploy_id","ts","service","change","version"}]

A deploy's locator is {"deploy_id": "..."} (CONTRACT.md 2.1). As with spans,
`content` is the canonical JSON of the deploy object rather than a byte range.
"""

from __future__ import annotations

import json
import os

from . import canonical_json, make_record, resolve_run_dir

NAME = "read_deploys"
READ_ONLY = True

MAX_LIMIT = 200


def call(
    run_dir=None,
    service=None,
    since=None,
    until=None,
    limit=50,
    start_index=1,
    observed_at=None,
    **_ignored
):
    """Return a list of EvidenceRecord dicts, one per matching deploy event.

    service   keep only deploys for this service
    since     keep deploys with ts >= since (ISO-8601 Z string)
    until     keep deploys with ts <= until

    Timestamps are compared as strings. That is exact, not sloppy: the contract
    fixes one timestamp format ("2026-12-14T18:30:00Z", UTC, fixed width), and
    for that format lexicographic order IS chronological order. Parsing would
    add a failure mode without adding information.
    """
    root = resolve_run_dir(run_dir)
    path = os.path.join(root, "deploys", "deploys.json")
    if not os.path.isfile(path):
        # Path-free on purpose: see read_logs for why.
        raise FileNotFoundError("this run has no deploy history")

    limit = max(0, min(int(limit), MAX_LIMIT))
    stamp = observed_at or _now()

    with open(path, "r", encoding="utf-8") as handle:
        events = json.load(handle)
    if not isinstance(events, list):
        raise ValueError("the deploy history is not a JSON array")

    out = []
    index = int(start_index)
    for event in events:
        if len(out) >= limit:
            break
        if not isinstance(event, dict):
            continue
        if service is not None and event.get("service") != service:
            continue
        ts = str(event.get("ts", ""))
        if since is not None and ts < str(since):
            continue
        if until is not None and ts > str(until):
            continue
        out.append(
            make_record(
                index=index,
                kind="deploy_event",
                source="service/%s" % (event.get("service") or "unknown"),
                locator={"deploy_id": event.get("deploy_id")},
                content=canonical_json(event),
                observed_at=stamp,
            )
        )
        index += 1
    return out


def _now():
    from . import utc_now_iso

    return utc_now_iso()
