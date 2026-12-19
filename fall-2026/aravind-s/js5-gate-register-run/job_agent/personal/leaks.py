"""Proof that the repo holds none of the private folder (PERSONAL.md, Privacy). `private check` runs it, and so does
tests/test_personal_privacy.py when JOB_AGENT_PRIVATE_DIR names the private folder.

It walks every file in the repo's working tree, a superset of what git tracks and so of what a fresh clone holds
(skipping .git, .claude and caches), and reports, by file name and kind only, never a value:
1. a file that holds the private marker (privacy.MARKER), which every file private mode writes carries;
2. a file that is a byte-for-byte copy of a file in the private folder, other than a saved board answer (a private
   run's runs/<id>/boards/: the job system's public answer, which a course run can save byte for byte too);
3. a file outside runs/ and tests/fixtures/ that holds a posting link found in the private folder (an imported
   application's link, or a link from a private digest), unless the course's own saved answers under runs/ hold
   that link too: those boards' postings are public course data, and the course documents quote them.
Saved answers (.gz) are read uncompressed.
"""

from __future__ import annotations

import gzip
import hashlib
import os
import re
from pathlib import Path

from . import privacy

SKIP_DIRS = {".git", ".claude", "__pycache__", ".venv", "venv", ".pytest_cache", "scratch", "tmp"}
LINK_FREE = ("runs/", "tests/fixtures/")
MIN_COPY_BYTES = 64  # an empty or tiny file is not evidence of a copy
_LINK = re.compile(r"https?://[^\s\"'<>)\]|]+")


def repo_files(repo: Path) -> list:
    files = []
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        files += [Path(root) / name for name in names]
    return files


def private_needles(private: "privacy.PrivateDir") -> dict:
    """What the scan looks for: the SHA-256 of each private file, and every posting link the folder holds."""
    hashes, links = set(), set()
    root = Path(private.root)
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        parts = path.relative_to(root).parts
        if len(parts) >= 3 and parts[0] == privacy.RUNS and parts[2] == "boards":
            continue  # a saved board answer is public data, not private
        raw = path.read_bytes()
        if len(raw) >= MIN_COPY_BYTES:
            hashes.add(hashlib.sha256(raw).hexdigest())
        if path.suffix == ".json" and (path.parent.name == privacy.IMPORTS or path.name == "digest.json"):
            links.update(_links(raw.decode("utf-8", "replace")))
    return {"hashes": hashes, "links": links}


def scan(repo: Path, private: "privacy.PrivateDir") -> list:
    """Every problem found, as "<file>: <kind>". An empty list means the repo holds none of the private folder."""
    needles = private_needles(private)
    problems, course_links, texts = [], set(), []
    for path in repo_files(repo):
        rel = path.relative_to(repo).as_posix()
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if hashlib.sha256(raw).hexdigest() in needles["hashes"] and len(raw) >= MIN_COPY_BYTES:
            problems.append(f"{rel}: a copy of a file in the private folder")
        try:
            text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode("utf-8")
        except (OSError, EOFError, UnicodeDecodeError):
            continue
        if privacy.MARKER in text:
            problems.append(f"{rel}: holds the private marker")
        if rel.startswith(LINK_FREE):
            course_links.update(_links(text))
        else:
            texts.append((rel, text))
    private_only = needles["links"] - course_links
    for rel, text in texts:
        if _links(text) & private_only:
            problems.append(f"{rel}: holds a posting link from the private folder")
    return sorted(set(problems))


def _links(text: str) -> set:
    return {link.rstrip(".,;:") for link in _LINK.findall(text)}
