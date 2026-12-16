"""query_traces -- read spans from a service run folder.

On-disk shape (CONTRACT.md 2.6):
    traces/<trace_id>.json   {"trace_id", "spans":[
                               {"span_id","parent_id","name","start",
                                "duration_ms","attrs":{}}]}

A span's locator is {"trace_id": "...", "span_id": "..."} (CONTRACT.md 2.1).

`content` here is the canonical JSON of the span object, not a byte range:
a span lives inside a pretty-printed file and has no byte range of its own.
See agent/tools/__init__.canonical_json for why, and note that the checker has
to use the same helper when it re-reads a locator.
"""

from __future__ import annotations

import json
import os

from . import canonical_json, make_record, resolve_run_dir

NAME = "query_traces"
READ_ONLY = True

MAX_LIMIT = 200


def call(
    run_dir=None,
    trace_id=None,
    name_contains=None,
    min_duration_ms=None,
    limit=50,
    start_index=1,
    observed_at=None,
    **_ignored
):
    """Return a list of EvidenceRecord dicts, one per matching span.

    trace_id        read only traces/<trace_id>.json; None reads every trace
                    file in the folder, in sorted filename order
    name_contains   case-insensitive substring match on the span name
    min_duration_ms keep spans at least this slow (the usual way in to a
                    latency fault)
    start_index     1-based evidence number for the first record returned
    observed_at     ISO-8601 Z stamp; supplied by tests for determinism
    """
    root = resolve_run_dir(run_dir)
    traces_dir = os.path.join(root, "traces")
    if not os.path.isdir(traces_dir):
        # Path-free on purpose: see read_logs for why.
        raise FileNotFoundError("this run has no traces")

    limit = max(0, min(int(limit), MAX_LIMIT))
    needle = name_contains.lower() if isinstance(name_contains, str) else None
    floor = float(min_duration_ms) if min_duration_ms is not None else None
    stamp = observed_at or _now()

    files = _trace_files(traces_dir, trace_id)
    out = []
    index = int(start_index)
    for path in files:
        if len(out) >= limit:
            break
        with open(path, "r", encoding="utf-8") as handle:
            doc = json.load(handle)
        # The trace_id in the document wins over the filename: the locator has
        # to be the id a reader can look up, not a guess from the path.
        tid = doc.get("trace_id") or os.path.splitext(os.path.basename(path))[0]
        for span in doc.get("spans", []) or []:
            if len(out) >= limit:
                break
            if not isinstance(span, dict):
                continue
            if needle is not None and needle not in str(span.get("name", "")).lower():
                continue
            if floor is not None and not _at_least(span.get("duration_ms"), floor):
                continue
            attrs = span.get("attrs") or {}
            service = attrs.get("service") if isinstance(attrs, dict) else None
            out.append(
                make_record(
                    index=index,
                    kind="trace_span",
                    # Prefer the span's own attrs.service so a claim can say
                    # which component emitted it; fall back to the trace file.
                    source=("service/%s" % service) if service else ("traces/%s" % tid),
                    locator={"trace_id": tid, "span_id": span.get("span_id")},
                    content=canonical_json(span),
                    observed_at=stamp,
                )
            )
            index += 1
    return out


def _trace_files(traces_dir, trace_id):
    if trace_id:
        path = os.path.join(traces_dir, "%s.json" % trace_id)
        if not os.path.isfile(path):
            raise FileNotFoundError("no trace %r in this run" % trace_id)
        return [path]
    # sorted() so a run over a whole folder is reproducible on any filesystem.
    return [
        os.path.join(traces_dir, n)
        for n in sorted(os.listdir(traces_dir))
        if n.endswith(".json")
    ]


def _at_least(value, floor):
    try:
        return float(value) >= floor
    except (TypeError, ValueError):
        return False


def _now():
    from . import utc_now_iso

    return utc_now_iso()
