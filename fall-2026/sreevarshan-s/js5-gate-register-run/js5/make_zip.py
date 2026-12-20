"""Build the submission ZIP (Phase J).

    python3 -m js5.make_zip OUT.zip

Includes the repository's files, except: .git/, caches, *.pyc, .DS_Store, a PAUSE file and
approvals/*.json (real approval records are personal; the author adds them deliberately if wanted).
When .git exists, every included file must be tracked by git (read from .git/index without running
git) and have no uncommitted change in size, so the ZIP is the committed state. Refuses to build
if any file fails the privacy scan (e-mail address other than example.com/org, phone number,
credential-like or transcript/résumé file names). Phone numbers in the reserved
fictional range 555-0100 to 555-0199 (used by the synthetic test fixtures) are allowed. Entries are sorted with a fixed timestamp, so
the same tree gives the same ZIP bytes. OUT.zip must be outside the repository.
"""
from __future__ import annotations

import re
import struct
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".claude", ".venv", "venv"}
SKIP_NAMES = {".DS_Store", "PAUSE"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
PHONE = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
FICTIONAL_PHONE = re.compile(r"555[ .-]01[0-9]{2}\b")   # 555-0100..0199: reserved for fiction (test fixtures)
BAD_NAMES = (".env", ".pem", "id_rsa", "credentials", "cookies", "transcript", "resume", "résumé", ".key")
FIXED_TIME = (2026, 12, 7, 0, 0, 0)


def git_index(root: Path) -> dict[str, int] | None:
    """Tracked paths -> size from .git/index (versions 2-3). None if there is no readable index."""
    p = Path(root) / ".git" / "index"
    if not p.is_file():
        return None
    data = p.read_bytes()
    sig, version, count = struct.unpack(">4sLL", data[:12])
    if sig != b"DIRC" or version not in (2, 3):
        return None
    out, pos = {}, 12
    for _ in range(count):
        size = struct.unpack(">L", data[pos + 36:pos + 40])[0]
        flags = struct.unpack(">H", data[pos + 60:pos + 62])[0]
        ext = 2 if version == 3 and flags & 0x4000 else 0
        start = pos + 62 + ext
        end = data.index(b"\x00", start)
        out[data[start:end].decode("utf-8")] = size
        pos += ((62 + ext + (end - start) + 8) // 8) * 8   # entry padded with 1-8 NULs to a multiple of 8
    return out


def candidates(root: Path = REPO) -> list[str]:
    files = []
    for p in sorted(Path(root).rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or SKIP_DIRS & set(rel.parts) or p.name in SKIP_NAMES or p.suffix == ".pyc":
            continue
        if rel.parts[0] == "approvals" and p.suffix == ".json":
            continue
        files.append(rel.as_posix())
    return files


def problems(root: Path, files: list[str]) -> list[str]:
    out = []
    idx = git_index(root)
    for rel in files:
        p = Path(root) / rel
        if any(b in p.name.lower() for b in BAD_NAMES):
            out.append(f"{rel}: forbidden file name")
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in EMAIL.finditer(text):
            if not m.group(0).lower().endswith(("example.com", "example.org")):
                out.append(f"{rel}: e-mail address")
                break
        if any(not FICTIONAL_PHONE.search(m.group(0)) for m in PHONE.finditer(text)):
            out.append(f"{rel}: phone-number pattern")
        if idx is not None:
            if rel not in idx:
                out.append(f"{rel}: not tracked by git")
            elif idx[rel] != p.stat().st_size:
                out.append(f"{rel}: size differs from the committed index (uncommitted change?)")
    return out


def build(out: Path, root: Path = REPO) -> list[str]:
    out = Path(out).resolve()
    if out.is_relative_to(Path(root).resolve()):
        raise ValueError("write the ZIP outside the repository")
    files = candidates(root)
    bad = problems(root, files)
    if bad:
        raise ValueError("refusing to build:\n" + "\n".join(bad))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            info = zipfile.ZipInfo(f"eng_job_5/{rel}", FIXED_TIME)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, (Path(root) / rel).read_bytes())
    return files


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: python3 -m js5.make_zip OUT.zip", file=sys.stderr)
        return 2
    try:
        files = build(Path(args[0]))
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"{len(files)} files -> {args[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
