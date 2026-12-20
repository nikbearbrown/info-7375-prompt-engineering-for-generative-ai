# Adapted by Claude Code (Opus 5.5) on 2026-12-17 from JS4 agent/memory.py (branch js4-plan-evidence-memory-swathi-e,
# commit 07bf7f9a; see PROVENANCE.md) to packet/PLAN.md sections 3 and 8.8, packet/ACTION-SURFACE.md section 2
# and tests/test_state.py (commit 53609c5d).
"""Versioned run state with compare-and-swap and append-only history (pause and resume, PLAN.md section 3).

Reused from JS4: the exclusive file lock, atomic replace through a temporary file in the same folder, fsync'd
append-only history and rejection logs, and compare-and-swap on the version number. Replaced: the posting and
board schema (js4-memory/1) and prepare_proposal, by the run-state schema below.
"""

import contextlib
import copy
import fcntl
import hashlib
import json
import os
import pathlib
import tempfile

from agent.formats import utc_now

SCHEMA = "final-project-run-state/1"
STATUSES = ("running", "paused", "stopped")
UPDATABLE = ("status", "processed", "usage", "stop_reason")
_STATE_KEYS = {"schema", "version", "run_id", "mode", "inputs_sha256", "dataset_sha256", "status", "processed",
               "usage", "stop_reason"}


class StateError(Exception):
    """Base class for run-state integrity failures."""


class SchemaError(StateError):
    """The state (or a proposed update) does not match the schema."""


class UninitializedError(StateError):
    """The run state has not been initialized."""


class StaleWriteError(StateError):
    """The expected version differs from the current one.

    `record` holds {"expected_version", "actual_version", "run_id", "timestamp"}.
    """

    def __init__(self, record):
        super().__init__(f"stale write rejected: expected version {record['expected_version']}, "
                         f"actual version {record['actual_version']}")
        self.record = record


def _check_schema(state):
    if not isinstance(state, dict) or set(state) != _STATE_KEYS or state["schema"] != SCHEMA:
        raise SchemaError(f"state does not match the {SCHEMA} schema")
    version = state["version"]
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise SchemaError("state version must be an integer >= 1")
    for key in ("run_id", "mode", "inputs_sha256", "dataset_sha256"):
        if not isinstance(state[key], str) or not state[key]:
            raise SchemaError(f"state {key} must be a non-empty string")
    if state["status"] not in STATUSES:
        raise SchemaError(f"state status must be one of {STATUSES}, not {state['status']!r}")
    if not isinstance(state["processed"], list) or not all(isinstance(i, str) for i in state["processed"]):
        raise SchemaError("state processed must be a list of input IDs")
    if state["usage"] is not None and not isinstance(state["usage"], dict):
        raise SchemaError("state usage must be an object")
    if state["stop_reason"] is not None and not isinstance(state["stop_reason"], str):
        raise SchemaError("state stop_reason must be a string or null")


def _append_line(path, record):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


class RunState:
    """State under run_dir/state/: run-state.json (current), history.jsonl and rejections.jsonl (append-only)."""

    def __init__(self, run_dir):
        self.state_dir = pathlib.Path(run_dir) / "state"
        self.state_path = self.state_dir / "run-state.json"
        self.history_path = self.state_dir / "history.jsonl"
        self.rejections_path = self.state_dir / "rejections.jsonl"
        self.lock_path = self.state_dir / ".lock"

    @contextlib.contextmanager
    def _lock(self):
        with open(self.lock_path, "a") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _read_unlocked(self):
        if not self.state_path.exists():
            raise UninitializedError("run state has not been initialized")
        data = self.state_path.read_bytes()
        try:
            state = json.loads(data)
        except ValueError:
            raise SchemaError("state file is not JSON") from None
        _check_schema(state)
        return {"version": state["version"], "sha256": hashlib.sha256(data).hexdigest(), "state": state}

    def _write_unlocked(self, state):
        """Replace the state file atomically (temporary file inside state_dir, then rename)."""
        data = (json.dumps(state, sort_keys=True, indent=2) + "\n").encode("utf-8")
        fd, tmp = tempfile.mkstemp(dir=self.state_dir, prefix=".state-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.state_path)
        except BaseException:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
            raise
        return hashlib.sha256(data).hexdigest()

    def initialize(self, run_id, mode, inputs_sha256, dataset_sha256):
        """Write the first state version (version 1, status "running"); returns read()."""
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with self._lock():
            if self.state_path.exists():
                raise StateError("run state is already initialized")
            state = {"schema": SCHEMA, "version": 1, "run_id": run_id, "mode": mode,
                     "inputs_sha256": inputs_sha256, "dataset_sha256": dataset_sha256, "status": "running",
                     "processed": [], "usage": None, "stop_reason": None}
            _check_schema(state)
            digest = self._write_unlocked(state)
            _append_line(self.history_path, {"version": 1, "sha256": digest, "run_id": run_id,
                                             "expected_version": None, "timestamp": utc_now()})
            return self._read_unlocked()

    def read(self):
        """Return {"version", "sha256", "state"}; raises SchemaError or UninitializedError."""
        if not self.state_path.exists():
            raise UninitializedError("run state has not been initialized")
        with self._lock():
            return self._read_unlocked()

    def commit(self, expected_version, updates):
        """Under an exclusive lock, compare expected_version and apply updates to UPDATABLE fields only.

        Success returns {"version", "sha256"} with the version increased by 1 and a history entry appended.
        A stale version appends one line to rejections_path, raises StaleWriteError and leaves the state file
        and history unchanged. Any other field, or an invalid value, raises SchemaError and writes nothing.
        """
        if not isinstance(updates, dict) or set(updates) - set(UPDATABLE):
            raise SchemaError(f"only {UPDATABLE} can be updated")
        with self._lock():
            current = self._read_unlocked()
            if expected_version != current["version"]:
                record = {"expected_version": expected_version, "actual_version": current["version"],
                          "run_id": current["state"]["run_id"], "timestamp": utc_now()}
                _append_line(self.rejections_path, record)
                raise StaleWriteError(record)
            state = copy.deepcopy(current["state"])
            state.update(copy.deepcopy(updates))
            state["version"] = current["version"] + 1
            _check_schema(state)
            digest = self._write_unlocked(state)
            _append_line(self.history_path, {"version": state["version"], "sha256": digest,
                                             "run_id": state["run_id"], "expected_version": expected_version,
                                             "timestamp": utc_now()})
            return {"version": state["version"], "sha256": digest}

    def history(self):
        """Return the list of history entries, oldest first."""
        if not self.history_path.exists():
            return []
        with open(self.history_path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
