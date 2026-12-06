"""The shared notes both watchers write (PLAN.md §4 notes key, §7 P2/P4/P5).

body = {"entries": {"<board>|<posting>|<field>|<observed_at>": entry}, "conflicts": [...]}
entry = {"board", "posting", "field", "observed_at", "value", "watcher", "run", "kind", "data": {"quote": str}}

Posting text enters the notes ONLY as `data.quote`: a JSON string, at most 300 characters, never a key,
never a field name, never concatenated into anything that is executed or sent as an instruction.
The only reader that passes notes to a model (summary narration) never passes `data` at all.
"""
from __future__ import annotations

import copy

QUOTE_MAX = 300


def empty() -> dict:
    return {"entries": {}, "conflicts": []}


def entry(board, posting, field, observed_at, value, watcher, run, kind, quote: str | None = None) -> dict:
    if not isinstance(value, (str, int, float, bool, type(None))):
        raise TypeError("note values are scalars; posting text goes in data.quote")
    q = (quote or "")
    if not isinstance(q, str):
        raise TypeError("quote must be a string")
    return {"board": board, "posting": str(posting), "field": field, "observed_at": observed_at,
            "value": value, "watcher": watcher, "run": run, "kind": kind,
            "data": {"quote": q[:QUOTE_MAX], "quote_truncated": len(q) > QUOTE_MAX}}


def note_key(e: dict) -> str:
    """The watcher is provenance, not part of the key (review C11)."""
    return "|".join([e["board"], e["posting"], e["field"], e["observed_at"]])


def apply(notes: dict, new_entries: list[dict]) -> tuple[dict, dict]:
    """-> (new notes, counts). Same key + same value = no-op (P4). Same key + different value = both kept, as a conflict."""
    out = copy.deepcopy(notes)
    counts = {"added": 0, "duplicate_noop": 0, "conflict": 0}
    for e in new_entries:
        k = note_key(e)
        old = out["entries"].get(k)
        if old is None:
            out["entries"][k] = e
            counts["added"] += 1
        elif old["value"] == e["value"]:
            counts["duplicate_noop"] += 1
        else:
            out["conflicts"].append({"key": k, "kept": old, "also": e})
            counts["conflict"] += 1
    return out, counts
