"""Instruction-like posting text: a tripwire for the report (PLAN.md s4).

Patterns come from config/injection_patterns.json and are matched as
case-insensitive plain substrings (not regex) after whitespace is collapsed,
against the title and the plain-text body. This module only returns flags.
It has no side effects: it never edits, skips, or acts on a posting. The
protection is structural (posting text is never executed and the Claude
subprocess has no tools); this flag is only a signal.
"""

import json
import re
from pathlib import Path

from agent import policy

PATTERNS_PATH = Path("config") / "injection_patterns.json"


def load_patterns(root=policy.ROOT, path=PATTERNS_PATH):
    doc = json.loads(policy.read_bytes(path, root).decode("utf-8"))
    patterns = doc.get("patterns")
    if (not isinstance(patterns, list) or not patterns
            or not all(isinstance(p, str) and p.strip() for p in patterns)):
        raise ValueError(f"{path}: patterns must be a non-empty list of "
                         f"non-empty strings")
    return [p for p in patterns]


def _norm(text):
    return re.sub(r"\s+", " ", text or "").casefold()


def scan_text(text, patterns):
    """Patterns found in text, in config order."""
    hay = _norm(text)
    return [p for p in patterns if _norm(p).strip() in hay]


def scan_posting(posting, patterns):
    text = f"{posting.get('title', '')}\n{posting.get('body_text', '')}"
    return scan_text(text, patterns)


def flag_postings(postings, patterns):
    """{posting_id: [patterns]} for flagged postings only."""
    flags = {}
    for posting in postings:
        hits = scan_posting(posting, patterns)
        if hits:
            flags[posting["id"]] = hits
    return flags
