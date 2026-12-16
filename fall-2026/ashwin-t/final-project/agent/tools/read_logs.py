"""read_logs -- read JSONL log lines from a service run folder.

On-disk shape (CONTRACT.md 2.6):
    logs/<service>.log   JSONL, one object per line:
                         {"ts","level","service","msg","fields":{}}

A log line's locator is {"file": "logs/api.log", "line": N} with N 1-BASED.
`content` for this tool is the line exactly as it sits on disk, newline
stripped -- genuinely verbatim bytes, no re-serialisation.
"""

from __future__ import annotations

import json
import os

from . import make_record, resolve_run_dir

NAME = "read_logs"
READ_ONLY = True

#: Hard ceiling. A tool call cannot drag an unbounded file into the context
#: window and blow the step budget's usefulness; the agent must narrow instead.
MAX_LIMIT = 200


def call(
    run_dir=None,
    service="api",
    level=None,
    contains=None,
    start_line=1,
    limit=50,
    start_index=1,
    observed_at=None,
    **_ignored
):
    """Return a list of EvidenceRecord dicts, one per matching log line.

    run_dir     the service run folder (contains logs/, traces/, deploys/)
    service     picks the file: logs/<service>.log
    level       optional exact match on the line's "level" field
    contains    optional case-insensitive substring match on the raw line
    start_line  1-based line to begin at (lets the agent page through)
    limit       maximum records to return, capped at MAX_LIMIT
    start_index 1-based evidence number for the FIRST record returned; the
                loop passes the running total so ids are unique per run
    observed_at ISO-8601 Z timestamp to stamp on every record. Required by
                tests for determinism; the loop supplies the real clock.

    Unknown keyword arguments are ignored rather than raising: the model
    proposes these args and a hallucinated extra key should cost the agent a
    step, not crash the run. An unknown *tool* is a different matter and is
    refused in agent/policy.py.
    """
    root = resolve_run_dir(run_dir)
    rel = os.path.join("logs", "%s.log" % service)
    path = os.path.join(root, rel)
    if not os.path.isfile(path):
        # Named by SERVICE, not by path. A scenario folder is named after the
        # scenario, so echoing a path here would leak the answer family into
        # the loop's journal and then into the next prompt (see loop.scrub).
        raise FileNotFoundError("no log file for service %r in this run" % service)

    limit = max(0, min(int(limit), MAX_LIMIT))
    start_line = max(1, int(start_line))
    needle = contains.lower() if isinstance(contains, str) else None
    stamp = observed_at or _now()

    out = []
    index = int(start_index)
    # newline="" keeps the file's own line endings out of the way; we strip the
    # terminator ourselves so `content` never depends on CRLF vs LF.
    with open(path, "r", encoding="utf-8", newline="") as handle:
        for lineno, raw in enumerate(handle, start=1):
            if lineno < start_line:
                continue
            if len(out) >= limit:
                break
            text = raw.rstrip("\r\n")
            if not text.strip():
                continue  # blank separator lines are not evidence
            if needle is not None and needle not in text.lower():
                continue
            if level is not None and not _level_matches(text, level):
                continue
            out.append(
                make_record(
                    index=index,
                    kind="log_line",
                    source="service/%s" % service,
                    # Locator path is relative to the run folder, exactly as
                    # the contract writes it ("logs/api.log"), so a manifest
                    # stays valid if the run folder is moved or copied.
                    locator={"file": rel.replace(os.sep, "/"), "line": lineno},
                    content=text,
                    observed_at=stamp,
                )
            )
            index += 1
    return out


def _level_matches(text, level):
    """Compare the line's "level" field, tolerating a corrupt line.

    A line that is not valid JSON cannot match a level filter, so it is
    dropped -- but only when a filter was actually asked for. With no filter a
    corrupt line is still returned verbatim, because "the logs contain garbage
    at line N" is itself evidence and hiding it would be the tool lying to the
    agent.
    """
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return False
    return isinstance(obj, dict) and obj.get("level") == level


def _now():
    from . import utc_now_iso

    return utc_now_iso()
