"""Versioned memory (PLAN.md v2 P1, P7, P8). The version check and the write happen inside one
lock. The lock is process-local (PREMORTEM failure 1, residual risk)."""
import copy
import hashlib
import json
import os
import tempfile
import threading
from pathlib import Path

STATUSES = ("live", "absent_from_list", "gone", "unconfirmed")
REQUIRED = ("source", "first_seen", "last_seen", "last_checked", "status")
FACT_FIELDS = ("source", "run_id", "observed_at", "kind")
FACT_KINDS = ("verbatim", "derived")
GONE_STATUSES = (404, 410)

_LOCK = threading.Lock()


class EdgeFailed(Exception):
    def __init__(self, edge, reason):
        super().__init__(f"{edge}: {reason}")
        self.edge = edge
        self.reason = reason


def validate(obj):
    """The P1 -> P3 evidence. Raises EdgeFailed("P1->P3", reason)."""
    def fail(reason):
        raise EdgeFailed("P1->P3", reason)
    if not isinstance(obj, dict):
        fail("memory is not an object")
    if type(obj.get("version")) is not int:
        fail(f"version must be an int, got {obj.get('version')!r}")
    postings = obj.get("postings")
    if not isinstance(postings, dict):
        fail("postings must be an object")
    for key, rec in postings.items():
        if not isinstance(rec, dict):
            fail(f"{key}: record is not an object")
        missing = [f for f in REQUIRED if f not in rec]
        if missing:
            fail(f"{key}: missing {missing}")
        if rec["status"] not in STATUSES:
            fail(f"{key}: status {rec['status']!r} not in {STATUSES}")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, indent=2, sort_keys=True, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def snapshot(memory_path, run_dir):
    """P1: read and validate memory.json; save it as run_dir/snapshot.json."""
    try:
        obj = _read(memory_path)
    except (OSError, ValueError) as exc:
        raise EdgeFailed("P1->P3", f"memory.json unreadable: {exc}") from exc
    validate(obj)
    _write_json(Path(run_dir) / "snapshot.json", obj)
    return obj


def propose(run_dir, changes, run_id):
    """P7: expected_version comes from the saved snapshot, never from memory.json (#1)."""
    snap_path = Path(run_dir) / "snapshot.json"
    raw = snap_path.read_bytes()
    snap = json.loads(raw)
    proposal = {"expected_version": snap["version"], "changes": copy.deepcopy(changes),
                "provenance": {"run_id": run_id, "snapshot": str(snap_path.name),
                               "snapshot_sha256": hashlib.sha256(raw).hexdigest()}}
    _write_json(Path(run_dir) / "proposal.json", proposal)
    return proposal


def _reject_reason(proposal, checks, run_id):
    for change in proposal["changes"]:
        key, rec = change["key"], change.get("record", {})
        if rec.get("status") == "gone":
            ok = any(c.get("key") == key and c.get("run_id") == run_id
                     and c.get("http_status") in GONE_STATUSES for c in checks)
            if not ok:
                return f"{key}: 'gone' without a P4 404/410 record from run {run_id}"
        if rec.get("status") is not None and rec["status"] not in STATUSES:
            return f"{key}: status {rec['status']!r} not in {STATUSES}"
        for fact in rec.get("facts", []):
            missing = [f for f in FACT_FIELDS if not fact.get(f)]
            if missing:
                return f"{key}: fact missing provenance {missing}"
            if fact["kind"] not in FACT_KINDS:
                return f"{key}: fact kind {fact['kind']!r} not in {FACT_KINDS}"
    return None


def commit(memory_path, proposal, checks, run_id):
    """P8: {"status": "committed", "version": n} | {"status": "stale", ...} | {"status": "rejected", ...}.
    A stale or rejected proposal changes nothing and is never retried here."""
    with _LOCK:
        current = _read(memory_path)
        reason = _reject_reason(proposal, checks, run_id)
        if reason:
            return {"status": "rejected", "reason": reason, "version": current["version"]}
        expected = proposal["expected_version"]
        if type(expected) is not int or current["version"] != expected:
            return {"status": "stale", "expected_version": expected, "current_version": current["version"],
                    "reason": "stale write: memory changed since this worker's snapshot; proposal kept for review"}
        for change in proposal["changes"]:
            rec = current["postings"].setdefault(change["key"], {})
            new = copy.deepcopy(change.get("record", {}))
            facts = new.pop("facts", None)
            rec.update(new)
            if facts:
                rec.setdefault("facts", []).extend(facts)
        current["version"] = expected + 1
        _write_json(memory_path, current)
        return {"status": "committed", "version": current["version"]}


def init(memory_path):
    """An empty memory at version 0 (refuses to overwrite an existing file)."""
    path = Path(memory_path)
    if path.exists():
        raise FileExistsError(f"{path} exists; not overwriting memory")
    _write_json(path, {"version": 0, "postings": {}})
