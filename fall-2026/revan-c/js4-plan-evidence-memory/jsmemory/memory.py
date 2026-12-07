"""PLAN.md §8 and §11a: versioned shared memory with a compare-and-swap revision rule.

A write names the version it was computed from. Under one lock, the store compares that with the file's
current version: equal -> write a complete replacement atomically, then append one note; different ->
reject, change nothing, and return the evidence (expected/actual versions, state hashes before and after).
"""
import contextlib
import copy
import fcntl
import hashlib
import json
import os
import threading
from collections import namedtuple

from jsloop.policy import PolicyDenied

from . import notes as notes_mod
from .policy import WATCHERS

STATE_PATH = "state/js4/postings.json"
NOTES_PATH = "state/js4/notes.jsonl"
LOCK_PATH = "state/js4/.lock"
SCHEMA = "js4-postings/1"

Snapshot = namedtuple("Snapshot", "version state sha256")

_PROCESS_LOCK = threading.Lock()


class ScopeError(Exception):
    """A watcher proposed an operation on a board it does not watch."""


class Refused(Exception):
    """The one allowed recovery (S6′ → S7′) was also stale."""

    def __init__(self, attempts):
        super().__init__(f"second stale rejection after {len(attempts)} attempts")
        self.attempts = attempts


def empty_state():
    return {"schema": SCHEMA, "version": 0, "written_at": None, "written_by": None, "run_id": None,
            "records": {}}


def _encode(state):
    return (json.dumps(state, indent=1, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


class Store:
    def __init__(self, ws, *, approve_state_write, run_id, now):
        self.ws = ws
        self.approve = approve_state_write
        self.run_id = run_id
        self.now = now

    def read(self):
        path = self.ws.check_read(STATE_PATH)
        if not path.exists():
            return Snapshot(0, empty_state(), "absent")
        raw = path.read_bytes()
        state = json.loads(raw)
        return Snapshot(state["version"], state, hashlib.sha256(raw).hexdigest())

    @contextlib.contextmanager
    def _locked(self):
        lock_real = self.ws.check_write(LOCK_PATH, approve_state_write=self.approve)
        lock_real.parent.mkdir(parents=True, exist_ok=True)
        with _PROCESS_LOCK:
            fd = os.open(lock_real, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o644)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)

    def _check_scope(self, watcher, ops):
        boards = WATCHERS.get(watcher)
        if boards is None:
            raise ScopeError(f"unknown watcher {watcher!r}")
        for op in ops:
            if op.get("op") != "put":
                raise ScopeError(f"unknown operation {op.get('op')!r}")
            board, _, pid = op["key"].partition(":")
            if board not in boards:
                raise ScopeError(f"{watcher} may not write {op['key']} (watches {boards})")
            rec = op["record"]
            if rec.get("board") != board or str(rec.get("id")) != pid:
                raise ScopeError(f"record for {op['key']} names {rec.get('board')}:{rec.get('id')}")

    def commit(self, watcher, expected_version, ops, *, message):
        if not self.approve:
            raise PolicyDenied("needs-approval", "a memory write needs --approve-state-write")
        self.ws.check_write(STATE_PATH, approve_state_write=True)
        self._check_scope(watcher, ops)
        with self._locked():
            current = self.read()
            time = self.now()
            if current.version != expected_version:
                after = self.read()
                return {"outcome": "rejected_stale", "watcher": watcher, "time": time,
                        "expected_version": expected_version, "actual_version": current.version,
                        "state_sha256_before": current.sha256, "state_sha256_after": after.sha256}
            state = copy.deepcopy(current.state)
            for op in ops:
                state["records"][op["key"]] = op["record"]
            state.update(version=current.version + 1, written_at=time, written_by=watcher, run_id=self.run_id)
            data = _encode(state)
            self.ws.replace(STATE_PATH, data, approve_state_write=True)
            note = {"run_id": self.run_id, "watcher": watcher, "state_version": state["version"],
                    "board_ids": sorted({op["key"] for op in ops}), "message": message}
            self.ws.append(NOTES_PATH, notes_mod.encode_note(note), approve_state_write=True)
            return {"outcome": "accepted", "watcher": watcher, "time": time,
                    "expected_version": expected_version, "version": state["version"],
                    "state_sha256_before": current.sha256, "state_sha256_after": hashlib.sha256(data).hexdigest(),
                    "operations": len(ops)}


def _hook(hooks, name, *args):
    fn = (hooks or {}).get(name)
    if fn:
        fn(*args)


def propose_and_commit(store, watcher, build_ops, *, message, first_snapshot=None, hooks=None):
    """S6 → S7, and on one stale rejection S6′ → S7′ with a fresh read and recomputed operations.

    `build_ops(snapshot)` must compute the operations from the snapshot it is given; it is called again
    for S6′. A second stale rejection raises Refused. Nothing is ever resubmitted unchanged.
    """
    attempts = []
    for attempt in (1, 2):
        snap = first_snapshot if (attempt == 1 and first_snapshot is not None) else store.read()
        _hook(hooks, "after_read", watcher, snap)
        ops = build_ops(snap)
        _hook(hooks, "before_commit", watcher, attempt)
        result = store.commit(watcher, snap.version, ops, message=message)
        result["attempt"] = attempt
        attempts.append(result)
        _hook(hooks, "after_commit", watcher, result)
        if result["outcome"] == "accepted":
            return {"attempts": attempts, "final": result}
    raise Refused(attempts)
