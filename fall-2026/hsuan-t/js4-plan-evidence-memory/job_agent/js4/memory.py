# Shared state needs a lock, version history, and a log to make races visible.

import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from typing import Callable

from ..common.errors import AgentError
from ..common.policy import Policy, PolicyError

FILES = ("seen", "notes")
SOURCE_FIELDS = {"run", "mode", "fetched_at", "raw_file", "url"}


class MemoryError(AgentError):
    """Shared memory failures must stop the run with code 003."""


# A completed rename is the only point at which a new current version is visible.
def atomic_json(path: Path, value: dict) -> None:
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(value, file, ensure_ascii=False)
            file.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


class Store:
    """Both watchers use one store so a capture cannot slip between its two writes."""

    # Check each output path against the state directory as well as the run policy.
    def __init__(self, root: Path, policy: Policy):
        self.root, self.policy = root, policy

    # A symlink inside state must not redirect a write to another run or state.
    def path(self, name: str) -> Path:
        path = self.policy.check_write(self.root / name)
        if not path.is_relative_to(self.root):
            raise PolicyError(f"refused: path leaves the selected state directory: {name}")
        return path

    # Bound lock waits so a blocked writer can stop without starting another write.
    @contextmanager
    def locked(self, stop: Event, seconds_left: Callable[[], float]):
        self.root.mkdir(parents=True, exist_ok=True)
        with self.path(".lock").open("a") as handle:
            while not stop.is_set() and seconds_left() > 0:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    stop.wait(min(0.02, max(0, seconds_left())))
                    continue
                try:
                    yield True
                finally:
                    fcntl.flock(handle, fcntl.LOCK_UN)
                return
            yield False

    # The first capture still needs a named pre-write version for evidence.
    def read(self, name: str, version: int | None = None) -> dict:
        filename = f"{name}.json" if version is None else f"versions/{name}.v{version}.json"
        path = self.path(filename)
        if version is None and not path.exists():
            return {"version": 0, "records": {}, **({"captures": {}} if name == "seen" else {})}
        try:
            value = json.loads(self.policy.check_read(path).read_text())
            if type(value["version"]) is not int or value["version"] < 0:
                raise ValueError("invalid version")
            if version is not None and value["version"] != version:
                raise ValueError("snapshot version does not match its filename")
            for key, record in value["records"].items():
                if len(key.split(":")) < 3 or not valid_source(record["source"]):
                    raise ValueError(f"invalid source or key for {key}")
                if name == "seen":
                    if record["status"] not in ("listed", "missing"):
                        raise ValueError(f"invalid status for {key}")
                    for field in ("title", "location", "first_seen", "last_seen"):
                        if not isinstance(record[field], str):
                            raise ValueError(f"invalid {field} for {key}")
                    for field in ("first_seen_source", "listed_source"):
                        if field in record and not valid_source(record[field]):
                            raise ValueError(f"invalid {field} for {key}")
                else:
                    observations = record["observations"]
                    if not isinstance(observations, list) or not all(
                        isinstance(row.get("claim_id"), str)
                        and row.get("status") in {"supported", "contradicted", "insufficient", "not_run"}
                        and valid_source(row.get("source")) for row in observations
                    ):
                        raise ValueError(f"invalid observations for {key}")
                    if "posting_text" in record and (
                        not isinstance(record["posting_text"], str) or not valid_source(record.get("posting_text_source"))
                    ):
                        raise ValueError(f"invalid posting text for {key}")
            if name == "seen":
                for source in value["captures"].values():
                    if not valid_source(source):
                        raise ValueError("invalid board capture source")
            return value
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise MemoryError(f"{filename}: {exc}") from exc

    # Take a consistent starting copy, and verify that current state has matching evidence.
    def start(self) -> dict:
        self.path("versions").mkdir(exist_ok=True)
        starting = {name: self.read(name) for name in FILES}
        for name, state in starting.items():
            version = state["version"]
            if version == 0 and not self.path(f"versions/{name}.v0.json").exists():
                atomic_json(self.path(f"versions/{name}.v0.json"), state)
            if state != self.read(name, version):
                raise MemoryError(f"{name} current state does not match version {version}")
        return starting

    # Keep failed attempts alongside commits so the retry can be checked after the run.
    def log(self, source: dict, board: str, name: str, expected: int, actual: int,
            status: str, reason: str, **evidence) -> None:
        row = {**source, "board": board, "file": f"{name}.json", "expected_version": expected,
               "actual_version": actual, "status": status, "reason": reason, **evidence}
        with self.path("writes.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Compare and swap while the caller holds the board's lock for both files.
    def write(self, name: str, expected: int, prepared: dict, source: dict,
              board: str, gate: bool, reason: str = "version_match") -> bool:
        actual = self.read(name)["version"]
        if gate and expected != actual:
            self.log(source, board, name, expected, actual, "rejected", "stale_write")
            return False
        next_value = {**prepared, "version": actual + 1}
        try:
            atomic_json(self.path(f"versions/{name}.v{actual + 1}.json"), next_value)
            atomic_json(self.path(f"{name}.json"), next_value)
        except (OSError, PolicyError):
            self.log(source, board, name, expected, actual, "error", "write_failed")
            raise
        self.log(source, board, name, expected, actual, "committed", reason if gate else "gate_disabled")
        return True

    # Use current files to distinguish orphan snapshots from writes that took effect.
    def audit(self) -> dict:
        log = self.path("writes.jsonl")
        rows = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        confirmed = {(r["file"], r["actual_version"] + 1) for r in rows if r["status"] == "committed"}
        snapshots = []
        for name in FILES:
            current = self.read(name)["version"]
            for path in sorted(self.path("versions").glob(f"{name}.v*.json")):
                number = path.stem.rsplit(".v", 1)[1]
                if not number.isascii() or not number.isdecimal():
                    continue
                version = int(number)
                if version and (f"{name}.json", version) not in confirmed:
                    snapshots.append({"file": path.name, "current_version": current,
                                      "status": "took_effect" if version == current else
                                      "orphan" if version > current else "unconfirmed_history"})
        return {"rows": rows, "unconfirmed_snapshots": snapshots}


# All remembered facts must point to a specific capture.
def valid_source(source: dict) -> bool:
    return isinstance(source, dict) and all(
        isinstance(source.get(field), str) and source[field] for field in SOURCE_FIELDS
    )
