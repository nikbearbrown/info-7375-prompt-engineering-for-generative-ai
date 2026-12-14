"""PLAN.md §3a: a versioned JSON store (used for memory and for notes), with a stale write rejected.

Layout under <root>:
    versions/v{N}.json      immutable; the commit point is creating this file with O_CREAT|O_EXCL
    versions/v{N}.sha256    sha256 of v{N}.json
    HEAD                    {"version": N, "sha256": ...}: a pointer, replaced atomically (temp + os.replace)

`versions/` is the truth. If HEAD disagrees with the newest verified version file (a crash between the two writes),
`read_head` uses the newest verified version and reports `repaired`.

`commit(doc, parent)` writes version parent+1 only if nobody has. If v{parent+1} already exists, it raises StaleWrite
(expected parent, found the newer version). Nothing is overwritten. There is no read-compare-write gap: the
exclusive create *is* the compare.
"""

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


class StaleWrite(Exception):
    def __init__(self, store, expected, found):
        super().__init__(f"stale write to {store}: based on v{expected}, but v{found} already exists")
        self.store, self.expected, self.found = store, expected, found


class StoreError(RuntimeError):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def dumps(doc):
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


class VStore:
    def __init__(self, root, name, policy=None):
        self.root, self.name, self.policy = Path(root), name, policy
        self.vdir = self.root / "versions"

    def _check_write(self, path):
        if self.policy is not None:
            self.policy.check_write(path)

    def path(self, n):
        return self.vdir / f"v{n}.json"

    def versions(self):
        if not self.vdir.exists():
            return []
        return sorted(int(m.group(1)) for p in self.vdir.iterdir() if (m := re.fullmatch(r"v(\d+)\.json", p.name)))

    def load_version(self, n):
        """Read v{n} from disk and verify it against its .sha256. Raises StoreError on a mismatch."""
        data = self.path(n).read_bytes()
        side = self.vdir / f"v{n}.sha256"
        if not side.exists():
            raise StoreError(f"{self.name} v{n}: no .sha256 file (write was interrupted)")
        want = side.read_text().strip()
        if sha256(data) != want:
            raise StoreError(f"{self.name} v{n}: sha256 mismatch")
        return json.loads(data), want

    def init(self, doc, day_label="init"):
        """v0: written once. Refuses if any version exists."""
        if self.versions():
            raise StoreError(f"{self.name} already initialised (versions {self.versions()[:3]}...)")
        doc = {**doc, "version": 0, "parent_version": None, "written_by": "init", "day_label": day_label,
               "written_at": now()}
        return self._create(0, doc)

    def read_head(self):
        """Returns (doc, version, sha, repaired). The edge S0 → S1: HEAD names version N, v{N} verifies."""
        head_p = self.root / "HEAD"
        vs = self.versions()
        if not vs:
            raise StoreError(f"{self.name}: no versions (run `init` first)")
        newest_ok = None
        for n in reversed(vs):
            try:
                doc, sha = self.load_version(n)
                newest_ok = (doc, n, sha)
                break
            except StoreError:
                continue
        if newest_ok is None:
            raise StoreError(f"{self.name}: no version verifies")
        repaired = False
        try:
            head = json.loads(head_p.read_text())
            if head.get("version") != newest_ok[1] or head.get("sha256") != newest_ok[2]:
                repaired = True
        except (OSError, ValueError):
            repaired = True
        if repaired:
            self._write_head(newest_ok[1], newest_ok[2])
        return newest_ok[0], newest_ok[1], newest_ok[2], repaired

    def commit(self, doc, parent, writer, extra=None):
        """Write v{parent+1}. StaleWrite if it exists. Returns (version, sha)."""
        n = parent + 1
        doc = {**doc, **(extra or {}), "version": n, "parent_version": parent, "written_by": writer,
               "written_at": now()}
        try:
            return self._create(n, doc)
        except FileExistsError:
            found = max(self.versions())
            raise StaleWrite(self.name, parent, found) from None

    def _create(self, n, doc):
        self.vdir.mkdir(parents=True, exist_ok=True)
        p = self.path(n)
        self._check_write(p)
        data = dumps(doc)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)  # the commit point
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        sha = sha256(data)
        (self.vdir / f"v{n}.sha256").write_text(sha + "\n")
        self._write_head(n, sha)
        return n, sha

    def _write_head(self, n, sha):
        head_p = self.root / "HEAD"
        tmp = self.root / f".HEAD.{os.getpid()}.{n}.tmp"
        self._check_write(tmp)
        tmp.write_text(json.dumps({"version": n, "sha256": sha}) + "\n")
        os.replace(tmp, head_p)


def naive_write(path, doc):
    """DEMONSTRATION ONLY (PREMORTEM.md): read-append-overwrite with no version check. Not used by the agent."""
    Path(path).write_bytes(dumps(doc))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
