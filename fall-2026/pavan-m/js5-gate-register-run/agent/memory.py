"""JS4 seen-postings memory with a revision rule (PLAN.md section 4).

State shape (one file per board, out/memory/<system>_<board>.json):

    {"version": int,
     "board": "<system>:<board>",
     "postings": {"<id>": {"status": "live" | "gone",
                           "first_seen_run": str,
                           "last_seen_run": str,
                           "source": {...provenance...}}}}

IDs are always strings, so the JS2 int-versus-string defect cannot recur.
observe() is pure: it never mutates the state it is given.
write_state() takes a lock on a sidecar <file>.lock, re-reads the version on disk, refuses
a stale write (StaleWrite), writes a temp file and os.replace()s it, all while holding the lock.

`root`: the pipeline always passes the project root, so every write goes through
policy.check_write (writes only under <root>/out). root=None skips the policy check; that
exists only so the pre-written tests can use pytest's tmp_path, which is outside out/.
"""

import copy
import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from agent.policy import check_write

MIGRATION_LABEL = "migrated from JS3 state (Nov 25), run unknown"
MAX_DROP_FRACTION = 0.5  # PLAN.md 4: refuse if the count drops by more than 50%


class SuspiciousBoard(Exception):
    """The board response looks wrong (empty, or a sudden drop); memory must not change."""


class StaleWrite(Exception):
    """The state on disk is not the version this writer started from."""


def _sid(value) -> str:
    return str(value)


def _strip_board_prefix(pid: str, board: str) -> str:
    # JS3 seen_ids are composite "<system>:<board>:<id>"; JS4 memory keys are the bare id.
    prefix = board + ":"
    return pid[len(prefix):] if pid.startswith(prefix) else pid


def migrate(old_state, board, label=MIGRATION_LABEL):
    """Convert a JS3 {"seen_ids": [...]} state into version-1 JS4 memory.

    Every migrated id is marked live with the given provenance label. Migration alone does
    not prove a posting is still live: the next observe() against a trusted board response
    decides that."""
    ids = old_state.get("seen_ids") if isinstance(old_state, dict) else None
    if not isinstance(ids, list):
        raise ValueError(f"{board}: JS3 state has no seen_ids list")
    postings = {}
    for raw in ids:
        pid = _strip_board_prefix(_sid(raw), board)
        postings[pid] = {
            "status": "live",
            "first_seen_run": "unknown (migrated)",
            "last_seen_run": "unknown (migrated)",
            "source": {"board": board, "run": None, "raw_file": None, "label": label},
        }
    return {"version": 1, "board": board, "postings": postings}


def live_ids(state):
    return {pid for pid, p in state["postings"].items() if p["status"] == "live"}


def observe(state, board, run_id, raw_file, today_ids, label=None):
    """Compare a trusted board response with memory. Returns (proposed_state, diff).

    diff = {"new", "gone", "still"} as sets of string ids. Raises SuspiciousBoard (and
    proposes nothing) when the board is empty while memory has live postings, or when the
    count drops by more than half. The input state is never mutated."""
    today = {_sid(i) for i in today_ids}
    before = live_ids(state)

    if before and not today:
        raise SuspiciousBoard(f"{board}: board returned 0 postings while memory has {len(before)} live")
    if before and len(today) < len(before) * (1 - MAX_DROP_FRACTION):
        raise SuspiciousBoard(
            f"{board}: count dropped from {len(before)} live to {len(today)} (more than 50%)")

    diff = {"new": today - before, "gone": before - today, "still": today & before}
    proposed = copy.deepcopy(state)
    postings = proposed["postings"]
    source = {"board": board, "run": run_id, "raw_file": raw_file}
    if label:
        source["label"] = label

    for pid in today:
        rec = postings.get(pid)
        if rec is None:
            postings[pid] = {"status": "live", "first_seen_run": run_id, "last_seen_run": run_id,
                             "source": dict(source)}
        else:
            # Seen again (or reappeared after being gone): live, re-sourced to today's response.
            rec["status"] = "live"
            rec["last_seen_run"] = run_id
            if "previous_source" not in rec and rec["source"].get("label") == MIGRATION_LABEL:
                rec["previous_source"] = rec["source"]
            rec["source"] = dict(source)
    for pid in diff["gone"]:
        rec = postings[pid]
        rec["status"] = "gone"
        # last_seen_run and source stay as they were: they say where it was last seen.
        rec["gone_since_run"] = run_id
        rec["gone_evidence"] = {"absent_from": raw_file, "run": run_id}
    return proposed, diff


# ---------- reading and writing ----------

def _checked(path, root) -> Path:
    return check_write(path, root) if root is not None else Path(path)


@contextmanager
def file_lock(path, root=None):
    """Exclusive flock on the sidecar <path>.lock, held for the whole with-block."""
    lock_path = _checked(Path(str(path) + ".lock"), root)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def read_state(path):
    """The state on disk, or None if the file does not exist."""
    p = Path(path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def disk_version(path) -> int:
    s = read_state(path)
    return 0 if s is None else int(s["version"])


def atomic_replace(path, text, root=None) -> Path:
    """Temp file in the same folder + fsync + os.replace. Caller must hold the lock."""
    target = _checked(path, root)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=target.name + ".", suffix=".tmp")
    try:
        _checked(tmp, root)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, target)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return target


def write_state(path, proposed, expected_version, root=None) -> int:
    """Write proposed state as version expected_version + 1, or raise StaleWrite.

    A missing file counts as version 0. Returns the new version."""
    _checked(path, root)
    with file_lock(path, root):
        current = disk_version(path)
        if current != expected_version:
            raise StaleWrite(f"{path}: expected version {expected_version}, found {current} on disk")
        new = dict(proposed)
        new["version"] = expected_version + 1
        atomic_replace(path, json.dumps(new, indent=1, sort_keys=True) + "\n", root)
    return expected_version + 1
