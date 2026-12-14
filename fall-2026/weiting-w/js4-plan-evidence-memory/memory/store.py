"""Versioned memory: append-only, source-labelled, and age-aware.

PLAN.md section 10. Three things this store does that a dictionary does not:

1. **Every fact carries a source label from a closed list.** There is no
   default. `measured` and `stated-by-source` are different labels because
   "the posting says the role is remote" and "the role is remote" are
   different claims -- JS3's evidence rule E2, carried into storage.

2. **A stale write is rejected.** Every write names the version it believes is
   current. If that is not the head, nothing is appended, the head does not
   move, and the caller gets the current version back. Last-write-wins is not
   available and there is no flag for it.

3. **`observed_at` and `written_at` are separate fields, and there is no
   accessor that returns a bare value.** `current()` returns a `Fact` only if
   the observation is young enough; otherwise it returns `Stale`, and the
   caller has to look at it. PLAN.md section 10.4: a fact written a minute ago
   can be about a world 25 days old, and in this run every measured fact is.
"""

from __future__ import annotations

import datetime
import json
from dataclasses import asdict, dataclass

SOURCE_LABELS = (
    "measured",           # read out of the saved capture bytes
    "derived",            # computed by code in this repository
    "replayed",           # read out of a committed record of a run that is
                          # no longer runnable (PLAN.md 2.2)
    "stated-by-source",   # the posting's own claim about itself
    "stated-by-me",       # a number I chose, with the section that justifies it
    "claude-said",        # a model response, with the date I got it
)


class StaleWrite(Exception):
    """PLAN.md section 10.3. Carries the version the caller should have used."""

    def __init__(self, expected: int, current: int):
        super().__init__(
            f"stale write rejected: caller believed the head was {expected}, "
            f"it is {current}. Nothing was appended."
        )
        self.expected = expected
        self.current = current


class BadFact(ValueError):
    pass


@dataclass(frozen=True)
class Fact:
    key: str
    value: object
    source: str
    observed_at: str          # when the world this describes was observed
    written_at: str           # when I wrote it down
    version: int
    run: str
    max_age_days: int | None = None
    note: str = ""

    def age_days(self, as_of: str) -> int:
        a = datetime.date.fromisoformat(as_of[:10])
        b = datetime.date.fromisoformat(self.observed_at[:10])
        return (a - b).days


@dataclass(frozen=True)
class Stale:
    """What `current()` returns when the observation is too old to use."""

    fact: Fact
    age_days: int
    max_age_days: int

    def __str__(self) -> str:
        return (f"STALE: {self.fact.key} was observed {self.age_days} days ago; "
                f"its max_age_days is {self.max_age_days}. Its value is "
                f"{self.fact.value!r} and that value is not current.")


# datetime.UTC is 3.11+; timezone.utc works everywhere this has to run.
_UTC = datetime.timezone.utc


def today() -> str:
    return datetime.datetime.now(_UTC).strftime("%Y-%m-%d")


def now() -> str:
    return datetime.datetime.now(_UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    """An append-only log of facts, plus a head version.

    Reads and writes go through a Caps so the permission table in
    plan/plan.json covers the store as it covers everything else.
    """

    def __init__(self, caps, facts: str = "memory/facts.jsonl",
                 head: str = "memory/head.json", run: str = "unnamed"):
        self.caps = caps
        self.facts_rel = facts
        self.head_rel = head
        self.run = run

    # -- reading ----------------------------------------------------------

    def head(self) -> int:
        if not self.caps.exists(self.head_rel):
            return 0
        return int(self.caps.read_json(self.head_rel)["version"])

    def all(self) -> list[Fact]:
        if not self.caps.exists(self.facts_rel):
            return []
        out = []
        for line in self.caps.read_text(self.facts_rel).splitlines():
            if line.strip():
                out.append(Fact(**json.loads(line)))
        return out

    def line_count(self) -> int:
        return len(self.all())

    def latest(self, upto: int | None = None) -> dict[str, Fact]:
        """The newest fact for each key, optionally as of a version."""
        out: dict[str, Fact] = {}
        for f in self.all():
            if upto is not None and f.version > upto:
                continue
            prev = out.get(f.key)
            if prev is None or f.version >= prev.version:
                out[f.key] = f
        return out

    def current(self, key: str, as_of: str | None = None) -> Fact | Stale | None:
        """A fact, or `Stale`, or None. Never a bare value. PLAN.md 10.4."""
        as_of = as_of or today()
        f = self.latest().get(key)
        if f is None:
            return None
        if f.max_age_days is None:
            return f
        age = f.age_days(as_of)
        if age > f.max_age_days:
            return Stale(f, age, f.max_age_days)
        return f

    # -- writing ----------------------------------------------------------

    def write(self, facts: list[dict], expected_version: int) -> int:
        """Append a batch of facts, or reject the whole batch.

        Returns the new head. Raises StaleWrite without touching anything if
        `expected_version` is not the current head -- including when it is
        ahead, which is a different mistake with the same answer.
        """
        current = self.head()
        if expected_version != current:
            raise StaleWrite(expected_version, current)

        version = current + 1
        stamp = now()
        rows = []
        for raw in facts:
            f = self._validate(raw, version, stamp)
            rows.append(json.dumps(asdict(f), default=str, sort_keys=True))

        # Append first, then move the head. If the process dies between the
        # two, the log has facts at a version the head does not admit, and
        # `latest(upto=head)` will ignore them -- which is the safe direction.
        self.caps.append_text(self.facts_rel, "".join(r + "\n" for r in rows))
        self.caps.write_json(self.head_rel, {
            "version": version,
            "written_at": stamp,
            "run": self.run,
            "facts_in_this_version": len(rows),
        })
        return version

    def _validate(self, raw: dict, version: int, stamp: str) -> Fact:
        for required in ("key", "source", "observed_at"):
            if not raw.get(required):
                raise BadFact(
                    f"a fact needs {required}; got {raw!r}. PLAN.md section "
                    f"10.2: source has no default."
                )
        if raw["source"] not in SOURCE_LABELS:
            raise BadFact(
                f"source {raw['source']!r} is not in the closed list "
                f"{list(SOURCE_LABELS)}"
            )
        if "value" not in raw:
            raise BadFact(f"a fact needs a value (None is a value): {raw!r}")
        return Fact(
            key=raw["key"],
            value=raw["value"],
            source=raw["source"],
            observed_at=raw["observed_at"],
            written_at=stamp,
            version=version,
            run=raw.get("run", self.run),
            max_age_days=raw.get("max_age_days"),
            note=raw.get("note", ""),
        )
