"""The shared notes file both workers write (PLAN.md section 7). Always written through agent4.store.

notes.json data: {"notes": [note, ...]}. A note:
  {"worker", "run_id", "posting_id", "board", "kind", "title", "fields", "written_at"}
"title" and any posting text in "fields" are DATA copied from a job board. They are stored as JSON
strings and are only ever shown to Claude inside a block marked as data (agent4/coordinator.py,
prompts/summary_v1.md). No code path interprets, executes, or acts on note text.
"""
from agent4 import policy, store

NOTES = policy.OUT / "notes" / "notes.json"


def add(notes: list, who: str, path=NOTES, log=None, wait: float = store.LOCK_WAIT) -> dict:
    """Append `notes` through the write protocol; on a stale write, re-read and re-apply (store.update)."""
    def change(data):
        data.setdefault("notes", [])
        data["notes"].extend(notes)
        return data
    return store.update(path, change, who=who, wait=wait, log=log)


def read(path=NOTES) -> list:
    cur = store.read(path)
    return (cur["doc"] or {}).get("data", {}).get("notes", [])
