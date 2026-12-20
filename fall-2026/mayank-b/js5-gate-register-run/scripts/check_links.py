"""Every relative Markdown link in the JS5 docs must resolve to an existing file or folder (a link is a claim;
this checks that the target exists and, for #anchors, that the heading exists — what the target SAYS was checked by reading, see packet/audit-note.md).

  python3 -I scripts/check_links.py
"""
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
bad, n = [], 0
for md in sorted(list(R.glob("*.md")) + list(R.glob("packet/*.md")) + list(R.glob("claims/*.md")) + list(R.glob("notes/*.md"))):
    for m in LINK.finditer(md.read_text()):
        target = m.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        n += 1
        path = (md.parent / target.split("#")[0]).resolve()
        if not path.exists():
            bad.append(f"{md.relative_to(R)} -> {target}")
        elif "#" in target and path.suffix == ".md":
            frag = target.split("#", 1)[1]
            slugs = {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
                     for h in re.findall(r"^#+\s+(.*)$", path.read_text(), re.M)}
            if frag not in slugs:
                bad.append(f"{md.relative_to(R)} -> {target} (no heading #{frag})")
print(f"{n} relative links checked, {len(bad)} broken")
print("\n".join(bad))
sys.exit(1 if bad else 0)
