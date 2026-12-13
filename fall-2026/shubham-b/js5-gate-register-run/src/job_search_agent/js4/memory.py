"""The shared seen-postings memory (PLAN.md §1, revision rule M1–M3, M6).

One immutable file per version, ``v<NNNN>.json``. A write is accepted only if the
version it was based on is still the newest: the new file is published with ``os.link``
of a finished temp file onto ``v<base+1>.json``, which fails if that name already
exists, so the version check and the write are one atomic operation (no check-then-act
race). A losing writer's document is kept under ``rejected/`` and logged in
``writes.jsonl``.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA = "js4-memory/1"
_NAME = re.compile(r"^v(\d{4})\.json$")
FACT_KEYS = frozenset({"value", "source", "as_of"})


class MemoryError_(Exception):  # noqa: N801,N818 - avoid shadowing the builtin MemoryError
    """Base for memory refusals; ``code`` is the PLAN.md §2 report word."""

    code = "memory_error"


class MemoryCorrupt(MemoryError_):  # noqa: N818
    """A memory file or folder that cannot be read as a valid version chain."""

    code = "memory_corrupt"


class StaleWrite(MemoryError_):  # noqa: N818
    """A write based on a version that is no longer the newest."""

    code = "stale_write_rejected"


class ScopeViolation(MemoryError_):  # noqa: N818
    """A write that touches records the writer does not own."""

    code = "scope_violation"


@dataclass(frozen=True, slots=True)
class Snapshot:
    """One parsed version and its file's SHA-256."""

    version: int
    doc: dict[str, Any]
    sha256: str


def now_utc() -> str:
    """The current UTC time, ISO 8601 to the second."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def fact(value: Any, source: str, as_of: str) -> dict[str, Any]:  # noqa: ANN401
    """A remembered fact: the value, the ``sources`` key it came from, and when."""
    return {"value": value, "source": source, "as_of": as_of}


def empty_doc() -> dict[str, Any]:
    """The version-0 document: no postings, no sources."""
    return {"schema": SCHEMA, "version": 0, "postings": {}, "sources": {}}


def dumps(doc: Mapping[str, Any]) -> bytes:
    """The canonical bytes of a memory document (sorted keys, one trailing newline)."""
    return (
        json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    ).encode()


def _versions(folder: Path) -> list[int]:
    if not folder.is_dir():
        return []
    return sorted(int(m[1]) for p in folder.iterdir() if (m := _NAME.match(p.name)))


def validate(doc: Any, version: int) -> None:  # noqa: ANN401
    """PLAN.md edge W1 → W4, W7: schema, version number, and every fact's source.

    Raises:
        MemoryCorrupt: with the first problem found.
    """
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise MemoryCorrupt("schema")
    if doc.get("version") != version:
        raise MemoryCorrupt(f"version field {doc.get('version')!r} != file v{version}")
    sources, postings = doc.get("sources"), doc.get("postings")
    if not isinstance(sources, dict) or not isinstance(postings, dict):
        raise MemoryCorrupt("sources/postings not objects")
    for key, rec in postings.items():
        if not isinstance(rec, dict) or not isinstance(rec.get("board"), str):
            raise MemoryCorrupt(f"{key}: no board")
        if not key.startswith(rec["board"] + "/"):
            raise MemoryCorrupt(f"{key}: key not under its board")
        for name, f in rec.items():
            if name == "board":
                continue
            if not isinstance(f, dict) or set(f) != FACT_KEYS:
                raise MemoryCorrupt(f"{key}.{name}: not a fact")
            if f["source"] not in sources:
                raise MemoryCorrupt(f"{key}.{name}: unknown source {f['source']!r}")


def read_newest(folder: Path) -> Snapshot:
    """W1: the newest version, validated; version 0 (empty) if there is none."""
    versions = _versions(folder)
    if not versions:
        return Snapshot(0, empty_doc(), "")
    if versions != list(range(1, versions[-1] + 1)):
        raise MemoryCorrupt(f"version gap in {versions}")
    return read_version(folder, versions[-1])


def read_version(folder: Path, version: int) -> Snapshot:
    """Reads and parses ``v<version>.json`` from ``folder``."""
    data = (folder / f"v{version:04d}.json").read_bytes()
    try:
        doc = json.loads(data)
    except json.JSONDecodeError as exc:
        raise MemoryCorrupt(f"v{version:04d} not JSON") from exc
    validate(doc, version)
    return Snapshot(version, doc, hashlib.sha256(data).hexdigest())


def changed_keys(before: Mapping[str, Any], after: Mapping[str, Any]) -> set[str]:
    """Posting keys added, removed or changed between two documents."""
    a, b = before.get("postings", {}), after.get("postings", {})
    return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}


def source_id(writer: str, entry: Mapping[str, Any]) -> str:
    """M3: add-only source IDs, ``<writer>:<16 hex of the entry's SHA-256>``."""
    digest = hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
    return f"{writer}:{digest[:16]}"


