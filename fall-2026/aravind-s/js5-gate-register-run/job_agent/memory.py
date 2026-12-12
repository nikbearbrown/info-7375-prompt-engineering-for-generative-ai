"""PLAN.md v1.0, "The memory and its revision rule": every version of a board's memory, and of the shared notes, is a
file of its own, created once and never changed.

- A board's memory is its highest version, `state/<system>-<name>.v<N>.json` (schema 3). The old-format file,
  `state/<system>-<name>.json` (schema 2), counts as version 0 and is never changed. A board with neither has no
  memory yet: its first run is a baseline.
- The notes are `state/notes.v<N>.json` (schema 1), starting from an empty version 0 committed before the first run.
- The revision rule: a run builds version N+1 from the version N it read, writes it under a temporary name of its own
  (with its process id), then creates `v<N+1>` from it with os.link, which fails if that name already exists. The
  check and the write are one step, so if another run created version N+1 after this one read version N, the link
  fails and the write is refused as stale. Nothing is changed, and the temporary file is removed.
- Each file is read once, and its SHA-256 is taken from the same bytes that are parsed.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from .errors import BrokenInput

MEMORY_SCHEMA = 3
NOTES_SCHEMA = 1
NOTES_STEM = "notes"
CARRIED = "carried over from schema 2"
KINDS = ("new kept", "new cannot tell", "gone")
_VERSION = re.compile(r"\.v(\d+)\.json$")


class StaleWrite(Exception):
    """Another run created this version first (PLAN.md, the revision rule)."""

    def __init__(self, path: Path, version: int):
        super().__init__(f"{path.name} already exists: another run created version {version} after this run read "
                         f"version {version - 1}")
        self.path, self.version = path, version


@dataclass
class Read:
    """A memory or notes file as read: its version, its path, the SHA-256 of the exact bytes, and what they parse to.
    data is None for a board with no memory at all."""
    version: int
    path: Path
    sha256: str
    data: dict


def stem(system: str, name: str) -> str:
    return f"{system}-{name}"


def versions(folder: Path, base: str) -> list:
    """[(version, path)] of the files `<base>.v<N>.json` in folder, lowest first."""
    found = []
    for path in Path(folder).glob(f"{base}.v*.json"):
        match = _VERSION.search(path.name)
        if match and path.name == f"{base}.v{int(match.group(1))}.json":
            found.append((int(match.group(1)), path))
    return sorted(found)


def _read_once(path: Path, files) -> tuple:
    raw = files.check_read(path).read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise BrokenInput(f"{Path(path).name} is unreadable ({type(exc).__name__})") from None
    return hashlib.sha256(raw).hexdigest(), data


def read_memory(state_root: Path, system: str, name: str, files) -> Read:
    found = versions(state_root, stem(system, name))
    if found:
        version, path = found[-1]
        sha, data = _read_once(path, files)
        problem = _memory_problem(data, system, name, version)
        if problem:
            raise BrokenInput(f"{path.name}: {problem}")
        return Read(version, path, sha, data)
    path = Path(state_root) / f"{stem(system, name)}.json"
    if not files.check_read(path).exists():
        return Read(0, path, None, None)
    sha, data = _read_once(path, files)
    if not isinstance(data, dict) or data.get("schema") != 2 or (data.get("system"), data.get("name")) != (system, name) \
            or not isinstance(data.get("seen_ids"), list) or not isinstance(data.get("last_run"), dict) \
            or not isinstance(data.get("runs"), list):
        raise BrokenInput(f"{path.name} is not a schema-2 memory of {system}/{name}")
    return Read(0, path, sha, data)


def _memory_problem(data, system, name, version) -> str:
    if not isinstance(data, dict) or data.get("schema") != MEMORY_SCHEMA:
        return f"not a schema-{MEMORY_SCHEMA} memory"
    if (data.get("system"), data.get("name")) != (system, name):
        return f"it belongs to {data.get('system')}/{data.get('name')}"
    if data.get("version") != version:
        return f"its version field says {data.get('version')}, its name says {version}"
    if not isinstance(data.get("seen"), dict) or not isinstance(data.get("runs"), list):
        return "seen or runs is missing"
    return ""


def view(read: Read) -> dict:
    """What a version says: every id seen, the ids of its last listing with their titles, and that listing's run."""
    data = read.data
    if data is None:
        return {"baseline": True, "seen": set(), "listed": [], "titles": {}, "last_run_id": None}
    if data.get("schema") == 2:
        last = data["last_run"]
        return {"baseline": False, "seen": set(data["seen_ids"]), "listed": list(last.get("posting_ids") or []),
                "titles": dict(last.get("titles") or {}), "last_run_id": last.get("run_id")}
    last = next((r for r in reversed(data["runs"]) if r.get("listed_ids") is not None), None)
    if last is None:
        return {"baseline": False, "seen": set(data["seen"]), "listed": [], "titles": {}, "last_run_id": None}
    return {"baseline": False, "seen": set(data["seen"]), "listed": list(last["listed_ids"]),
            "titles": dict(last.get("titles") or {}), "last_run_id": last["run_id"]}


