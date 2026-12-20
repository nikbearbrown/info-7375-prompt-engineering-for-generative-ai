"""Check every relative link in the packet: the target file or folder exists, and a #section exists in it.
A link that resolves is not yet a link that holds: also open each target and read what it says.

  .venv/bin/python scripts/check_links.py"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def anchors(md: Path) -> set:
    return {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.*)$", md.read_text(), re.M)}


def main() -> int:
    files = sorted(list(ROOT.glob("*.md")) + list((ROOT / "docs").glob("*.md")))
    bad, total = [], 0
    for f in files:
        for target in LINK.findall(f.read_text()):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            total += 1
            path, _, anchor = target.partition("#")
            dest = (f.parent / path).resolve() if path else f
            if not dest.exists():
                bad.append(f"{f.relative_to(ROOT)}: missing target {target}")
            elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                bad.append(f"{f.relative_to(ROOT)}: no section #{anchor} in {path or f.name}")
    for b in bad:
        print("BROKEN  " + b)
    print(f"{total} relative links in {len(files)} files, {len(bad)} broken")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
