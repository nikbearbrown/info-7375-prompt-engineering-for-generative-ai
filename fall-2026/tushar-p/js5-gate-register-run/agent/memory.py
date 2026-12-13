"""JS4 shared memory (PLAN.md v0.2 sections 5 and 6).

Files, below the output root:
- memory.json        the current memory; its integer `version` names its snapshot
- memory/v{n}.json   immutable snapshot of each accepted version (created once, read-only)

Write protocol (MemoryStore.commit): a worker reads a version, computes a patch for its own
boards, applies it to what it read, and submits the result with the version it read. Under
one threading.Lock the store re-reads memory.json from disk and compares versions. A stale
submission is rejected (StaleWrite) before any file is touched. A current one is validated,
written as memory/v{n+1}.json (exclusive create), then atomically replaces memory.json with
the same bytes. The lock covers comparison and commit only, never network access.

Startup (MemoryStore.startup_check): memory.json must parse, validate, and equal its named
snapshot byte for byte; snapshots must be exactly v1..v{n}; a leftover temp file or a
snapshot newer than memory.json means an interrupted commit. Any problem raises
MemoryInconsistent and nothing is repaired.

Every remembered fact is {"value", "source", "observed_at", "evidence"} (plus optional notes).
Sources: "import:<label>", "listing:<run-id>", "lookup:<run-id>". When a fact is replaced,
the old fact is appended to the record's `history` unchanged, so it keeps its own source.
"""

import copy
import hashlib
import json
import os
import re
import threading
from pathlib import Path

from . import js4io
from .errors import AgentError

FORMAT = "js4-memory/1"
MEMORY_NAME = "memory.json"
SNAPSHOT_DIR = "memory"
STATUSES = ("live", "gone", "unknown")
SOURCE_PATTERN = re.compile(r"(import:[A-Za-z0-9._-]+|listing:run-[A-Za-z0-9._-]+|lookup:run-[A-Za-z0-9._-]+)")
FACT_KEYS = ("value", "source", "observed_at", "evidence")
SCOPE = ("JS4 memory begins with the import of JS3 run-20261122T042828Z. 'new' means new to JS4 "
         "memory since that imported baseline, not newly published and not unseen in JS1/JS2. "
         "first_seen is the first observation inside JS4 memory.")
_SNAPSHOT_NAME = re.compile(r"v([1-9][0-9]*)\.json")


class MemoryError_(AgentError):
    pass


class MemoryInconsistent(MemoryError_):
    """Corrupt memory, a snapshot mismatch, or an interrupted commit. Writes stop."""


class MemoryInvalid(MemoryError_):
    """A proposed memory document fails validation; nothing is written."""


class StaleWrite(MemoryError_):
    def __init__(self, expected: int, current: int):
        super().__init__(f"stale write: submitted against version {expected}, current version is {current}")
        self.expected = expected
        self.current = current


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def serialize(doc: dict) -> bytes:
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def fact(value, source: str, observed_at: str, evidence, **extra) -> dict:
    return {"value": value, "source": source, "observed_at": observed_at, "evidence": evidence, **extra}


def posting_key(provider: str, token: str, posting_id) -> str:
    return f"{provider}/{token}/{posting_id}"


def empty_document() -> dict:
    return {"format": FORMAT, "version": 0, "scope": SCOPE, "provenance": [], "boards": {},
            "postings": {}, "commits": []}


# ---------- validation ----------

def _check_fact(f, where: str) -> None:
    if not isinstance(f, dict) or any(k not in f for k in FACT_KEYS):
        raise MemoryInvalid(f"{where}: a fact needs {FACT_KEYS}")
    if not isinstance(f["source"], str) or SOURCE_PATTERN.fullmatch(f["source"]) is None:
        raise MemoryInvalid(f"{where}: source {f['source']!r} is not an allowed source label")
    if not isinstance(f["observed_at"], str) or not f["observed_at"]:
        raise MemoryInvalid(f"{where}: observed_at must be a non-empty string")


