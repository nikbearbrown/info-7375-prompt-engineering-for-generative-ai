"""Structural check of the packet: Chapter 15's validate_packet
(lessons/15-supervised-capstone/code/main.py), extended by Claude Code for JS5 on 2026-12-10
(commit 41098bdf) and carried here on 2026-12-17, changing only this docstring.

Kept from the chapter: the ten artifact names, each a Markdown file that must exist inside the
packet (a symbolic link that resolves outside it fails) and hold at least 40 characters.
Added: a heading with nothing under it fails, so a skeleton of headings cannot pass. A
heading counts as filled when text, or a deeper subsection, follows it before the next
heading of the same or a higher level. Lines inside ``` code blocks are never headings.

This reads structure only. A long meaningless file passes (Chapter 15's Practice Lab), so a
person still has to judge the evidence, the authority behind each decision and the
understanding the packet shows. Links are checked separately, by checks/packet_links.py.

This script imports only the standard library.

Usage (from the final-project folder):  python3 -I checks/validate_packet.py packet
Exit 0: structurally complete. Exit 1: at least one issue. Exit 2: a usage error."""

import re
import sys
from pathlib import Path

ARTIFACTS = ("brief", "data-boundary", "action-surface-map", "plan", "gates",
             "pre-mortem", "evidence", "artifact", "audit-note", "transfer-reflection")
MINIMUM_CHARACTERS = 40

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_FENCE = re.compile(r"^\s*```")


def empty_sections(text):
    """Titles of headings with nothing under them."""
    items, in_fence = [], False
    for line in text.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
        heading = None if in_fence else _HEADING.match(line)
        if heading:
            items.append((len(heading.group(1)), heading.group(2)))
        elif line.strip():
            items.append(None)
    empty = []
    for index, item in enumerate(items):
        if item is None:
            continue
        following = items[index + 1] if index + 1 < len(items) else "end"
        if following == "end" or (following is not None and following[0] <= item[0]):
            empty.append(item[1])
    return empty


def validate(folder):
    root = Path(folder).resolve()
    issues = []
    for name in ARTIFACTS:
        path = root / (name + ".md")
        if not path.resolve().is_relative_to(root):
            issues.append(f"{name}: outside packet")
        elif not path.is_file():
            issues.append(f"{name}: missing")
        else:
            text = path.read_text(encoding="utf-8")
            if len(text.strip()) < MINIMUM_CHARACTERS:
                issues.append(f"{name}: insufficient content")
            issues.extend(f"{name}: empty section '{title}'" for title in empty_sections(text))
    return issues


def main(argv):
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        print("usage: python3 -I checks/validate_packet.py PACKET_FOLDER", file=sys.stderr)
        return 2
    issues = validate(argv[1])
    for issue in issues:
        print("ISSUE", issue)
    print("structurally complete:", "no" if issues else "yes")
    print("human review: still required (the evidence, the authority behind each decision, "
          "and the understanding shown; Chapter 15)")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
