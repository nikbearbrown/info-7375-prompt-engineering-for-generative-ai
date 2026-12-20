"""Check the relative links in this folder's Markdown files.

WRITTEN BY CLAUDE CODE on 2026-12-19, for the saved documentation-link check (packet/evidence.md section 6).

Usage, from the final-project folder:  python3 -B verification/check_links.py

Which files: the Markdown files git would commit here (tracked, plus untracked files that are not ignored), from
`git ls-files --cached --others --exclude-standard`. The verbatim review response is skipped: it is the reviewer's
text, kept unchanged.

What it checks, for every [text](target) outside fenced code blocks:
  - a relative target must exist on disk (a file or a folder; targets outside this folder are allowed);
  - an anchor (#...) on a Markdown target, or on the same file, must match a heading of that file, using GitHub's
    rule: lower case, punctuation other than hyphens and underscores removed, spaces turned into hyphens, and -1,
    -2 ... added to repeated headings.
It does not follow http(s) or mailto links, and it reads no network. Exit 0 if every link holds, 1 otherwise.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SKIP = {"review/independent-review-2026-12-19.response.md"}
LINK = re.compile(r"\]\(([^)\s]+)\)")


def markdown_files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", "*.md"],
                         cwd=HERE, capture_output=True, text=True, check=True).stdout
    return sorted(f for f in out.splitlines() if f and f not in SKIP and (HERE / f).is_file())


def outside_fences(text):
    lines, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(line)
    return lines


def slug(heading):
    s = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return s.replace(" ", "-")


def anchors(path):
    seen, result = {}, set()
    for line in outside_fences(path.read_text(encoding="utf-8")):
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m.group(1))     # a link in a heading: its text only
            base = slug(re.sub(r"[*`]", "", text))
            n = seen.get(base, 0)
            result.add(base if n == 0 else f"{base}-{n}")
            seen[base] = n + 1
    return result


def main():
    files, links, broken = markdown_files(), 0, []
    for rel in files:
        src = HERE / rel
        for line in outside_fences(src.read_text(encoding="utf-8")):
            for target in LINK.findall(line):
                if re.match(r"(https?:|mailto:)", target):
                    continue
                links += 1
                path_part, _, anchor = target.partition("#")
                dest = (src.parent / path_part).resolve() if path_part else src
                if not dest.exists():
                    broken.append(f"{rel}: {target}: no such file or folder")
                elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                    broken.append(f"{rel}: {target}: no heading with that anchor")
    for b in broken:
        print("BROKEN  " + b)
    print(f"Markdown files checked: {len(files)}; relative links: {links}; broken: {len(broken)}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