def validate(doc) -> None:
    if not isinstance(doc, dict) or doc.get("format") != FORMAT:
        raise MemoryInvalid(f"not a {FORMAT} document")
    version = doc.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise MemoryInvalid(f"version {version!r} must be an integer >= 1")
    for name in ("provenance", "commits"):
        if not isinstance(doc.get(name), list):
            raise MemoryInvalid(f"{name} must be a list")
    if not isinstance(doc.get("boards"), dict) or not isinstance(doc.get("postings"), dict):
        raise MemoryInvalid("boards and postings must be objects")
    for key, board in doc["boards"].items():
        for name in ("accepted_listing_count", "last_listing"):
            if board.get(name) is not None:
                _check_fact(board[name], f"board {key} {name}")
    for key, rec in doc["postings"].items():
        if not isinstance(rec, dict):
            raise MemoryInvalid(f"posting {key} is not an object")
        if key != posting_key(rec.get("provider"), rec.get("board"), rec.get("posting_id")):
            raise MemoryInvalid(f"posting key {key!r} does not match its provider/board/posting_id")
        for name in ("first_seen", "last_seen", "status"):
            _check_fact(rec.get(name), f"posting {key} {name}")
        if rec["status"]["value"] not in STATUSES:
            raise MemoryInvalid(f"posting {key} status {rec['status']['value']!r} not in {STATUSES}")
        if not isinstance(rec.get("facts"), dict) or not isinstance(rec.get("history"), list):
            raise MemoryInvalid(f"posting {key} needs facts (object) and history (list)")
        for name, f in rec["facts"].items():
            _check_fact(f, f"posting {key} fact {name}")
        for i, f in enumerate(rec["history"]):
            _check_fact(f, f"posting {key} history[{i}]")
            if "field" not in f:
                raise MemoryInvalid(f"posting {key} history[{i}] has no field name")


# ---------- the store ----------

class MemoryStore:
    def __init__(self, root, *, guard=None, hooks=None):
        self.root = Path(root)
        self.memory_path = self.root / MEMORY_NAME
        self.snapshot_dir = self.root / SNAPSHOT_DIR
        self.lock = threading.Lock()
        self.guard = guard          # callable: raises if the supervisor's root lock is not held
        self.hooks = hooks or {}

    def snapshot_path(self, version: int) -> Path:
        return self.snapshot_dir / f"v{version}.json"

    def _snapshot_versions(self) -> list[int]:
        if not self.snapshot_dir.exists():
            return []
        versions = []
        for entry in sorted(os.listdir(self.snapshot_dir)):
            m = _SNAPSHOT_NAME.fullmatch(entry)
            if m is None:
                raise MemoryInconsistent(f"unexpected file {SNAPSHOT_DIR}/{entry} (interrupted commit?)")
            versions.append(int(m.group(1)))
        return sorted(versions)

    def startup_check(self) -> int:
        """The current version (0 if no memory yet). Raises MemoryInconsistent; never repairs."""
        leftovers = [p.name for p in self.root.glob(f".{MEMORY_NAME}.*.tmp")] if self.root.exists() else []
        if leftovers:
            raise MemoryInconsistent(f"leftover temp file(s) {leftovers} (interrupted commit?)")
        versions = self._snapshot_versions()
        if not self.memory_path.exists():
            if versions:
                raise MemoryInconsistent(f"snapshots {versions} exist but {MEMORY_NAME} is missing")
            return 0
        raw = self.memory_path.read_bytes()
        try:
            doc = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as err:
            raise MemoryInconsistent(f"{MEMORY_NAME} is not valid JSON: {err}") from None
        try:
            validate(doc)
        except MemoryInvalid as err:
            raise MemoryInconsistent(f"{MEMORY_NAME} is invalid: {err}") from None
        version = doc["version"]
        if versions != list(range(1, version + 1)):
            raise MemoryInconsistent(f"{MEMORY_NAME} is version {version} but snapshots are {versions}")
        if self.snapshot_path(version).read_bytes() != raw:
            raise MemoryInconsistent(f"{MEMORY_NAME} differs from {SNAPSHOT_DIR}/v{version}.json")
        return version

    def read(self) -> tuple[int, dict, bytes | None]:
        """(version, document copy, exact bytes or None) of the current memory."""
        if not self.memory_path.exists():
            return 0, empty_document(), None
        raw = self.memory_path.read_bytes()
        doc = json.loads(raw)
        return doc["version"], doc, raw

    def _current_version(self) -> int:
        if not self.memory_path.exists():
            return 0
        return json.loads(self.memory_path.read_bytes())["version"]

    def commit(self, base_version: int, proposed: dict, *, writer: str, run_id: str, at: str) -> dict:
        """Write `proposed` as version base_version + 1 if memory is still at base_version."""
        with self.lock:
            if self.guard is not None:
                self.guard()
            current = self._current_version()
            if current != base_version:
                raise StaleWrite(base_version, current)
            doc = copy.deepcopy(proposed)
            doc["version"] = base_version + 1
            doc["commits"] = list(doc.get("commits", [])) + [
                {"version": base_version + 1, "base_version": base_version, "writer": writer,
                 "run_id": run_id, "committed_at": at}]
            validate(doc)
            data = serialize(doc)
            snapshot = js4io.write(self.root, self.snapshot_path(doc["version"]), data,
                                   exclusive=True, readonly=True)
            if "between_snapshot_and_replace" in self.hooks:
                self.hooks["between_snapshot_and_replace"]()
            js4io.write(self.root, self.memory_path, data)
            return {"version": doc["version"], "sha256": sha256(data),
                    "snapshot": js4io.rel(self.root, snapshot)}


