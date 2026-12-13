#!/usr/bin/env python3
"""Check every relative link in this project's Markdown files (Chapter 15: "a link is a claim").

Standard library only; it imports none of this project's modules.
    python3 link_check.py            check the default documents (below); exit 1 if any link is broken
    python3 link_check.py --list     also print every link with its text, for reading each target by eye

For each [text](target) link it checks:
  - the target file or folder exists (relative to the linking file);
  - a #heading anchor matches a heading in the target Markdown file (GitHub's slug rules, simplified);
  - a #L<n> or #L<n>-L<m> anchor is within the target file's line count.
Web links (http, https, mailto) are listed but not fetched: this check makes no request.
What it cannot check: whether the target SAYS what the link's sentence claims. That is read by eye, using --list,
and, for the report's claims, checked by claim_graph_check.py against exact values.
Written by Claude Code on 2026-12-13.
"""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP_DIRS = {"runs", "memory", "demo", "local-only", "__pycache__"}
LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def slug(text):
    text = re.sub(r"`|\*|_(?=\w)|(?<=\w)_", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(md):
    out, in_code = set(), False
    for line in md.splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        m = None if in_code else HEADING.match(line)
        if m:
            s = slug(m.group(2))
            n = 0
            while (s if n == 0 else f"{s}-{n}") in out:
                n += 1
            out.add(s if n == 0 else f"{s}-{n}")
    return out


def documents(root=HERE):
    return sorted(p for p in Path(root).rglob("*.md") if not (set(p.relative_to(root).parts[:-1]) & SKIP_DIRS))


def check_file(path):
    """[(line, text, target, ok, why)] for every link in one Markdown file (fenced code is skipped)."""
    res, in_code = [], False
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        for m in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
            text, target = m.group(1), m.group(2)
            if re.match(r"(https?|mailto):", target):
                res.append((n, text, target, True, "web link (not fetched)"))
                continue
            file_part, _, anchor = target.partition("#")
            dest = (Path(path).parent / file_part).resolve() if file_part else Path(path).resolve()
            if not dest.exists():
                res.append((n, text, target, False, "target does not exist"))
                continue
            if anchor:
                lm = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
                if lm and dest.is_file():
                    count = len(dest.read_text(encoding="utf-8", errors="replace").splitlines())
                    hi = int(lm.group(2) or lm.group(1))
                    if hi > count:
                        res.append((n, text, target, False, f"line anchor past the end ({count} lines)"))
                        continue
                elif dest.suffix == ".md" and dest.is_file():
                    if anchor not in anchors(dest.read_text(encoding="utf-8")):
                        res.append((n, text, target, False, f"no heading #{anchor} in the target"))
                        continue
            res.append((n, text, target, True, "exists" + (f", #{anchor} found" if anchor else "")))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check relative links in Markdown files.")
    ap.add_argument("files", nargs="*", help="Markdown files (default: every .md here, except runs/, memory/, demo/)")
    ap.add_argument("--list", action="store_true", help="print every link, not only broken ones")
    a = ap.parse_args(argv)
    files = [Path(f).resolve() for f in a.files] or documents()
    total = broken = 0
    for f in files:
        for n, text, target, ok, why in check_file(f):
            total += 1
            broken += not ok
            if a.list or not ok:
                rel = f.relative_to(HERE) if HERE in f.parents else f
                print(f"{'OK    ' if ok else 'BROKEN'} {rel}:{n}  [{text[:60]}]({target})  {why}")
    print(f"\n{len(files)} files, {total} links, {broken} broken")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
