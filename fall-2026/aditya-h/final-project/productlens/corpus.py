"""Frozen evidence corpus: loading with containment checks (data-boundary.md).

A scenario's sources live in corpus/<SID>/sources.json. Each source has one
verbatim excerpt of at most 25 words. Nothing here touches the network.
"""

import json
import re
from pathlib import Path

from .util import sha256_obj

SCENARIO_ID = re.compile(r"^S\d{2}$")
MAX_EXCERPT_WORDS = 25
REQUIRED_SOURCE_FIELDS = ("id", "publisher", "title", "url", "accessed", "excerpt")


class CorpusError(Exception):
    """The corpus is missing, malformed, or a path escaped the corpus root."""


def default_root():
    return Path(__file__).resolve().parent.parent / "corpus"


def _contained(root, path):
    try:
        return path.resolve().is_relative_to(root.resolve())
    except OSError:
        return False


def load_scenario(sid, root=None):
    """Return the scenario dict (feature, objective, sources). Refuses traversal and symlinks out."""
    root = Path(root) if root else default_root()
    if not SCENARIO_ID.match(str(sid)):
        raise CorpusError(f"invalid scenario id {sid!r}")
    path = root / sid / "sources.json"
    if not _contained(root, path):
        raise CorpusError(f"{sid}: corpus path escapes the corpus root")
    if not path.is_file():
        raise CorpusError(f"{sid}: no approved evidence (missing {path.name})")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CorpusError(f"{sid}: unreadable sources.json ({exc})") from exc
    problems = validate_scenario(data)
    if problems:
        raise CorpusError(f"{sid}: " + "; ".join(problems))
    return data


def validate_scenario(data):
    problems = []
    for key in ("scenario", "name", "feature", "objective", "sources"):
        if key not in data:
            problems.append(f"missing field {key}")
    sources = data.get("sources") or []
    if not sources:
        problems.append("no sources")
    seen = set()
    for src in sources:
        for key in REQUIRED_SOURCE_FIELDS:
            if not src.get(key):
                problems.append(f"source {src.get('id', '?')} missing {key}")
        if src.get("id") in seen:
            problems.append(f"duplicate source id {src.get('id')}")
        seen.add(src.get("id"))
        if len(str(src.get("excerpt", "")).split()) > MAX_EXCERPT_WORDS:
            problems.append(f"source {src.get('id')} excerpt over {MAX_EXCERPT_WORDS} words")
    return problems


PUBLIC_FIELDS = ("id", "publisher", "title", "url", "accessed", "excerpt", "caveat")
# What exports and Gate 1 show: the model-facing fields plus licence and attribution, so every reproduced excerpt
# carries the credit, notices and licence its terms require. Not sent to the model (prompts unchanged).
EXPORT_FIELDS = PUBLIC_FIELDS + ("license", "attribution")


def public_view(source, fields=PUBLIC_FIELDS):
    """The fields agents, the evaluator and the brief may see. `caveat` is included only when present."""
    return {k: source[k] for k in fields if source.get(k) is not None}


def source_fingerprint(source):
    """Hash of the parts of a source an approval covers, caveat included (T23)."""
    return sha256_obj({k: source.get(k) for k in EXPORT_FIELDS})


def list_scenarios(root=None):
    root = Path(root) if root else default_root()
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if SCENARIO_ID.match(p.name) and (p / "sources.json").is_file())