# ---------- applying a worker's observations ----------

def _replace(rec: dict, name: str, new: dict) -> None:
    old = rec[name]
    rec["history"].append({"field": name, **old})
    rec[name] = new


def _set_status(rec: dict, new: dict) -> None:
    _replace(rec, "status", new)


def apply_patch(doc: dict, patch: dict) -> dict:
    """A new document: `doc` plus one worker's observations. `doc` is not modified.

    For an accepted listing: present IDs are positively observed (new ones get first_seen;
    last_seen and status advance; a changed fact replaces the old one, which moves to history).
    Absent IDs get the lookup's result if there was one, else status unknown (absence alone
    never means gone); an ID already gone stays gone. For an anomalous or failed listing no
    listing-based change is made at all; only individual lookup results (live, gone) apply,
    and an unknown lookup changes nothing. The board's accepted count changes only on an
    accepted listing.
    """
    doc = copy.deepcopy(doc)
    run_id = patch["run_id"]
    for entry in patch["boards"]:
        provider, token = entry["provider"], entry["token"]
        bkey = f"{provider}/{token}"
        board = doc["boards"].setdefault(bkey, {"provider": provider, "token": token,
                                                "accepted_listing_count": None, "last_listing": None})
        listing = entry.get("listing")
        lookups = {lk["posting_id"]: lk for lk in entry.get("lookups", [])}
        accepted = listing is not None and listing["outcome"] == "accepted"
        if listing is not None:
            board["last_listing"] = fact(listing["outcome"], f"listing:{run_id}", listing["observed_at"],
                                         listing["evidence"], reasons=listing["reasons"])
        if accepted:
            board["accepted_listing_count"] = fact(listing["unique_ids"], f"listing:{run_id}",
                                                   listing["observed_at"], listing["evidence"])
            src, at, ev = f"listing:{run_id}", listing["observed_at"], listing["evidence"]
            present = entry["present"]
            for item in present.values():
                pid = item["posting_id"]
                key = posting_key(provider, token, pid)
                seen = fact(at, src, at, ev)
                live = fact("live", src, at, ev)
                rec = doc["postings"].get(key)
                if rec is None:
                    doc["postings"][key] = {
                        "provider": provider, "board": token, "posting_id": pid,
                        "first_seen": seen, "last_seen": seen, "status": live,
                        "facts": {k: fact(v, src, at, ev) for k, v in item["facts"].items()},
                        "history": []}
                    continue
                _replace(rec, "last_seen", seen)
                _set_status(rec, live)
                old_facts = rec["facts"]
                for name in sorted(set(old_facts) | set(item["facts"])):
                    if name not in item["facts"]:
                        rec["history"].append({"field": f"facts.{name}", **old_facts.pop(name)})
                        rec["history"][-1]["note"] = f"field missing in listing:{run_id}"
                    elif name not in old_facts or old_facts[name]["value"] != item["facts"][name]:
                        if name in old_facts:
                            rec["history"].append({"field": f"facts.{name}", **old_facts[name]})
                        old_facts[name] = fact(item["facts"][name], src, at, ev)
            present_ids = {item["posting_id"] for item in present.values()}
            for key, rec in doc["postings"].items():
                if rec["provider"] != provider or rec["board"] != token or rec["posting_id"] in present_ids:
                    continue
                lk = lookups.get(rec["posting_id"])
                if lk is not None and lk["result"] in ("live", "gone"):
                    _apply_lookup(rec, lk, run_id)
                elif rec["status"]["value"] == "gone":
                    continue
                else:
                    note = ("absent from the accepted listing; lookup " + lk["result"] + ": " + lk.get("note", "")
                            if lk is not None else "absent from the accepted listing; not confirmed gone")
                    _set_status(rec, fact("unknown", f"lookup:{run_id}" if lk else src,
                                          lk["observed_at"] if lk else at,
                                          lk["evidence"] if lk else ev, note=note))
        else:
            for pid, lk in lookups.items():
                rec = doc["postings"].get(posting_key(provider, token, pid))
                if rec is not None and lk["result"] in ("live", "gone"):
                    _apply_lookup(rec, lk, run_id, anomaly=listing["outcome"] if listing else "not-attempted")
    return doc


def _apply_lookup(rec: dict, lk: dict, run_id: str, anomaly=None) -> None:
    src = f"lookup:{run_id}"
    extra = {"note": f"HTTP {lk['status']} from the single-job lookup"}
    if anomaly:
        extra["listing_flag"] = anomaly
    if lk["result"] == "live":
        _replace(rec, "last_seen", fact(lk["observed_at"], src, lk["observed_at"], lk["evidence"]))
    _set_status(rec, fact(lk["result"], src, lk["observed_at"], lk["evidence"], **extra))
