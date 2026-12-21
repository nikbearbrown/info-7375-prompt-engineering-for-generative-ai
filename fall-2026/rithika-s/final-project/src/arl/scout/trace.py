"""Append-only JSONL trace of a Scout run (contract section 5)."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

TRACE_FIELDS = (
    "step",
    "decision",
    "tool",
    "args",
    "result_pids",
    "policy_verdict",
    "budget_left",
    "note",
)


def to_jsonable(value: Any) -> Any:
    """Make dataclasses, enums, paths and datetimes safe for json.dumps."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: to_jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list | tuple | set):
        return [to_jsonable(v) for v in value]
    return value


class TraceWriter:
    """Appends one JSON object per line; never truncates or rewrites earlier lines."""

    def __init__(self, path: Path, on_append: Callable[[dict[str, Any]], None] | None = None):
        self.path = Path(path)
        self.on_append = on_append

    def append(self, line: dict[str, Any]) -> None:
        """Validate that every contract field is present, then append the line."""
        missing = [f for f in TRACE_FIELDS if f not in line]
        if missing:
            raise ValueError(f"trace line missing fields: {missing}")
        record = to_jsonable(line)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        if self.on_append is not None:
            self.on_append(record)
