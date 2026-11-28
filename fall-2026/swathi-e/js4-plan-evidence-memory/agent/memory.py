"""Versioned memory with compare-and-swap and append-only history (PLAN.md section 6)."""

import contextlib
import copy
import fcntl
import hashlib
import json
import os
import pathlib
import tempfile

from agent.formats import stored_id, utc_now

LISTED = "Listed in the latest complete board response."
NOT_OBSERVED = "Not observed this run (board incomplete or suspect)."
PREVIOUSLY_LISTED = (
    "Previously listed; not present in the latest complete board response. "
    "Current availability not verified."
)
SCHEMA = "js4-memory/1"
_STATE_KEYS = {"schema", "version", "run_id", "postings", "board_runs"}
_BOARD_STATUSES = ("complete", "incomplete", "suspect")


class StateError(Exception):
    """Base class for memory integrity failures."""


class SchemaError(StateError):
    """The state file does not match the schema."""


class UninitializedError(StateError):
    """A write was attempted before the first state version was initialized."""


class StaleWriteError(StateError):
    """The expected version differs from the current one.

    `record` holds {"expected_version", "actual_version", "worker", "run_id", "timestamp"}.
    """

    def __init__(self, record):
        super().__init__(f"stale write rejected: expected version {record['expected_version']}, "
                         f"actual version {record['actual_version']}")
        self.record = record


def _check_schema(state):
    if not isinstance(state, dict) or set(state) != _STATE_KEYS or state["schema"] != SCHEMA:
        raise SchemaError("state does not match the js4-memory/1 schema")
    version = state["version"]
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise SchemaError("state version must be an integer >= 1")
    if not isinstance(state["postings"], dict) or not all(
            isinstance(board, dict) and all(isinstance(rec, dict) for rec in board.values())
            for board in state["postings"].values()):
        raise SchemaError("state postings must map board -> posting ID -> record")
    if not isinstance(state["board_runs"], list):
        raise SchemaError("state board_runs must be a list")


def _append_line(path, record):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


class VersionedStore:
    """State under `state_dir`: `state_path` (current), `history_path` (append-only),
    `rejections_path` = state_dir / "rejections.jsonl" (append-only)."""

    def __init__(self, state_dir):
        self.state_dir = pathlib.Path(state_dir)
        self.state_path = self.state_dir / "state.json"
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
            raise UninitializedError("memory has not been initialized")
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

    def initialize(self, run_id):
        """Write the first state version (version 1); returns read()."""
        with self._lock():
            if self.state_path.exists():
                raise StateError("memory is already initialized")
            state = {"schema": SCHEMA, "version": 1, "run_id": run_id, "postings": {}, "board_runs": []}
            digest = self._write_unlocked(state)
            _append_line(self.history_path, {"version": 1, "sha256": digest, "run_id": run_id, "worker": None,
                                             "expected_version": None, "timestamp": utc_now()})
            return self._read_unlocked()

    def read(self):
        """Return {"version", "sha256", "state"}; raises SchemaError or UninitializedError."""
        with self._lock():
            return self._read_unlocked()

    def commit(self, proposal, worker, run_id):
        """Under an exclusive lock, compare proposal["expected_version"] and write.

        Success returns {"version", "sha256"} with version increased by 1 and a
        history entry appended. A stale version appends exactly one JSON line
        (expected_version, actual_version, worker, run_id, timestamp ending in
        "+00:00") to rejections_path, raises StaleWriteError, and leaves the
        state file and history unchanged.
        """
        with self._lock():
            current = self._read_unlocked()
            expected = proposal.get("expected_version")
            if expected != current["version"]:
                record = {"expected_version": expected, "actual_version": current["version"],
                          "worker": worker, "run_id": run_id, "timestamp": utc_now()}
                _append_line(self.rejections_path, record)
                raise StaleWriteError(record)
            state = copy.deepcopy(current["state"])
            for change in proposal.get("changes", []):
                board = state["postings"].setdefault(change["board"], {})
                previous = board.get(change["posting_id"], {})
                entry = {**previous, "availability": change["availability"], "source_ref": change["source_ref"],
                         "verification": change["verification"], "run_id": run_id,
                         "first_seen": previous.get("first_seen", change["observed_on"])}
                if change["availability"] == LISTED:
                    entry["last_observed"] = change["observed_on"]
                board[change["posting_id"]] = entry
            state["board_runs"].append({"run_id": run_id, "worker": worker,
                                        "board_statuses": proposal.get("board_statuses", {})})
            state["version"] = current["version"] + 1
            state["run_id"] = run_id
            digest = self._write_unlocked(state)
            _append_line(self.history_path, {"version": state["version"], "sha256": digest, "run_id": run_id,
                                             "worker": worker, "expected_version": expected,
                                             "timestamp": utc_now()})
            return {"version": state["version"], "sha256": digest}

    def history(self):
        """Return the list of history entries, oldest first."""
        if not self.history_path.exists():
            return []
        with open(self.history_path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]


def prepare_proposal(current, board_results, check_results, run_id):
    """Prepare S4 changes from read() output and this run's board results.

    board_results: {board: {"status", "ids", "source_ref", "observed_on"}};
    Greenhouse ids may be ints or numeric strings and are stored as strings
    (PLAN.md v2.3 section 9).
    check_results: [{"board", "posting_id", "check", "result"}].
    Returns {"expected_version", "run_id", "board_statuses", "changes",
    "not_observed"}. changes: [{"board", "posting_id", "availability", "new",
    "source_ref", "verification"}], only for complete boards. not_observed:
    [{"board", "posting_id", "phrase"}] for remembered postings on other boards.
    """
    remembered = current["state"]["postings"]
    verification = {}
    for result in check_results:
        key = (result["board"], stored_id(result["posting_id"]))
        verification.setdefault(key, {})[result["check"]] = result["result"]

    changes, not_observed, statuses = [], [], {}
    for board, result in board_results.items():
        status = result["status"]
        if status not in _BOARD_STATUSES:
            raise ValueError(f"unknown board status for {board}: {status!r}")
        statuses[board] = status
        known = remembered.get(board, {})
        if status != "complete":
            not_observed.extend({"board": board, "posting_id": pid, "phrase": NOT_OBSERVED} for pid in sorted(known))
            continue
        listed = list(dict.fromkeys(stored_id(i) for i in result["ids"]))
        for pid, availability in ([(p, LISTED) for p in listed]
                                  + [(p, PREVIOUSLY_LISTED) for p in sorted(set(known) - set(listed))]):
            changes.append({"board": board, "posting_id": pid, "availability": availability,
                            "new": availability == LISTED and pid not in known,
                            "source_ref": result["source_ref"], "observed_on": result["observed_on"],
                            "verification": dict(verification.get((board, pid), {}))})
    return {"expected_version": current["version"], "run_id": run_id, "board_statuses": statuses,
            "changes": changes, "not_observed": not_observed}
