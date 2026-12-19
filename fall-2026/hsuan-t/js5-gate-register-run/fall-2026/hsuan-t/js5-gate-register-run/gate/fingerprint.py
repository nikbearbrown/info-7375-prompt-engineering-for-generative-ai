#!/usr/bin/env python3
"""Shortlist fingerprint, exactly as APPROVAL.md `## Fingerprint rule` says.

Usage: python fall-2026/hsuan-t/js5-gate-register-run/gate/fingerprint.py <shortlist.json>
Prints one SHA-256 hex digest. Exit 0 on success, 2 when the file cannot be read.

Each posting is reduced to board, posting id, URL, title, location and the SHA-256 of its text
after HTML removal (the JS4 shortlist stores no text, so that is the hash of ""); postings are
sorted by (board, posting id) and written one compact JSON object per line. Every other field
(verdict, summary, claims and their review notes) is outside the rule and does not count.
"""

import hashlib
import html
import json
import re
import sys
from pathlib import Path

TEXT_FIELDS = ("text", "content", "description")


def strip_html(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def reduce_posting(posting: dict) -> dict:
    text = next((posting[k] for k in TEXT_FIELDS if isinstance(posting.get(k), str)), "")
    return {
        "board": str(posting.get("board", "")),
        "posting_id": str(posting.get("posting_id", "")),
        "url": str(posting.get("url", "")),
        "title": str(posting.get("title", "")),
        "location": str(posting.get("location", "")),
        "text_sha256": hashlib.sha256(strip_html(text).encode("utf-8")).hexdigest(),
    }


def fingerprint_postings(postings: list[dict]) -> str:
    reduced = sorted((reduce_posting(p) for p in postings), key=lambda r: (r["board"], r["posting_id"]))
    lines = [json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False) for r in reduced]
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def fingerprint_file(path: Path) -> str:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return fingerprint_postings(data["postings"])


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: fingerprint.py <shortlist.json>", file=sys.stderr)
        return 2
    try:
        print(fingerprint_file(Path(argv[1])))
    except (OSError, ValueError, KeyError, TypeError) as err:
        print(f"cannot fingerprint {argv[1]}: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
