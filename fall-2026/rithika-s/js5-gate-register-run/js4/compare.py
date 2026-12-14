"""Compare this run's raw postings with memory (PLAN.md step 3). Pure.

Memory postings are {"<id>": {"status": "listed" | "gone", ...}}.

  new          in raw, not in memory
  still_listed in raw, in memory as listed
  reappeared   in raw, in memory as gone
  gone         in memory, not in raw (whether it was listed or already gone)

The four lists never share an id, and together they equal
memory ids | raw ids.

check_chronology() refuses (ChronologyError) when this run's fetch time is
not strictly later than memory's last_fetched_at, so an old replay can never
be written after a newer run.
"""

import re
from datetime import datetime, timezone

LISTED = "listed"
GONE = "gone"
_COMPACT = re.compile(r"^\d{8}T\d{6}Z$")


class ChronologyError(Exception):
    """This run is not later than the last run recorded in memory."""


class MemoryShapeError(Exception):
    """A memory posting has an id or status this module cannot read."""


def parse_time(value):
    """Timezone-aware datetime from '20261110T183029Z' or ISO 8601.

    A time without a timezone is refused: comparing it would be a guess.
    """
    if not isinstance(value, str):
        raise ValueError(f"time {value!r} is not a string")
    if _COMPACT.match(value):
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(
            tzinfo=timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError(f"time {value!r} has no timezone")
    return parsed


def check_chronology(fetched_at, last_fetched_at):
    """Raise ChronologyError unless fetched_at > last_fetched_at.

    last_fetched_at None means memory is empty: any run may go first.
    """
    if last_fetched_at is None:
        return
    this, last = parse_time(fetched_at), parse_time(last_fetched_at)
    if not this > last:
        raise ChronologyError(
            f"this run's fetched_at {fetched_at} is not later than memory's "
            f"last_fetched_at {last_fetched_at}; refusing before any write")


def _as_id(value):
    if isinstance(value, bool):
        raise MemoryShapeError(f"id {value!r} is not an integer")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise MemoryShapeError(f"id {value!r} is not an integer") from None


def partition(raw_ids, memory_postings):
    """Return {"new", "still_listed", "reappeared", "gone"}: sorted int ids."""
    raw = {_as_id(i) for i in raw_ids}
    memory = {}
    for key, entry in (memory_postings or {}).items():
        status = entry.get("status") if isinstance(entry, dict) else None
        if status not in (LISTED, GONE):
            raise MemoryShapeError(f"posting {key}: status {status!r}")
        memory[_as_id(key)] = status
    result = {
        "new": sorted(raw - memory.keys()),
        "still_listed": sorted(i for i in raw & memory.keys()
                               if memory[i] == LISTED),
        "reappeared": sorted(i for i in raw & memory.keys()
                             if memory[i] == GONE),
        "gone": sorted(memory.keys() - raw),
    }
    return result


def compare(raw_ids, memory_data, fetched_at):
    """Chronology check, then partition. memory_data may be None (empty)."""
    memory_data = memory_data or {}
    check_chronology(fetched_at, memory_data.get("last_fetched_at"))
    return partition(raw_ids, memory_data.get("postings", {}))
