"""Run state on disk: runs/<run_id>/ holds state.json, events.jsonl and approved outputs.

Writes go only to fixed file names inside the run directory or out/<run_id>/
(T14). A lock file stops two processes driving one run (T28). Missing or
corrupt state is an error, never a silent fresh start (T50).
"""

import json
import os
import re
import secrets
from pathlib import Path

from .checks import redact
from .util import iso, now_utc

RUN_FILES = ("state.json", "events.jsonl", "partial.md", "gate1.txt", "gate2.txt", "evidence.json")
OUT_FILES = ("brief.md", "brief.html", "brief.json")
RUN_ID = re.compile(r"^r-\d{8}-\d{6}-[0-9a-f]{4}$")


class StateError(Exception):
    pass


class RunLocked(StateError):
    pass


def default_base():
    return Path(__file__).resolve().parent.parent


def new_run_id():
    return now_utc().strftime("r-%Y%m%d-%H%M%S-") + secrets.token_hex(2)


class RunStore:
    def __init__(self, run_id, base=None):
        if not RUN_ID.match(run_id):
            raise StateError(f"invalid run id {run_id!r}")
        self.run_id = run_id
        self.base = Path(base) if base else default_base()
        self.dir = self.base / "runs" / run_id
        self.out = self.base / "out" / run_id
        self._locked = False

    # -- locking (T28)
    def lock(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.dir / ".lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise RunLocked(
                f"run {self.run_id} is already being driven by another process "
                f"(remove {self.dir / '.lock'} only if you are sure it is not)"
            ) from exc
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        self._locked = True

    def unlock(self):
        if self._locked:
            (self.dir / ".lock").unlink(missing_ok=True)
            self._locked = False

    # -- writes, restricted to fixed names (T14)
    def _path(self, name, where="run"):
        allowed, root = (RUN_FILES, self.dir) if where == "run" else (OUT_FILES, self.out)
        if name not in allowed:
            raise StateError(f"write refused: {name!r} is not an allowed {where} file")
        root.mkdir(parents=True, exist_ok=True)
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()):
            raise StateError(f"write refused: {name!r} escapes {root}")
        return path

    def write_run_file(self, name, text):
        path = self._path(name, "run")
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(redact(text), encoding="utf-8")
        os.replace(tmp, path)
        return path

    def write_out_file(self, name, text):
        path = self._path(name, "out")
        path.write_text(text, encoding="utf-8")
        return path

    def save(self, state):
        self.write_run_file("state.json", json.dumps(state, indent=2, ensure_ascii=False))

    def load(self):
        path = self.dir / "state.json"
        if not path.is_file():
            raise StateError(f"run {self.run_id}: state.json missing; refusing to start fresh")
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise StateError(f"run {self.run_id}: state.json corrupt ({exc}); refusing to start fresh") from exc
        for key in ("run_id", "scenario_id", "mode", "status", "budget", "steps_done"):
            if key not in state:
                raise StateError(f"run {self.run_id}: state.json missing {key!r}; refusing to start fresh")
        if state["run_id"] != self.run_id:
            raise StateError(f"run {self.run_id}: state.json belongs to {state['run_id']}")
        return state

    def log(self, event, **fields):
        self.dir.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"ts": iso(), "event": event, **fields}, ensure_ascii=False, default=str)
        with open(self.dir / "events.jsonl", "a", encoding="utf-8") as fh:
            fh.write(redact(line) + "\n")

    def events(self):
        path = self.dir / "events.jsonl"
        if not path.is_file():
            return []
        return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
