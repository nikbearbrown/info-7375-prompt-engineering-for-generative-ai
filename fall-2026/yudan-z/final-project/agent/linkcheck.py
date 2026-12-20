"""A link is a claim. For every link in packet/*.md of the form

    - [label](target#anchor) — "quoted text"

open the target, check it exists, that the anchor is a heading in it (GitHub's slug rule), and that the quoted
text occurs in it. Writes runs/terminal/linkcheck.txt.

python -m agent.linkcheck
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r'\[([^\]]+)\]\(([^)#\s]+)(#[^)\s]+)?\)(?:\s*—\s*"(.*)"\s*)?$')


def slug(h):
    s = h.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def main():
    lines, bad, n = [], 0, 0
    for f in sorted(glob.glob(os.path.join(ROOT, "packet", "*.md"))):
        for i, line in enumerate(open(f, encoding="utf-8"), 1):
            m = LINK.search(line.rstrip())
            if not m:
                continue
            n += 1
            label, target, anchor, quote = m.groups()
            path = os.path.normpath(os.path.join(os.path.dirname(f), target))
            where = f"{os.path.basename(f)}:{i}"
            problems = []
            if not os.path.exists(path):
                problems.append(f"target missing: {target}")
            else:
                text = open(path, encoding="utf-8").read()
                if anchor:
                    heads = {slug(h) for h in re.findall(r"^#+\s+(.*)$", text, re.M)}
                    if anchor[1:] not in heads:
                        problems.append(f"anchor {anchor} is not a heading in {target}")
                if quote is None:
                    problems.append("no quoted text: the link says nothing checkable")
                else:
                    q = quote.replace('\\"', '"')
                    if q not in text:
                        problems.append(f'quoted text not found in {target}: "{q}"')
            status = "OK " if not problems else "BAD"
            bad += bool(problems)
            lines.append(f"{status} {where:28} [{label}] -> {target}{anchor or ''}" + ("" if not problems else "  !! " + "; ".join(problems)))
    lines.append(f"{n} links, {bad} bad")
    out = "\n".join(lines)
    os.makedirs(os.path.join(ROOT, "runs", "terminal"), exist_ok=True)
    open(os.path.join(ROOT, "runs", "terminal", "linkcheck.txt"), "w", encoding="utf-8").write(out + "\n")
    print(out)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
