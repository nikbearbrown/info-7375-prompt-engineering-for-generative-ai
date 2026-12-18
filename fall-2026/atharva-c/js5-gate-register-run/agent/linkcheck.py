"""Open every link in the packet and confirm it says what the link says.

    python3 -m agent.linkcheck        # checks *.md here and in packet/; writes out/linkcheck.txt; exit 1 on any failure

For each relative Markdown link [text](path#anchor):
  1. the file exists;
  2. if there is an #anchor, the target has a heading with that GitHub-style slug;
  3. if the link is followed on the same line by  <!-- says: "phrase" -->,  the target
     contains that phrase (whitespace and Markdown emphasis ignored). This is the check
     that a link's claim about its target is true, not only that the target exists.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)((?:\s*<!--\s*says:\s*\"[^\"]+\"\s*-->)*)")
SAYS = re.compile(r"says:\s*\"([^\"]+)\"")
HEAD = re.compile(r"^#{1,6}\s+(.*)$", re.M)


def slug(h: str) -> str:
    h = re.sub(r"[`*_]", "", h.strip().lower())
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", s)).strip().lower()


def check_file(md: Path) -> list[tuple[str, bool, str]]:
    out = []
    text_md = md.read_text(encoding="utf-8")
    parsed = sum(len(SAYS.findall(m.group(3) or "")) for m in LINK.finditer(text_md))
    written = text_md.count("<!-- says:")
    if parsed != written:      # a says-note that did not parse would otherwise pass silently
        out.append((f"{md}: says-notes", False, f"{written} written, only {parsed} parsed (quote inside a phrase?)"))
    for m in LINK.finditer(text_md):
        target, says = m.group(2), SAYS.findall(m.group(3) or "")
        if re.match(r"^[a-z]+:", target):
            continue                                  # http(s), mailto: not opened here
        path, _, anchor = target.partition("#")
        dest = (md.parent / path).resolve() if path else md.resolve()
        label = f"{md}: [{m.group(1)[:40]}]({target})"
        if not dest.exists():
            out.append((label, False, "target does not exist"))
            continue
        if dest.is_dir():
            out.append((label, True, "directory exists"))
            continue
        text = dest.read_text(encoding="utf-8", errors="replace")
        if anchor and anchor not in {slug(h) for h in HEAD.findall(text)}:
            out.append((label, False, f"no heading #{anchor}"))
            continue
        missing = [s for s in says if norm(s) not in norm(text)]
        if missing:
            out.append((label, False, f"target does not say {missing}"))
        else:
            out.append((label, True, "ok" + (f", says {len(says)} phrase(s)" if says else "")))
    return out


def main() -> int:
    files = sorted(Path(".").glob("*.md")) + sorted(Path("packet").glob("*.md"))
    rows = [r for f in files for r in check_file(f)]
    bad = [r for r in rows if not r[1]]
    said = sum("says" in r[2] for r in rows)
    lines = [f"{len(rows)} links in {len(files)} files: {len(rows) - len(bad)} ok ({said} with a checked claim), {len(bad)} failed"]
    lines += [f"FAIL {l}: {why}" for l, ok, why in bad]
    lines += [f"ok   {l}: {why}" for l, ok, why in rows if ok]
    Path("out").mkdir(exist_ok=True)
    Path("out/linkcheck.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[: 1 + len(bad)]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