def apply(
    base: Mapping[str, Any],
    postings: Mapping[str, dict[str, Any]],
    sources: Mapping[str, dict[str, Any]],
) -> dict[str, Any]:
    """A new document: ``base`` with these posting records and sources set (pure)."""
    doc = copy.deepcopy(dict(base))
    doc["postings"].update(copy.deepcopy(dict(postings)))
    for k, v in sources.items():  # add-only (M3): an existing entry is never replaced
        doc["sources"].setdefault(k, copy.deepcopy(v))
    return doc


def _log(folder: Path, entry: Mapping[str, Any]) -> None:
    # shortcut: one O_APPEND write per line; atomic for lines this short on local POSIX
    # filesystems, upgrade to a lock if the log ever goes on a network share.
    line = (json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n").encode()
    fd = os.open(folder / "writes.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)


def write(
    folder: Path,
    base: Snapshot,
    doc: Mapping[str, Any],
    *,
    writer: str,
    owned_prefixes: Iterable[str],
    run_id: str,
) -> Snapshot:
    """M1 + M3: publish ``doc`` as version ``base.version + 1``, or refuse.

    Raises:
        ScopeViolation: ``doc`` changes a key outside ``owned_prefixes``.
        StaleWrite: another writer already published ``base.version + 1``.
    """
    folder.mkdir(parents=True, exist_ok=True)
    owned = tuple(owned_prefixes)
    target = base.version + 1
    out = copy.deepcopy(dict(doc))
    out.update(
        schema=SCHEMA,
        version=target,
        base_version=base.version,
        writer=writer,
        run_id=run_id,
        written_at_utc=now_utc(),
    )
    entry = {
        "writer": writer,
        "run_id": run_id,
        "base_version": base.version,
        "target": f"v{target:04d}.json",
        "at": out["written_at_utc"],
    }
    foreign = sorted(k for k in changed_keys(base.doc, out) if not k.startswith(owned))
    old_src, new_src = base.doc.get("sources", {}), out.get("sources", {})
    foreign += sorted(f"sources/{k}" for k in old_src if new_src.get(k) != old_src[k])
    if foreign:
        _log(
            folder,
            {
                **entry,
                "result": "scope_violation",
                "keys": foreign[:5],
                "n_keys": len(foreign),
            },
        )
        raise ScopeViolation(
            f"{writer} would change {len(foreign)} keys it may not, e.g. {foreign[0]}"
        )
    validate(out, target)
    data = dumps(out)
    tmp = folder / f".tmp-{writer}-{os.getpid()}-{uuid.uuid4().hex}"
    tmp.write_bytes(data)
    try:
        os.link(tmp, folder / f"v{target:04d}.json")  # atomic: fails if the name exists
    except FileExistsError:
        rejected = folder / "rejected" / f"v{target:04d}.{writer}.{run_id}.json"
        rejected.parent.mkdir(exist_ok=True)
        os.replace(tmp, rejected)
        _log(
            folder,
            {
                **entry,
                "result": "stale_write_rejected",
                "kept_as": str(rejected.relative_to(folder)),
            },
        )
        raise StaleWrite(
            f"{writer}: v{target:04d} already exists (based on stale "
            f"v{base.version:04d})"
        ) from None
    tmp.unlink()
    sha = hashlib.sha256(data).hexdigest()
    _log(folder, {**entry, "result": "accepted", "sha256": sha})
    return Snapshot(target, out, sha)


def write_with_rebase(
    folder: Path,
    base: Snapshot,
    postings: Mapping[str, dict[str, Any]],
    sources: Mapping[str, dict[str, Any]],
    *,
    writer: str,
    owned_prefixes: Iterable[str],
    run_id: str,
    max_attempts: int,
) -> tuple[Snapshot, int]:
    """M2: on a stale write, re-read the newest version and re-apply only our records.

    The retry is not identical: it is based on the newer version. If the newer versions
    changed any key we own, our records were computed from an outdated base, so we stop
    instead of overwriting them.

    Returns:
        The accepted snapshot and the number of stale writes rejected on the way.

    Raises:
        StaleWrite: all attempts were stale, or a newer version changed our keys
            (reported as ``memory_conflict``).
    """
    owned = tuple(owned_prefixes)
    rejected = 0
    for _ in range(max_attempts):
        try:
            return write(
                folder,
                base,
                apply(base.doc, postings, sources),
                writer=writer,
                owned_prefixes=owned,
                run_id=run_id,
            ), rejected
        except StaleWrite:
            rejected += 1
            newer = read_newest(folder)
            touched = {
                k for k in changed_keys(base.doc, newer.doc) if k.startswith(owned)
            }
            if touched:
                _log(
                    folder,
                    {
                        "writer": writer,
                        "run_id": run_id,
                        "at": now_utc(),
                        "result": "memory_conflict",
                        "n_keys": len(touched),
                    },
                )
                raise StaleWrite(
                    f"memory_conflict: v{newer.version:04d} changed "
                    f"{len(touched)} of {writer}'s keys"
                ) from None
            base = newer
    _log(
        folder,
        {
            "writer": writer,
            "run_id": run_id,
            "at": now_utc(),
            "result": "memory_conflict",
            "attempts": max_attempts,
        },
    )
    raise StaleWrite(f"memory_conflict: {max_attempts} stale attempts")
