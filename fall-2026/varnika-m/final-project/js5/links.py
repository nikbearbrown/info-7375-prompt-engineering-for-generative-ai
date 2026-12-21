"""Every relative link in this folder's Markdown files must point to a file or folder that exists.

    python3 -m js5.links          # exit 1 if any link is broken

This checks that a target exists, not that it says what the link says. That part was done by reading each target
(packet/09-audit-note.md says who read what).
"""

import re
import sys
from pathlib import Path

from js5.common import ROOT

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def broken(root=ROOT):
    out, count = [], 0
    for md in sorted(Path(root).rglob("*.md")):
        if "seeded" in md.parts:
            continue
        for target in LINK.findall(md.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            count += 1
            path = (md.parent / target.split("#")[0]).resolve()
            if not path.exists():
                out.append("%s -> %s" % (md.relative_to(root), target))
    return out, count


def main():
    bad, count = broken()
    for line in bad:
        print("BROKEN", line)
    print("%d relative links checked, %d broken" % (count, len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
