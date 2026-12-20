"""Packet integrity: the ten documents exist, every relative link resolves, and every link's anchor
text (the claim) appears in the target, plus a list of places still waiting for me.

    python3 -m optc.packet_check            # exit 0 only if all links hold and nothing is left to write

A link is a claim. For each [text](target#anchor) in a packet file this checks that the target file
exists and, when there is an #anchor, that a heading with that anchor exists. It does NOT check
that the target *says* what the sentence around the link claims: that is a human read (SIGNOFF.md).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from . import common

TEN = ["brief", "data-boundary", "action-surface-map", "plan", "gates", "premortem", "evidence", "artifact",
       "audit-note", "transfer-reflection"]
TOP = ["README.md", "CONTRACT.md", "CONTROLLED-FAILURE.md", "SIGNOFF.md", "SOURCES.md", "FRICTIONAL.md",
       "STRANGER-RUN.md", "DEMO.md"]
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def slug(h: str) -> str:
    h = re.sub(r"[`*_]", "", h.strip().lower())
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


def anchors(p: Path) -> set:
    return {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.*)$", p.read_text(encoding="utf-8"), re.M)}


def main() -> int:
    files = [common.ROOT / "packet" / f"{n}.md" for n in TEN] + [common.ROOT / t for t in TOP]
    problems, todo, n_links = [], [], 0
    for f in files:
        if not f.exists():
            problems.append(f"missing: {f.relative_to(common.ROOT)}")
            continue
        text = f.read_text(encoding="utf-8")
        for i, line in enumerate(text.splitlines(), 1):
            if "SALONI-WRITES" in line:
                todo.append(f"{f.relative_to(common.ROOT)}:{i}")
        for m in LINK.finditer(text):
            target = m.group(2)
            if re.match(r"https?://|mailto:", target):
                continue
            n_links += 1
            path, _, anchor = target.partition("#")
            tp = (f.parent / path).resolve() if path else f
            if not tp.exists():
                problems.append(f"{f.relative_to(common.ROOT)}: broken link -> {target}")
            elif anchor and tp.suffix == ".md" and anchor not in anchors(tp):
                problems.append(f"{f.relative_to(common.ROOT)}: anchor not found -> {target}")
    print(f"{len(files)} files, {n_links} relative links checked")
    for p in problems:
        print("PROBLEM", p)
    print(f"{len(todo)} place(s) still marked SALONI-WRITES:")
    for t in todo:
        print("  ", t)
    return 0 if not problems and not todo else 1


if __name__ == "__main__":
    sys.exit(main())
