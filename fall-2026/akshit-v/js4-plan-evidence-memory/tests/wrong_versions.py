"""Plausible-but-wrong versions the tests must catch. Never used by the agent."""
import json
import os
import tempfile

from agent4 import store


def naive_check_then_write(path, data: dict, based_on: int, who: str, between=None) -> dict:
    """PLAN.md v1's S8 as written (review criticism C1): check the version, then write. No lock.

    `between` runs after the check and before the write, which is exactly where another writer can slip in.
    """
    on_disk = store.read(path)["version"]
    if on_disk != based_on:
        raise store.StaleWrite(path, based_on, on_disk)
    if between:
        between()
    doc = {"version": based_on + 1, "based_on": based_on, "written_by": who, "written_at": store.now(), "data": data}
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    os.replace(tmp, path)
    return {"version": doc["version"]}


def trust_the_summary(summary: dict, truth: dict) -> list:
    """Publishes whatever the summary says: no recount (the "42 in the trace, 99 in the claim" case)."""
    return []
