"""UTC clock. Live runs use the system clock; seeded tests use a FixedClock (APPROVAL.md §1:
"Offline tests will use a controllable clock"). A FixedClock is marked synthetic, and live
packets refuse a synthetic clock."""

import re
from datetime import datetime, timedelta, timezone

_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z")


def parse_utc(value) -> datetime:
    """A strict UTC timestamp 'YYYY-MM-DDTHH:MM:SS[.ffffff]Z'. Anything else raises ValueError."""
    if not isinstance(value, str) or _UTC.fullmatch(value) is None:
        raise ValueError(f"not a UTC timestamp ending in Z: {value!r}")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def format_utc(moment: datetime) -> str:
    if moment.tzinfo is None:
        raise ValueError("naive datetime")
    return moment.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


class SystemClock:
    synthetic = False

    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class FixedClock:
    synthetic = True

    def __init__(self, at):
        self._now = parse_utc(at) if isinstance(at, str) else at
        if self._now.tzinfo is None:
            raise ValueError("FixedClock needs an aware UTC time")

    def now(self) -> datetime:
        return self._now

    def set(self, at) -> None:
        self._now = parse_utc(at) if isinstance(at, str) else at

    def advance(self, **kwargs) -> None:
        self._now = self._now + timedelta(**kwargs)
