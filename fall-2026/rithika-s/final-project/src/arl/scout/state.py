"""Versioned run state in runs/<run_id>/state.json (contract section 11).

Optimistic concurrency: a writer must hand back the version it read. If the file has
moved on since then, the write is rejected with StaleVersionError instead of silently
overwriting someone else's update.
"""

from __future__ import annotations

import dataclasses
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class StaleVersionError(RuntimeError):
    """The state being written was read at an older version than the file's."""


@dataclass(frozen=True)
class LedgerEntry:
    """One piece of evidence: which passage, found by which retriever, at what rank, for
    which query."""

    pid: str
    retriever: str
    rank: int
    query: str


@dataclass(frozen=True)
class ScoutState:
    """Everything persisted between steps."""

    version: int = 0
    ledger: list[LedgerEntry] = field(default_factory=list)
    counters: dict[str, int] = field(default_factory=dict)


class StateStore:
    """Read and write one state.json with version checks."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def _load(self) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        return json.loads(self.path.read_text())

    def read(self) -> ScoutState:
        """The current state (version 0 and empty if the file does not exist yet)."""
        raw = self._load()
        if raw is None:
            return ScoutState()
        return ScoutState(
            version=int(raw["version"]),
            ledger=[LedgerEntry(**e) for e in raw.get("ledger", [])],
            counters=dict(raw.get("counters", {})),
        )

    def write(self, state: ScoutState) -> ScoutState:
        """Write `state` if its version matches the file; return it with version + 1."""
        raw = self._load()
        current = 0 if raw is None else int(raw["version"])
        if state.version != current:
            raise StaleVersionError(
                f"state version {state.version} is stale; file is at version {current}"
            )
        new = dataclasses.replace(state, version=current + 1)
        payload = {
            "version": new.version,
            "ledger": [dataclasses.asdict(e) for e in new.ledger],
            "counters": dict(new.counters),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2) + "\n")
        os.replace(tmp, self.path)  # atomic on one filesystem
        return new
