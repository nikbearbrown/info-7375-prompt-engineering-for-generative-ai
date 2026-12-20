"""Posting IDs, dates and timestamps (PLAN.md v2.3 sections 6, 9, 10; README implementation choices 5, 7).

Not imported by agent/checks/ (PLAN.md section 5 independence rule).
"""

import datetime
import re

_GREENHOUSE_ID = re.compile(r"[1-9][0-9]*", re.ASCII)
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", re.ASCII)
UTC_SUFFIXES = ("Z", "+00:00")


def greenhouse_id(value):
    """Return a Greenhouse posting ID as an int.

    Accepts a positive int or a string of ASCII digits with no sign, no spaces
    and no leading zero. bool values and anything else raise ValueError.
    """
    if isinstance(value, bool):
        raise ValueError(f"posting ID must not be a bool: {value!r}")
    if isinstance(value, int):
        if value <= 0:
            raise ValueError(f"posting ID must be positive: {value!r}")
        return value
    if isinstance(value, str) and _GREENHOUSE_ID.fullmatch(value):
        return int(value)
    raise ValueError(f"not a Greenhouse posting ID: {value!r}")


def stored_id(value):
    """Return the string form stored in memory and notes.

    An int must be a valid Greenhouse ID and becomes its decimal string; a
    non-empty string (Greenhouse or Ashby) is kept unchanged.
    """
    if isinstance(value, bool):
        raise ValueError(f"posting ID must not be a bool: {value!r}")
    if isinstance(value, int):
        return str(greenhouse_id(value))
    if isinstance(value, str) and value:
        return value
    raise ValueError(f"not a posting ID: {value!r}")


def check_date(value):
    """Return value if it is exactly YYYY-MM-DD and a real calendar date; else ValueError."""
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise ValueError(f"date must be YYYY-MM-DD: {value!r}")
    datetime.date.fromisoformat(value)  # raises ValueError for e.g. 2026-13-01
    return value


def check_utc_timestamp(value):
    """Return the parsed datetime for an ISO 8601 timestamp ending in "Z" or "+00:00".

    Raises ValueError with the reason otherwise.
    """
    if not isinstance(value, str):
        raise ValueError(f"timestamp must be a string: {value!r}")
    if not value.endswith(UTC_SUFFIXES):
        raise ValueError(f"timestamp must end in 'Z' or '+00:00': {value!r}")
    if "T" not in value:
        raise ValueError(f"timestamp must include a time: {value!r}")
    try:
        parsed = datetime.datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(f"timestamp is not ISO 8601: {value!r}") from None
    if parsed.utcoffset() != datetime.timedelta(0):
        raise ValueError(f"timestamp is not UTC: {value!r}")
    return parsed


def to_written_timestamp(value):
    """Return an accepted timestamp in the form the agent writes (ending in "+00:00")."""
    return check_utc_timestamp(value).isoformat()


def utc_now():
    """The current time as the agent writes it, ending in "+00:00"."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
