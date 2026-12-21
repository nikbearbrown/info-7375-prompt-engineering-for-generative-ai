"""Link checker for the INFO 7375 packet, offline: every relative link in README.md and in
packet/ (raw evidence apart) must name a file or folder in the repository, and a #anchor must
name a heading of the Markdown file it points to. External links are listed, not fetched.

    python3 scripts/check_links.py          # exit 1 when a link is broken

Links inside fenced code blocks and inline code are not links. Anchors follow GitHub's heading
ids: lower case, punctuation other than "-" and "_" dropped, spaces as "-", and "-1", "-2" on
repeats."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")
CODE = re.compile(r"`[^`]*`")
EXTERNAL = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def files(root: Path) -> list[Path]:
    out = [root / "README.md"] if (root / "README.md").is_file() else []
    raw = root / "packet" / "evidence" / "raw"
    out += [p for p in sorted((root / "packet").rglob("*.md")) if raw not in p.parents]
    return out


def anchors(path: Path) -> set[str]:
    seen: dict[str, int] = {}
    out: set[str] = set()
    fenced = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if fenced or not m:
            continue
        text = re.sub(r"[`*]|\[([^\]]*)\]\([^)]*\)", r"\1", m.group(1))
        slug = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        out.add(slug if n == 0 else f"{slug}-{n}")
    return out


def links(path: Path) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            out += [(number, m.group(1)) for m in LINK.finditer(CODE.sub("", line))]
    return out


def check(root: Path) -> tuple[list[str], list[str]]:
    """(broken links, external links), each as "file:line: target"."""
    broken: list[str] = []
    external: list[str] = []
    for path in files(root):
        rel = path.relative_to(root).as_posix()
        for number, target in links(path):
            where = f"{rel}:{number}: {target}"
            if EXTERNAL.match(target):
                external.append(where)
                continue
            name, _, anchor = target.partition("#")
            dest = (path.parent / name if name else path).resolve()
            top = root.resolve()
            if not dest.exists():
                broken.append(f"{where}: no such file")
            elif top not in dest.parents and dest != top:
                broken.append(f"{where}: outside the repository")
            elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                broken.append(f"{where}: no heading with this anchor")
    return broken, external


def main() -> int:
    broken, external = check(ROOT)
    checked = files(ROOT)
    count = sum(len(links(p)) for p in checked)
    names = ", ".join(p.relative_to(ROOT).as_posix() for p in checked)
    print(f"Checked {count} links in {len(checked)} files: {names}")
    print(f"External links, listed and not fetched: {len(external)}")
    for line in external:
        print(f"  {line}")
    print(f"Broken links: {len(broken)}")
    for line in broken:
        print(f"  {line}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
