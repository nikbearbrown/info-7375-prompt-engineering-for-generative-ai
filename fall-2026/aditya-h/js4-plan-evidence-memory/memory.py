"""Shared, versioned memory (PLAN.md v2 §1, §4, §6): postings + notes in ONE file, written only by
compare-and-swap on `version`. A stale write is rejected; the caller re-reads and merges its own boards."""
import fcntl
import json
import os
import pathlib
import re

KEY = re.compile(r"^(greenhouse|ashby|lever)/[a-z0-9-]+:.+$")


class StaleWrite(Exception):
    def __init__(self, expected, found):
        super().__init__(f"stale write: expected version {expected}, file is at {found}")
        self.expected, self.found = expected, found


def load(path):
    path = pathlib.Path(path)
    if not path.exists():
        return None
    s = json.loads(path.read_text())
    if not isinstance(s.get("version"), int) or s["version"] < 1 or not isinstance(s.get("postings"), dict):
        raise ValueError(f"memory {path} is malformed")
    return s


def _validate(state):
    bad = [k for k in state["postings"] if not KEY.match(k)]
    if bad:
        raise ValueError(f"posting keys must be '<ats>/<slug>:<id>' strings: {bad[:3]}")


def _atomic(path, state):
    tmp = pathlib.Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(state, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def write_cas(path, state, expected_version):
    """Write `state` as version expected_version+1 iff the file is still at expected_version (0 = no file)."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _validate(state)
    with open(str(path) + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # makes read-compare-write one step between threads and processes
        cur = load(path)
        found = cur["version"] if cur else 0
        if found != expected_version:
            raise StaleWrite(expected_version, found)
        new = {**state, "version": expected_version + 1}
        _atomic(path, new)
        return new


def write_naive(path, state):
    """The UNSAFE write the premortem predicts will lose updates: no version check (demo/tests only)."""
    _validate(state)
    _atomic(pathlib.Path(path), {**state, "version": state.get("version", 0) + 1})


def apply(base, changes):
    """Overlay one worker's changes (its own boards' posting records + its notes) onto a memory snapshot."""
    postings = dict(base["postings"])
    postings.update(changes["postings"])
    return {**base, "postings": postings, "notes": list(base.get("notes", [])) + list(changes["notes"])}


def commit(path, base, changes, attempts=2, log=None):
    """S8W: CAS write expecting base's version; on StaleWrite re-read, re-apply ONLY this worker's changes
    onto the newer version, and try once more (a different action, not an identical retry)."""
    expected = base["version"]
    snapshot = base
    events = []
    for i in range(attempts):
        try:
            new = write_cas(path, apply(snapshot, changes), expected)
            events.append({"attempt": i + 1, "expected": expected, "result": "accepted", "version": new["version"]})
            outcome = "accepted" if i == 0 else "merged-after-stale"
            return {"outcome": outcome, "version": new["version"], "events": events}
        except StaleWrite as e:
            events.append({"attempt": i + 1, "expected": e.expected, "result": "stale-rejected", "found": e.found})
            if log:
                log(events[-1])
            snapshot = load(path)
            expected = snapshot["version"]
    return {"outcome": "conflict", "version": None, "events": events}


def note(worker, run, posting_id, excerpt, kind="flag"):
    """A notes entry. Posting text is stored only as a JSON string value, labeled as data."""
    return {"worker": worker, "run": run, "posting_id": posting_id, "kind": kind,
            "excerpt": str(excerpt), "excerpt_is": "data"}
