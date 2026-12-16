"""Checks every relative link in the packet: the file exists, and the heading exists.

A link is a claim that its target says something. This script checks only the
mechanical half: that the target file is there and, for ``file.md#anchor``, that
the file has a heading with that GitHub anchor. Whether the target says what the
link says is a person's check.

Usage: uv run python scripts/check_links.py [--root PATH] [FILE.md ...]
(default: every ``packet/*.md``). Exit 1 if any link is broken.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    """GitHub's anchor for a Markdown heading."""
    s = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return s.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    """Every heading anchor in a Markdown file (outside code fences)."""
    out, fenced = set(), False
    for line in path.read_text().splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and (m := re.match(r"#{1,6}\s+(.*)", line)):
            out.add(slug(m.group(1)))
    return out


def broken(md: Path) -> list[str]:
    """The broken relative links in one Markdown file."""
    bad, fenced = [], False
    for n, line in enumerate(md.read_text().splitlines(), 1):
        if line.startswith("```"):
            fenced = not fenced
        if fenced:
            continue
        for target in LINK.findall(line):
            if re.match(r"[a-z]+:", target):  # http:, https:, mailto:
                continue
            file, _, anchor = target.partition("#")
            dest = (md.parent / file).resolve() if file else md
            if not dest.exists():
                bad.append(f"{md.name}:{n}: missing file {target}")
            elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                bad.append(f"{md.name}:{n}: no heading #{anchor} in {file or md.name}")
    return bad


def main(argv: list[str] | None = None) -> int:
    """Checks the given files (default: the packet); prints each broken link."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("files", nargs="*", type=Path)
    args = ap.parse_args(argv)
    files = args.files or sorted((args.root / "packet").glob("*.md"))
    bad = [b for f in files for b in broken(f)]
    total = sum(len(LINK.findall(f.read_text())) for f in files)
    for b in bad:
        print(b)
    print(f"{len(files)} files, {total} links, {len(bad)} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
