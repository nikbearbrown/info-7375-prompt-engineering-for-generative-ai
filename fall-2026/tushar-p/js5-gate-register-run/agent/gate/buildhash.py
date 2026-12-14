"""The executable-build hash (APPROVAL.md §3 "What I mean by executable-build hash").

build-inputs.json declares source folders and individual files. The manifest is every regular
file inside the declared folders (new files included), plus the individual files and
build-inputs.json itself, as repository-relative POSIX paths sorted lexicographically, each
with the lowercase SHA-256 of its exact bytes. The build hash is the SHA-256 of that array in
canonical JSON (compact, sorted keys, UTF-8, no final newline).

Symlinks and missing declared files are rejected. Exclusions come only from build-inputs.json
("exclude_names", "exclude_suffixes"). If a file changes while it is hashed, or the file list
changes during the pass, the whole calculation restarts.
"""

import os
import stat
from pathlib import Path, PurePosixPath

from . import canonical

INPUTS_NAME = "build-inputs.json"
SCHEMA = "js5-build-inputs/1"
REQUIRED_FOLDERS = ("agent", "checks", "config")
REQUIRED_FILES = ("requirements.txt",)
MAX_ATTEMPTS = 3

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)

# Component hashes named in the proposal (APPROVAL.md §1 "frozen filter, gate and normalizer").
FILTER_FILES = ("agent/filter.py", "agent/postings.py", "agent/text.py")
NORMALIZER_FILES = ("agent/postings.py", "agent/text.py")
GATE_EXTRA_FILES = ("checks/sponsorship_check.py",)


class BuildInputsError(Exception):
    """build-inputs.json is missing, malformed, or omits a required input; or a declared
    file is missing or is a symlink."""


class BuildChangedError(Exception):
    """Files kept changing while the manifest was hashed."""


def _rel_ok(rel: str) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel:
        return False
    p = PurePosixPath(rel)
    return not p.is_absolute() and ".." not in p.parts and "." not in p.parts and str(p) == rel


def load_inputs(root) -> tuple[dict, bytes]:
    path = Path(root) / INPUTS_NAME
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        raise BuildInputsError(f"{INPUTS_NAME} is missing") from None
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise BuildInputsError(f"{INPUTS_NAME} is not a regular file")
    raw = path.read_bytes()
    try:
        data = canonical.loads(raw)
    except canonical.CanonicalError as err:
        raise BuildInputsError(f"{INPUTS_NAME}: {err}") from None
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise BuildInputsError(f"{INPUTS_NAME}: schema must be {SCHEMA!r}")
    for key in ("folders", "files", "exclude_names", "exclude_suffixes"):
        value = data.get(key)
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            raise BuildInputsError(f"{INPUTS_NAME}: {key!r} must be a list of non-empty strings")
    for rel in data["folders"] + data["files"]:
        if not _rel_ok(rel):
            raise BuildInputsError(f"{INPUTS_NAME}: {rel!r} is not a plain repository-relative path")
    missing = [f for f in REQUIRED_FOLDERS if f not in data["folders"]]
    missing += [f for f in REQUIRED_FILES if f not in data["files"]]
    if missing:
        raise BuildInputsError(f"{INPUTS_NAME} omits required input(s) {missing}")
    return data, raw


def _excluded(name: str, inputs: dict) -> bool:
    return name in inputs["exclude_names"] or any(name.endswith(s) for s in inputs["exclude_suffixes"])


