"""Checks every link in the repo's Markdown files that points inside the repo.

Usage, from the repo root:

    python3 tools/check_links.py            # every tracked .md file
    python3 tools/check_links.py packet     # only files under packet/ (any path prefix)

For each [text](target) whose target is not a web address or a mail link, it checks that the target file or folder
exists (relative to the file the link is in), and that a #anchor names a heading in the target, slugged the way
GitHub slugs headings. Links inside code blocks and inline code are skipped. Web links are listed by count, never
fetched.

What it cannot check: that the target says what the link says. Chapter 15 calls a link a claim; this tool proves only
that the target is there. Whether a link's target says what the link claims was read by hand for a dated sample
(packet/evidence.md, "Links opened and read", says by whom and when).

Without git (an unpacked zip, for example) it checks every .md file under the repo's folder instead of the tracked ones.

Exit 0: every inside link resolves. Exit 1: at least one does not.
"""

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent
LINK = re.compile(r"(?<!!)\[(?:[^\]\[]|\[[^\]]*\])*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^\s*(```|~~~)")


SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}


def tracked_markdown(prefixes: list) -> list:
    try:
        names = subprocess.run(["git", "ls-files", "-z", "*.md"], cwd=REPO, capture_output=True, text=True,
                               check=True).stdout.split("\0")
        names = [n for n in names if n]
    except (OSError, subprocess.CalledProcessError):
        # No git here (an unpacked zip): every .md file under the folder, outside caches.
        names = sorted(path.relative_to(REPO).as_posix() for path in REPO.rglob("*.md")
                       if not SKIP_DIRS.intersection(path.relative_to(REPO).parts))
    return [REPO / n for n in names if not prefixes or any(n.startswith(p) for p in prefixes)]


def slug(heading: str) -> str:
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> set:
    found, counts, fenced = set(), {}, False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        heading = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if heading and not fenced:
            base = slug(heading.group(1))
            n = counts.get(base, 0)
            found.add(base if n == 0 else f"{base}-{n}")
            counts[base] = n + 1
    return found


def links(path: Path):
    fenced = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            yield number, target


def check(path: Path) -> tuple:
    problems, inside, web = [], 0, 0
    for number, target in links(path):
        if re.match(r"^(https?:|mailto:)", target):
            web += 1
            continue
        inside += 1
        file_part, _, anchor = target.partition("#")
        dest = path if not file_part else (path.parent / unquote(file_part)).resolve()
        where = f"{path.relative_to(REPO)}:{number}"
        if not dest.exists():
            problems.append(f"{where}: {target}: no such file")
        elif REPO not in dest.parents and dest != REPO:
            problems.append(f"{where}: {target}: points outside the repo")
        elif anchor and dest.suffix == ".md" and anchor.lower() not in anchors(dest):
            problems.append(f"{where}: {target}: no heading #{anchor} in {dest.relative_to(REPO)}")
    return problems, inside, web


def main(argv: list) -> int:
    files = tracked_markdown(argv)
    problems, inside, web = [], 0, 0
    for path in files:
        p, i, w = check(path)
        problems += p
        inside += i
        web += w
    for line in problems:
        print("FAIL ", line)
    print(f"{len(files)} file(s), {inside} inside link(s), {len(problems)} broken; {web} web link(s) not fetched.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
