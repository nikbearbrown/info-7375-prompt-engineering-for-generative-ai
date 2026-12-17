# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 4 and 8.10,
# packet/DATA-BOUNDARY.md section 8, evaluation/SPLIT-FREEZE.md and tests/test_manifest.py (commit 7aff12fd).
"""Frozen dataset and split hashes (config/manifest.json), checked before any real run.

The manifest never holds reference labels (PLAN.md 8.10). verify() reads only the files it is given, so a dev
run checks the slim file and dev.csv and never touches heldout.csv.
"""

import hashlib
import json
import pathlib
import re

DEFAULT_PATH = pathlib.Path(__file__).resolve().parent.parent / "config" / "manifest.json"
REQUIRED = ("slim_sha256", "dev_sha256", "heldout_sha256")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class ManifestError(Exception):
    """The manifest or a checked file is missing, malformed or does not match."""


def sha256_file(path, block=1 << 20):
    """SHA-256 of a file's bytes, streamed (the slim file is large)."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(block), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path=DEFAULT_PATH):
    """The manifest values; ManifestError if a required value is missing or malformed, or labels appear."""
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ManifestError(f"manifest unreadable: {error}") from None
    if not isinstance(data, dict):
        raise ManifestError("manifest must be a JSON object")
    labelled = [key for key in data if "label" in key.casefold()]
    if labelled:
        raise ManifestError(f"the manifest must not include reference labels: {labelled}")
    for key in REQUIRED:
        value = data.get(key)
        if not isinstance(value, str) or not _HEX64.match(value):
            raise ManifestError(f"{key} must be 64 lowercase hexadecimal characters")
    return data


def verify(values, files):
    """Check each given file against values[<name>_sha256]; returns {name: sha256}."""
    checked = {}
    for name, path in files.items():
        key = f"{name}_sha256"
        if key not in REQUIRED:
            raise ManifestError(f"unknown manifest entry: {name!r}")
        try:
            digest = sha256_file(path)
        except OSError as error:
            raise ManifestError(f"{name} file unreadable: {error}") from None
        if digest != values.get(key):
            raise ManifestError(f"{name} file SHA-256 does not match the manifest")
        checked[name] = digest
    return checked
