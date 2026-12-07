"""The shared memory and its revision rule (PLAN.md section 7).

Memory is a series of complete version files, memory/state.v1.json, state.v2.json and so on. A writer that read
version n writes its new state to a temporary file, flushes it to disk, and then links it to the name
state.v<n+1>.json. Creating a link fails if the name exists, and the file system does the check and the create in one
step, so two writers cannot both create version n+1: the second one gets StaleWrite (stop R4). The file is complete
before it has its name, so a killed writer leaves either no version n+1 or a whole one, never half of one.

The notes are inside the same file, so the memory and the notes always carry the same version.
"""
import json
import os
import re
import uuid
from pathlib import Path

from . import common

VERSION_FILE = re.compile(r"^state\.v(\d+)\.json$")
FACT_KEYS = {"value", "source_url", "fetched_at", "method"}
POSTING_FACTS = ("title", "location", "status", "published_at")


class MemoryUnreadable(Exception):
    """Stop R1: the newest version does not parse, or its version field does not match its name."""


class StaleWrite(Exception):
    """Stop R4: another writer already created the version this writer wanted."""

    def __init__(self, wanted, path):
        super().__init__(f"write rejected: version {wanted} exists ({path.name})")
        self.wanted = wanted


def versions(memory_dir):
    """The version numbers on disk, lowest first. Temporary files and other names are ignored."""
    memory_dir = Path(memory_dir)
    if not memory_dir.is_dir():
        return []
    return sorted(int(m.group(1)) for p in memory_dir.iterdir() if (m := VERSION_FILE.match(p.name)))


def path_of(memory_dir, n):
    return Path(memory_dir) / f"state.v{n}.json"


def validate(state, n=None):
    """The S1 edge condition (PLAN.md section 3). Returns a list of problems; empty means it passes."""
    problems = []
    if not isinstance(state, dict):
        return ["memory is not a JSON object"]
    if not isinstance(state.get("version"), int):
        problems.append("no integer version")
    elif n is not None and state["version"] != n:
        problems.append(f"version field {state['version']} does not match the file name v{n}")
    for name in ("boards", "postings", "runs"):
        if not isinstance(state.get(name), dict):
            problems.append(f"no {name} object")
    if not isinstance(state.get("notes"), list):
        problems.append("no notes list")
    for key, p in (state.get("postings") or {}).items():
        for name in POSTING_FACTS:
            f = p.get("facts", {}).get(name)
            if f is None:
                if name != "published_at":
                    problems.append(f"{key}: no {name} fact")
                continue
            if set(f) != FACT_KEYS or not all(f[k] for k in ("source_url", "fetched_at", "method")):
                problems.append(f"{key}: fact {name} has no source, time or method")
    for i, note in enumerate(state.get("notes") or []):
        if not isinstance(note, dict) or not isinstance(note.get("text"), str) or not note.get("by"):
            problems.append(f"note {i} has no author or no text")
    return problems


def read(memory_dir, n):
    path = path_of(memory_dir, n)
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise MemoryUnreadable(f"stopped: memory unreadable ({path.name}: {e})") from e
    problems = validate(state, n)
    if problems:
        raise MemoryUnreadable(f"stopped: memory unreadable ({path.name}: {'; '.join(problems[:5])})")
    return state


def read_latest(memory_dir):
    """Step S1: the highest complete version. Returns (n, state)."""
    found = versions(memory_dir)
    if not found:
        raise MemoryUnreadable(f"stopped: memory unreadable (no state.v<n>.json in {Path(memory_dir).name}/)")
    n = found[-1]
    return n, read(memory_dir, n)


def write_next(pol, memory_dir, read_version, state, writer, pause_before_link=None):
    """Step S8: create version read_version + 1, or raise StaleWrite. Returns (path, sha256).

    pause_before_link is a test-only hook (the premortem): it runs after the temporary file is complete and before it
    gets its version name.
    """
    memory_dir = Path(memory_dir)
    wanted = read_version + 1
    state = {**state, "version": wanted, "written_by": writer}
    data = common.dumps(state).encode("utf-8")
    final = pol.check_write(path_of(memory_dir, wanted))
    tmp = pol.check_write(memory_dir / f".tmp-{writer}-{os.getpid()}-{uuid.uuid4().hex[:8]}")
    memory_dir.mkdir(parents=True, exist_ok=True)
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if pause_before_link:
        pause_before_link(tmp)
    try:
        os.link(tmp, final)  # the commit point: fails if the version already exists
    except FileExistsError:
        Path(tmp).unlink(missing_ok=True)
        raise StaleWrite(wanted, final) from None
    Path(tmp).unlink(missing_ok=True)
    # A copy for people to read. Readers never use it; they read the highest state.v<n>.json.
    pol.write_bytes(memory_dir / "state.json", data)
    return final, common.sha256_bytes(data)


def empty_state(run, written_at):
    return {"version": 0, "written_at": written_at, "written_by": "", "run": run,
            "boards": {}, "postings": {}, "notes": [], "runs": {}}
