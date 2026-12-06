"""Step 3 (PLAN.md): versioned memory built from Step 2's liveness results.

memory.json schema
------------------
{
  "version":     int, 1 on the first write, +1 on every later write
  "written_at":  ISO-8601 UTC timestamp of this write
  "run_label":   "run_1", "run_2", ...
  "postings":    [ {id, board, title, status, checked_at, source}, ... ]
                 status is one of live / gone / error / unchecked
                 source = {file, run_label, run_started_at, checked_at}
  "provenance":  {field name: where that field's value came from}
}

Stale-write rule (PLAN.md Section 4, stale_write_rejected)
---------------------------------------------------------
A writer must say which version it expects to replace:
  - no memory.json yet       -> expected_version must be None; writes version 1
  - memory.json at version N -> expected_version must be N;    writes version N + 1
Anything else raises StaleWriteError and leaves memory.json untouched. That includes
a writer passing None when a file already exists, so nobody can overwrite memory
without first reading its version.

The check and the write happen while holding an exclusive lock on memory.json.lock,
so two writers that both read version N cannot both write N + 1. The new file is
written to a temporary name and renamed into place, so a crash never leaves a
half-written memory.json.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MEMORY = REPO / "output" / "memory.json"
DEFAULT_SOURCE_FILE = "output/liveness_results.json"

STATUSES = ("live", "gone", "error", "unchecked")
RUN_LABEL = re.compile(r"^run_[1-9][0-9]*$")
POSTING_FIELDS = ("id", "board", "title", "status", "checked_at", "source")

PROVENANCE = {
    "version": "memory.write_memory: 1 if no memory.json existed, else the version on disk + 1",
    "written_at": "memory.write_memory: UTC clock at the time of this write",
    "run_label": "caller argument to memory.write_memory",
    "postings[].id": "liveness_results.json results[].id (from eng_job_3 filter_results.json via js4.load_postings)",
    "postings[].board": "liveness_results.json results[].board (company / ATS board name)",
    "postings[].title": "liveness_results.json results[].title (from eng_job_3 filter_results.json)",
    "postings[].status": "liveness_results.json results[].status (js4.liveness HTTP check)",
    "postings[].checked_at": "liveness_results.json results[].checked_at (time of the deciding HTTP attempt; null if never checked)",
    "postings[].source": "memory.write_memory: source file, run_label, liveness run started_at, checked_at",
}


class MemoryStoreError(Exception):
    """Base class for memory problems."""


class StaleWriteError(MemoryStoreError):
    def __init__(self, expected_version: int | None, actual_version: int | None, path: Path):
        self.expected_version = expected_version
        self.actual_version = actual_version
        self.path = Path(path)
        super().__init__(
            f"stale_write_rejected: expected version {expected_version}, "
            f"but {self.path} is at version {actual_version}; nothing was written")


class MemoryFormatError(MemoryStoreError):
    """memory.json or the liveness input is not in the expected shape."""


# ---------- reading ----------

def read_memory(path: Path = MEMORY) -> dict:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise MemoryFormatError(f"{path} is unreadable: {exc}")
    _validate_memory(data, path)
    return data


def _validate_memory(data, path) -> None:
    if not isinstance(data, dict):
        raise MemoryFormatError(f"{path}: memory must be a JSON object")
    v = data.get("version")
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise MemoryFormatError(f"{path}: version must be an integer >= 1, got {v!r}")
    if not isinstance(data.get("postings"), list):
        raise MemoryFormatError(f"{path}: postings must be a list")
    for i, p in enumerate(data["postings"]):
        if not isinstance(p, dict) or any(f not in p for f in POSTING_FIELDS):
            raise MemoryFormatError(f"{path}: postings[{i}] lacks one of {POSTING_FIELDS}")


def _version_on_disk(path: Path) -> int | None:
    try:
        return read_memory(path)["version"]
    except FileNotFoundError:
        return None


# ---------- writing ----------

def _postings_from(liveness_results: dict, run_label: str, source_file: str) -> list[dict]:
    if not isinstance(liveness_results, dict) or not isinstance(liveness_results.get("results"), list):
        raise MemoryFormatError("liveness_results must be the object js4.liveness writes, with a results list")
    run_started_at = (liveness_results.get("run") or {}).get("started_at")
    seen = set()
    postings = []
    for i, r in enumerate(liveness_results["results"]):
        if not isinstance(r, dict) or any(f not in r for f in ("id", "board", "title", "status", "checked_at")):
            raise MemoryFormatError(f"results[{i}] lacks id, board, title, status or checked_at")
        if r["status"] not in STATUSES:
            raise MemoryFormatError(f"results[{i}] has unknown status {r['status']!r}")
        key = (str(r["board"]), str(r["id"]))
        if key in seen:
            raise MemoryFormatError(f"results[{i}]: {key[0]} id {key[1]} appears more than once")
        seen.add(key)
        postings.append({
            "id": str(r["id"]),
            "board": str(r["board"]),
            "title": r["title"],
            "status": r["status"],
            "checked_at": r["checked_at"],
            "source": {
                "file": source_file,
                "run_label": run_label,
                "run_started_at": run_started_at,
                "checked_at": r["checked_at"],
            },
        })
    return postings


@contextmanager
def _locked(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(path.name + ".lock")
    with open(lock, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_memory(liveness_results: dict, run_label: str, output_path: Path = MEMORY,
                 expected_version: int | None = None, *, source_file: str = DEFAULT_SOURCE_FILE,
                 now=_utc_now) -> dict:
    """Write a new memory version. Returns the memory that was written."""
    if not isinstance(run_label, str) or not RUN_LABEL.match(run_label):
        raise ValueError(f"run_label must look like run_1, run_2, ...; got {run_label!r}")
    if expected_version is not None and (isinstance(expected_version, bool)
                                         or not isinstance(expected_version, int) or expected_version < 1):
        raise ValueError(f"expected_version must be None or an integer >= 1; got {expected_version!r}")

    # Build everything before touching the disk, so bad input never changes memory.json.
    postings = _postings_from(liveness_results, run_label, source_file)
    output_path = Path(output_path)

    with _locked(output_path):
        actual = _version_on_disk(output_path)
        if actual != expected_version:
            raise StaleWriteError(expected_version, actual, output_path)
        memory = {
            "version": 1 if actual is None else actual + 1,
            "written_at": now(),
            "run_label": run_label,
            "postings": postings,
            "provenance": dict(PROVENANCE),
        }
        tmp = output_path.with_name(output_path.name + ".tmp")
        tmp.write_text(json.dumps(memory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, output_path)
    return memory


# ---------- diffing ----------

def _index(memory: dict) -> dict[tuple[str, str], dict]:
    return {(p["board"], p["id"]): p for p in memory["postings"]}


def _brief(p: dict, old_status: str | None = None) -> dict:
    out = {"board": p["board"], "id": p["id"], "title": p["title"], "status": p["status"]}
    if old_status is not None:
        out["old_status"] = old_status
    return out


def diff_memory(old_memory: dict, new_memory: dict) -> dict:
    """Compare two memories, matching postings by (board, id).

    newly_live:       old status gone / error / unchecked, new status live
    newly_gone:       old status live, new status gone / error
    unchanged:        same status in both
    other_changes:    any other status change (for example live -> unchecked, gone -> error),
                      kept so that no change is silently dropped
    new_postings:     in new only
    removed_postings: in old only
    """
    old, new = _index(old_memory), _index(new_memory)
    result = {k: [] for k in ("newly_live", "newly_gone", "unchanged", "other_changes",
                              "new_postings", "removed_postings")}
    for key, n in new.items():
        o = old.get(key)
        if o is None:
            result["new_postings"].append(_brief(n))
        elif o["status"] == n["status"]:
            result["unchanged"].append(_brief(n))
        elif n["status"] == "live":
            result["newly_live"].append(_brief(n, o["status"]))
        elif o["status"] == "live" and n["status"] in ("gone", "error"):
            result["newly_gone"].append(_brief(n, o["status"]))
        else:
            result["other_changes"].append(_brief(n, o["status"]))
    for key, o in old.items():
        if key not in new:
            result["removed_postings"].append(_brief(o))
    result["from_version"] = old_memory.get("version")
    result["to_version"] = new_memory.get("version")
    return result
