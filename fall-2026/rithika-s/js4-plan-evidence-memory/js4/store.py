"""Versioned JSON store under out/state/ (PLAN.md steps 1 and 8).

File format: {"version": <int >= 1>, "data": <any JSON>}.

read()  -> (data, version, sha256)   sha256 is of the file's bytes.
write(data, expected_version, expected_sha256) -> (new_version, new_sha256)

Rules:
- A missing file is version 0 (data None, sha256 None) only if its history
  is empty. A missing file with history raises MissingWithHistory: memory
  was lost, and treating it as empty would make every posting look new.
- A file that does not parse, or has no integer version >= 1, raises
  CorruptState. It is never treated as missing.
- write() re-reads the file and raises StaleWrite if the version or the
  SHA-256 differs from what the caller read. Otherwise it archives the
  current file to out/state/history/<name>.v<N>.json (bytes unchanged),
  writes a temp file and os.replace()s it into place.
- Every read and write goes through agent.policy.

Limit: the compare-then-replace is not a cross-process lock. It detects a
writer that changed the file between this caller's read and write; two
processes writing in the same instant are not covered.
"""

import hashlib
import json
import os
import time
from pathlib import Path

from agent import policy

HISTORY_DIR = Path("out") / "state" / "history"


class StoreError(Exception):
    """Base class for store failures."""


class CorruptState(StoreError):
    """The file exists but is not a valid versioned store file."""


class MissingWithHistory(StoreError):
    """The file is missing although archived versions exist."""


class StaleWrite(StoreError):
    """The file changed since the caller read it."""

    def __init__(self, path, expected_version, found_version,
                 expected_sha256, found_sha256):
        self.path = str(path)
        self.expected_version = expected_version
        self.found_version = found_version
        self.expected_sha256 = expected_sha256
        self.found_sha256 = found_sha256
        super().__init__(
            f"stale write to {path}: expected v{expected_version} "
            f"sha256 {expected_sha256}, found v{found_version} "
            f"sha256 {found_sha256}")

    def as_dict(self):
        return {"path": self.path,
                "expected_version": self.expected_version,
                "found_version": self.found_version,
                "expected_sha256": self.expected_sha256,
                "found_sha256": self.found_sha256}


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def encode(version, data):
    return (json.dumps({"version": version, "data": data}, indent=2,
                       sort_keys=True, ensure_ascii=False) + "\n").encode()


class Store:

    def __init__(self, path, root=policy.ROOT, history_dir=HISTORY_DIR):
        self.path = Path(path)
        self.root = Path(root)
        self.name = self.path.stem
        self.history_dir = Path(history_dir)

    # --- paths -----------------------------------------------------------

    def _abs(self, rel):
        rel = Path(rel)
        return rel if rel.is_absolute() else self.root / rel

    def archive_path(self, version):
        return self.history_dir / f"{self.name}.v{version}.json"

    def history(self):
        """Archived versions of this store, sorted: [(version, path)]."""
        folder = self._abs(self.history_dir)
        if not folder.is_dir():
            return []
        policy.check_read(folder, self.root)
        prefix = f"{self.name}.v"
        found = []
        for entry in folder.iterdir():
            n = entry.name
            if n.startswith(prefix) and n.endswith(".json"):
                middle = n[len(prefix):-len(".json")]
                if middle.isdigit():
                    found.append((int(middle), self.history_dir / n))
        return sorted(found)

    # --- reading ---------------------------------------------------------

    def _read_raw(self):
        """(bytes or None). Goes through the policy read check."""
        resolved = policy.check_read(self.path, self.root)
        if not resolved.exists():
            return None
        return policy.read_bytes(self.path, self.root)

    @staticmethod
    def parse(raw, label="store file"):
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CorruptState(f"{label}: does not parse ({exc})") from None
        if not isinstance(doc, dict) or set(doc) != {"version", "data"}:
            raise CorruptState(f"{label}: expected keys version and data")
        version = doc["version"]
        if (not isinstance(version, int) or isinstance(version, bool)
                or version < 1):
            raise CorruptState(f"{label}: version {version!r} is not an "
                               f"integer >= 1")
        return doc["data"], version

    def read(self):
        raw = self._read_raw()
        if raw is None:
            history = self.history()
            if history:
                raise MissingWithHistory(
                    f"{self.path} is missing but {len(history)} archived "
                    f"version(s) exist (latest v{history[-1][0]}); refusing "
                    f"to treat memory as empty")
            return None, 0, None
        data, version = self.parse(raw, str(self.path))
        return data, version, sha256_bytes(raw)

    def read_archived(self, version):
        raw = policy.read_bytes(self.archive_path(version), self.root)
        data, found = self.parse(raw, str(self.archive_path(version)))
        if found != version:
            raise CorruptState(f"{self.archive_path(version)} holds "
                               f"v{found}, not v{version}")
        return data, sha256_bytes(raw)

    # --- writing ---------------------------------------------------------

    def _archive(self, version, raw):
        target = self.archive_path(version)
        if self._abs(target).exists():
            # Left by a crash after archiving but before replacing: fine if
            # identical, otherwise refuse rather than lose either copy.
            if policy.read_bytes(target, self.root) == raw:
                return target
            raise CorruptState(f"{target} exists with different content")
        policy.write_new(target, raw, self.root)
        return target

    def _replace(self, new_raw):
        suffix = f"{os.getpid()}.{time.time_ns()}"
        policy.replace_state(self.path, new_raw, suffix, self.root)

    def write(self, data, expected_version, expected_sha256):
        raw = self._read_raw()
        if raw is None:
            if self.history():
                raise MissingWithHistory(f"{self.path} vanished; history "
                                         f"exists")
            found_version, found_sha = 0, None
        else:
            _, found_version = self.parse(raw, str(self.path))
            found_sha = sha256_bytes(raw)
        if found_version != expected_version or found_sha != expected_sha256:
            raise StaleWrite(self.path, expected_version, found_version,
                             expected_sha256, found_sha)
        if raw is not None:
            self._archive(found_version, raw)
        new_version = found_version + 1
        new_raw = encode(new_version, data)
        self._replace(new_raw)
        return new_version, sha256_bytes(new_raw)

    def unchecked_write(self, data, version):
        """UNSAFE. Premortem demo only (notes.version_check=False).

        Writes `version` without comparing against the file and without
        archiving: the naive write PREMORTEM.md predicts would lose data.
        """
        new_raw = encode(version, data)
        self._replace(new_raw)
        return version, sha256_bytes(new_raw)
