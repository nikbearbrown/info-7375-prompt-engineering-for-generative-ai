"""Check that every relative Markdown link in the given files points at a file or folder that exists,
and that a #heading anchor matches a heading in the target. It cannot check that the target says
what the link claims; a person still opens each one.

  python -m checker.linkcheck packet/*.md README.md
"""
import os
import re
import sys

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def anchor(heading):
    h = heading.strip().lower()
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


def check(path):
    bad = []
    text = open(path).read()
    for target in LINK.findall(text):
        if re.match(r"^[a-z]+:", target):
            continue  # external URL: not checked here
        file_part, _, frag = target.partition("#")
        full = os.path.normpath(os.path.join(os.path.dirname(path), file_part)) if file_part else path
        if not os.path.exists(full):
            bad.append(f"{path}: {target} -> missing")
        elif frag and os.path.isfile(full):
            heads = {anchor(m) for m in re.findall(r"^#+\s+(.*)$", open(full).read(), re.M)}
            if frag not in heads:
                bad.append(f"{path}: {target} -> no heading #{frag}")
    return bad


def main(paths):
    bad = [b for p in paths for b in check(p)]
    print("\n".join(bad) if bad else f"all links resolve in {len(paths)} files")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
