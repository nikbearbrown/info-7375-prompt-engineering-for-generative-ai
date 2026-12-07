"""JS4 local writes: only below the output root, never through a symlink, always atomic.

`write(root, rel, data)` writes a temp file in the destination folder, fsyncs it, then
os.replace()s it into place. `write(..., exclusive=True)` instead hard-links the temp file to
the destination, which fails if the destination already exists, so an immutable snapshot can
be created once and never overwritten. JS4 refuses to write into JS3's folder.
"""

import os
import secrets
import stat
from pathlib import Path

from . import PROJECT_DIR

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
JS3_DIR = (PROJECT_DIR.parent / "js3-filter-tool-score").resolve()


class OutsideRoot(Exception):
    pass


def resolve_root(root) -> Path:
    given = Path(os.path.abspath(root))
    if os.path.islink(given):
        raise OutsideRoot(f"output root {given} is a symlink")
    given.mkdir(parents=True, exist_ok=True)
    real = Path(os.path.realpath(given))
    if real == JS3_DIR or JS3_DIR in real.parents:
        raise OutsideRoot(f"output root {real} is inside JS3's folder; JS3 files are read-only inputs")
    return real


def dest_path(root: Path, rel) -> Path:
    rel = Path(rel)
    if rel.is_absolute():
        try:
            rel = rel.relative_to(root)
        except ValueError:
            raise OutsideRoot(f"{rel} is outside the output root {root}") from None
    if not rel.parts or ".." in rel.parts:
        raise OutsideRoot(f"refused path {str(rel)!r}")
    current = root
    for name in rel.parts[:-1]:
        current = current / name
        try:
            st = os.lstat(current)
        except FileNotFoundError:
            os.mkdir(current, 0o755)
            st = os.lstat(current)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            raise OutsideRoot(f"{current} is not a real directory")
    dest = current / rel.parts[-1]
    if os.path.islink(dest):
        raise OutsideRoot(f"{dest} is a symlink")
    return dest


def write(root: Path, rel, data: bytes, *, exclusive: bool = False, readonly: bool = False) -> Path:
    if not isinstance(data, bytes):
        raise TypeError("data must be bytes")
    dest = dest_path(root, rel)
    tmp = dest.parent / f".{dest.name}.{secrets.token_hex(6)}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC, 0o644)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if readonly:
            os.chmod(tmp, 0o444)
        if exclusive:
            os.link(tmp, dest)          # FileExistsError if the destination exists
            os.unlink(tmp)
        else:
            os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
    return dest


def rel(root: Path, path: Path) -> str:
    return str(Path(path).relative_to(root))
