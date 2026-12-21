"""Check every relative Markdown link in the packet (docs/, README.md, SOURCES.md, failure/, audit/).

Why: the brief says "A link between documents is a claim." A link to a file that does not exist is
a claim that is false on its face. This script finds those; it cannot tell whether the target
*says* what the link claims, so it also prints every link for a person to open and read.
Run from final-project/:  python3 scripts/check_links.py
Exit 1 if any target is missing.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted([*ROOT.glob("docs/*.md"), ROOT / "README.md", ROOT / "SOURCES.md",
                *ROOT.glob("failure/*.md"), *ROOT.glob("audit/*.md")])
# [text](target) where target is not a URL and not a bare in-page anchor
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def main() -> int:
    missing, total = [], 0
    for f in FILES:
        for text, target in LINK.findall(f.read_text()):
            if re.match(r"[a-z]+://", target) or target.startswith("#"):
                continue
            total += 1
            path = (f.parent / target.split("#")[0]).resolve()
            ok = path.exists()
            print(f"{'ok     ' if ok else 'MISSING'} {f.relative_to(ROOT)} -> {target}  [{text}]")
            if not ok:
                missing.append((f, target))
    print(f"\n{total} relative links, {len(missing)} missing")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