def rebuild_first_seen(read: Read, system: str, name: str, history_root: Path, files) -> dict:
    """{id: first-seen entry} for the ids of a schema-2 memory, rebuilt from the saved answers of the runs it lists,
    oldest first. An id no saved answer holds is left out; the caller labels it "carried over from schema 2"."""
    if read.data is None or read.data.get("schema") != 2:
        return {}
    out = {}
    for run in read.data["runs"]:
        run_id = run.get("run_id")
        found = _saved_answer(Path(history_root) / str(run_id), system, name, files) if run_id else None
        if not found:
            continue
        body, sha = found
        for posting_id in _ids(system, body):
            if posting_id not in out:
                out[posting_id] = {"first_seen_run": run_id, "first_seen_answer_sha256": sha,
                                   "label": f"rebuilt from runs/{run_id}"}
    return out


def _saved_answer(run_dir: Path, system: str, name: str, files):
    """(the answer's bytes, its SHA-256) for this board in a saved run: the last HTTP 200 attempt (JS2 and later), or
    JS1's single response for the OpenAI board."""
    folder = run_dir / "boards" / stem(system, name)
    metas = sorted(folder.glob("attempt-*.meta.json"), key=lambda p: int(p.name.split("-")[1].split(".")[0])) \
        if folder.is_dir() else []
    for meta_path in reversed(metas):
        meta = json.loads(files.check_read(meta_path).read_text(encoding="utf-8"))
        if meta.get("status") == 200:
            raw = files.check_read(folder / meta["body_file"]).read_bytes()
            body = gzip.decompress(raw) if meta["body_file"].endswith(".gz") else raw
            return body, hashlib.sha256(body).hexdigest()
    js1 = run_dir / "response.json"
    if (system, name) == ("ashby", "openai") and js1.is_file():
        body = files.check_read(js1).read_bytes()
        return body, hashlib.sha256(body).hexdigest()
    return None


def _ids(system: str, body: bytes) -> list:
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return []
    jobs = data if system == "lever" else (data.get("jobs") if isinstance(data, dict) else None)
    return [str(job["id"]) for job in jobs or [] if isinstance(job, dict) and job.get("id") is not None]


def next_memory(read: Read, system: str, name: str, run: dict, postings: list, rebuilt: dict) -> dict:
    """Version N+1 of a board's memory, built from the version N that was read and this run's answer.

    run: run_id, started_at, written_at, answer_sha256 and source. Every id ever seen is kept with the run that first
    saw it; this run's listed ids and titles are added as a new entry and never changed afterwards."""
    previous = read.data
    if previous is None:
        seen, runs = {}, []
    elif previous.get("schema") == 2:
        seen = {posting_id: dict(rebuilt.get(posting_id) or {"first_seen_run": None, "first_seen_answer_sha256": None,
                                                              "label": CARRIED})
                for posting_id in previous["seen_ids"]}
        last_id = previous["last_run"].get("run_id")
        runs = []
        for entry in previous["runs"]:
            entry = dict(entry)
            if entry.get("run_id") == last_id:
                entry["listed_ids"] = list(previous["last_run"].get("posting_ids") or [])
                entry["titles"] = dict(previous["last_run"].get("titles") or {})
            runs.append(entry)
    else:
        seen = {posting_id: dict(entry) for posting_id, entry in previous["seen"].items()}
        runs = [dict(entry) for entry in previous["runs"]]
    order, titles = [], {}
    for posting in postings:
        posting_id = str(posting["id"])
        if posting_id not in titles:
            order.append(posting_id)
            titles[posting_id] = posting.get("title") or ""
    for posting_id in order:
        if posting_id not in seen:
            seen[posting_id] = {"first_seen_run": run["run_id"], "first_seen_answer_sha256": run["answer_sha256"],
                                "label": "answer"}
    runs.append({"run_id": run["run_id"], "source": run["source"], "started_at": run["started_at"],
                 "answer_sha256": run["answer_sha256"], "postings": len(order), "listed_ids": order,
                 "titles": titles})
    return {"schema": MEMORY_SCHEMA, "system": system, "name": name, "version": read.version + 1,
            "written_by": run["run_id"], "written_at": run["written_at"], "previous_version": read.version,
            "previous_sha256": read.sha256, "source": run["source"], "seen": dict(sorted(seen.items())), "runs": runs}


