#!/usr/bin/env python3
"""Link checker for every .md file in the JS5 folder (C5).

Usage (from anywhere): python fall-2026/hsuan-t/js5-gate-register-run/check_links.py

A relative link `[text](path)` is broken when `path` (resolved from the file holding the link,
`#anchor` dropped) does not exist. Links starting with a scheme (`https:`) or `#` are skipped, and
so is anything inside a fenced code block.

In CLAIMS.md and docs/07-evidence.md every link must also be followed by a quote: the next
non-blank lines start with `> `, and their text (whitespace collapsed) must appear word for word
in the linked file. A missing quote, or a quote not found in the target, is a broken link too.

Prints one `BROKEN <file>:<line> -> <target>: <why>` line per problem, then `broken: N`.
Exit 0 when N is 0, else 1.
"""

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
QUOTED = ("CLAIMS.md", "docs/07-evidence.md")
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".venv", "node_modules"}


def squash(text: str) -> str:
    return " ".join(text.split())


def links_by_line(text: str) -> list[tuple[int, str]]:
    """(0-based line index, target) for each relative link outside fenced code blocks."""
    out, fenced = [], False
    for i, line in enumerate(text.splitlines()):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        for target in LINK.findall(line):
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            out.append((i, target))
    return out


def quote_after(lines: list[str], index: int) -> str | None:
    """The `> ` quote block that follows line `index`, or None when the next text is not one."""
    j = index + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    quote = []
    while j < len(lines) and lines[j].startswith("> "):
        quote.append(lines[j][2:])
        j += 1
    return squash(" ".join(quote)) if quote else None


def check_file(path: Path, folder: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    needs_quote = path.relative_to(folder).as_posix() in QUOTED
    problems = []
    for index, target in links_by_line(text):
        where = f"{path.relative_to(folder).as_posix()}:{index + 1} -> {target}"
        dest = Path(os.path.normpath(path.parent / target.split("#")[0]))
        if not dest.exists():
            problems.append(f"{where}: target does not exist")
            continue
        if not needs_quote:
            continue
        quote = quote_after(lines, index)
        if quote is None:
            problems.append(f"{where}: no '> ' quote line after the link")
        elif not dest.is_file():
            problems.append(f"{where}: a quoted link must point at a file")
        elif quote not in squash(dest.read_text(encoding="utf-8", errors="replace")):
            problems.append(f"{where}: quote not found in the target: {quote[:80]}")
    return problems


def markdown_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*.md") if not SKIP_DIRS.intersection(p.relative_to(folder).parts))


def scan(folder: Path) -> list[str]:
    problems = []
    for path in markdown_files(folder):
        problems.extend(check_file(path, folder))
    return problems


def main() -> int:
    problems = scan(HERE)
    for problem in problems:
        print(f"BROKEN {problem}")
    print(f"broken: {len(problems)}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