def list_files(root, inputs: dict) -> list[str]:
    """Sorted repository-relative POSIX paths in the manifest. Raises on symlinks or missing inputs."""
    root = Path(root)
    found = {INPUTS_NAME}
    for folder in inputs["folders"]:
        top = root / folder
        try:
            st = os.lstat(top)
        except FileNotFoundError:
            raise BuildInputsError(f"declared folder {folder!r} is missing") from None
        if stat.S_ISLNK(st.st_mode):
            raise BuildInputsError(f"declared folder {folder!r} is a symlink")
        if not stat.S_ISDIR(st.st_mode):
            raise BuildInputsError(f"declared folder {folder!r} is not a directory")
        for dirpath, dirnames, filenames in os.walk(top, followlinks=False):
            keep = []
            for d in sorted(dirnames):
                if _excluded(d, inputs):
                    continue
                if os.path.islink(os.path.join(dirpath, d)):
                    raise BuildInputsError(f"symlink in build input: {os.path.join(dirpath, d)}")
                keep.append(d)
            dirnames[:] = keep
            for name in filenames:
                if _excluded(name, inputs):
                    continue
                full = os.path.join(dirpath, name)
                st = os.lstat(full)
                if stat.S_ISLNK(st.st_mode):
                    raise BuildInputsError(f"symlink in build input: {full}")
                if not stat.S_ISREG(st.st_mode):
                    raise BuildInputsError(f"not a regular file in build input: {full}")
                found.add(Path(full).relative_to(root).as_posix())
    for rel in inputs["files"]:
        full = root / rel
        try:
            st = os.lstat(full)
        except FileNotFoundError:
            raise BuildInputsError(f"declared file {rel!r} is missing") from None
        if stat.S_ISLNK(st.st_mode):
            raise BuildInputsError(f"declared file {rel!r} is a symlink")
        if not stat.S_ISREG(st.st_mode):
            raise BuildInputsError(f"declared file {rel!r} is not a regular file")
        found.add(rel)
    return sorted(found)


def _hash_file(root: Path, rel: str) -> tuple[str, bool]:
    """(sha256, stable). stable is False if the file changed while it was read."""
    full = root / rel
    before = os.lstat(full)
    if stat.S_ISLNK(before.st_mode):
        raise BuildInputsError(f"symlink in build input: {rel}")
    fd = os.open(full, os.O_RDONLY | _O_NOFOLLOW)
    with os.fdopen(fd, "rb") as handle:
        data = handle.read()
        during = os.fstat(handle.fileno())
    after = os.lstat(full)
    key = lambda s: (s.st_ino, s.st_size, s.st_mtime_ns)  # noqa: E731
    stable = key(before) == key(during) == key(after) and len(data) == after.st_size
    return canonical.sha256_hex(data), stable


def manifest_hash(entries: list[dict]) -> str:
    return canonical.sha256_hex(canonical.dumps(entries))


def compute(root, max_attempts: int = MAX_ATTEMPTS) -> dict:
    """{"hash", "files": [{"path", "sha256"}], "attempts"}. Restarts if anything changes mid-pass."""
    root = Path(root)
    for attempt in range(1, max_attempts + 1):
        inputs, raw = load_inputs(root)
        paths = list_files(root, inputs)
        entries, stable = [], True
        for rel in paths:
            try:
                digest, ok = _hash_file(root, rel)
            except FileNotFoundError:
                ok, digest = False, ""
            stable = stable and ok
            entries.append({"path": rel, "sha256": digest})
        again, raw_again = load_inputs(root)
        if stable and raw_again == raw and list_files(root, again) == paths:
            return {"hash": manifest_hash(entries), "files": entries, "attempts": attempt}
    raise BuildChangedError(f"build inputs kept changing during {max_attempts} hashing attempts")


def diff(old: list[dict], new: list[dict]) -> dict:
    a = {e["path"]: e["sha256"] for e in old}
    b = {e["path"]: e["sha256"] for e in new}
    return {"added": sorted(set(b) - set(a)), "deleted": sorted(set(a) - set(b)),
            "changed": sorted(p for p in set(a) & set(b) if a[p] != b[p])}


def component_hash(root, rels) -> str:
    """Same algorithm as the manifest, over a fixed list of files (filter, normalizer, gate)."""
    root = Path(root)
    entries = []
    for rel in sorted(set(rels)):
        full = root / rel
        if not full.is_file() or full.is_symlink():
            raise BuildInputsError(f"component file {rel!r} is missing or a symlink")
        entries.append({"path": rel, "sha256": canonical.sha256_hex(full.read_bytes())})
    return manifest_hash(entries)


def gate_files(root) -> list[str]:
    root = Path(root)
    files = sorted(p.relative_to(root).as_posix() for p in (root / "agent" / "gate").glob("*.py"))
    return files + list(GATE_EXTRA_FILES)