def losses(read: Read, new: dict) -> list:
    """Every way the new version would lose what the version read holds: dropped seen ids, changed earlier runs.
    All conditions are checked, not only the first (PLAN.md, the move from the old format)."""
    if read.data is None:
        return []
    problems = []
    before = view(read)
    dropped = sorted(posting_id for posting_id in before["seen"] if posting_id not in new["seen"])
    if dropped:
        problems.append(f"{len(dropped)} seen id{'s' if len(dropped) != 1 else ''} would be dropped")
    old_runs = read.data["runs"]
    if len(new["runs"]) < len(old_runs):
        problems.append("earlier runs would be removed")
    for old, kept in zip(old_runs, new["runs"]):
        if any(kept.get(key) != value for key, value in old.items()):
            problems.append(f"the entry of run {old.get('run_id')} would change")
    if read.data.get("schema") != 2:
        changed = [posting_id for posting_id, entry in read.data["seen"].items() if new["seen"].get(posting_id) != entry]
        if changed:
            problems.append(f"the first-seen entries of {len(changed)} id(s) would change")
    return problems


def read_notes(state_root: Path, files) -> Read:
    found = versions(state_root, NOTES_STEM)
    if not found:
        raise BrokenInput("state/notes.v0.json is missing: the notes start from an empty version 0 committed before "
                          "the first run (PLAN.md)")
    version, path = found[-1]
    sha, data = _read_once(path, files)
    if not isinstance(data, dict) or data.get("schema") != NOTES_SCHEMA or data.get("version") != version \
            or not isinstance(data.get("notes"), list):
        raise BrokenInput(f"{path.name} is not a schema-{NOTES_SCHEMA} notes version {version}")
    return Read(version, path, sha, data)


def note_key(board: str, posting_id: str, kind: str, last_seen_run: str = "") -> str:
    return f"{board}|{posting_id}|{kind}|{last_seen_run or ''}"


def next_notes(read: Read, entries: list, run_id: str, written_at: str) -> tuple:
    """(version N+1 of the notes, the entries it adds): only keys not already present are added, in order."""
    present = {note["key"] for note in read.data["notes"]}
    added = []
    for entry in entries:
        if entry["key"] not in present:
            present.add(entry["key"])
            added.append(entry)
    data = {"schema": NOTES_SCHEMA, "version": read.version + 1, "written_by": run_id, "written_at": written_at,
            "previous_sha256": read.sha256, "notes": list(read.data["notes"]) + added}
    return data, added


def encode(data: dict) -> bytes:
    return (json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def create(path: Path, data: dict, files, pause: float = 0, sleep=None) -> str:
    """Create a new version file in one step that fails if it exists; returns the SHA-256 of what was written.

    The bytes go to a temporary file of this process first, then os.link makes the version name point to them. If the
    name exists, os.link raises FileExistsError: a stale write, refused. A staged run may pause between building the
    version and creating it (PLAN.md, --pause-before-write)."""
    final = files.check_write(path)
    body = encode(data)
    temp = files.check_write(final.with_name(f".{final.name}.tmp-{os.getpid()}-{secrets.token_hex(4)}"))
    with open(temp, "xb") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        if pause:
            sleep(pause)
        os.link(temp, final)
    except FileExistsError:
        raise StaleWrite(final, data["version"]) from None
    finally:
        os.unlink(temp)
    return hashlib.sha256(body).hexdigest()


def leftovers(state_root: Path) -> list:
    """The temporary files a stopped run left in state/ (PLAN.md v1.1). Nothing reads them: a version is only a file
    named <base>.v<N>.json. They are listed for the report and never removed."""
    return sorted(p.name for p in Path(state_root).glob(".*.tmp-*") if p.is_file())


def path_for(state_root: Path, base: str, version: int) -> Path:
    return Path(state_root) / f"{base}.v{version}.json"
