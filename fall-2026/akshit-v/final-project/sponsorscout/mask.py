"""CONTRACT §6 (Personal data): SponsorScout's own outputs never repeat a contact detail.

Raw board and SEC responses are saved byte for byte and are NOT scanned (they are public and bound to their
SHA-256). Everything SponsorScout writes itself is masked, and the scan fails the build if a pattern gets through.
"""
import re
from pathlib import Path

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w-])(?:\+?1[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?![\w-])")
EMAIL_MASK, PHONE_MASK = "[email removed]", "[phone removed]"

# Directories under a run that hold published raw responses (excluded from the scan by design).
RAW_DIRS = ("raw",)
# The run's copy of the fictional persona: an input kept byte for byte because G0 binds its SHA-256.
INPUT_COPIES = ("persona.json",)


def mask(text: str) -> str:
    return PHONE.sub(PHONE_MASK, EMAIL.sub(EMAIL_MASK, text or ""))


def find(text: str) -> list:
    return [m.group(0) for m in EMAIL.finditer(text or "")] + [m.group(0) for m in PHONE.finditer(text or "")]


def scan_paths(paths) -> list:
    """[(path, hit)] for every email or phone pattern found in the given files (recursing into directories,
    skipping raw/ directories)."""
    hits = []
    for p in paths:
        p = Path(p)
        files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()
                                          and not any(part in RAW_DIRS for part in f.relative_to(p).parts)
                                          and f.name not in INPUT_COPIES]
        for f in files:
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            hits += [(str(f), h) for h in find(text)]
    return hits
