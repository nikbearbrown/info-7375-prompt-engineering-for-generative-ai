"""Packet link checker: a link is a claim, so open every target and confirm it says what the link says.

    python -m agent5.linkcheck packet [--root .] [--out packet/LINK-CHECK.md]

For every Markdown link [text](target) in packet/*.md (not inside code, not in LINK-CHECK.md itself):
  - relative only: an http(s)/mailto link is reported "external: not opened" and is not ok;
  - the target must resolve inside --root and be an existing file;
  - "#L12" / "#L12-L20" must name existing lines; any other fragment on a .md target must be the
    GitHub slug of one of its headings;
  - every quoted part of the link text ("..." or “...”) must appear in the linked section, lines, or (no fragment) file,
    ignoring whitespace runs, "**" and backticks.
What it does not check: whether the quoted words mean what the packet says they mean. That stays a
reader's judgment. Standard library only; reads files, never the network.
"""
import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

OWN_OUTPUT = "LINK-CHECK.md"
LINK = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^()\s]+)\)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LINE_FRAG = re.compile(r"^L(\d+)(?:-L(\d+))?$")


def _norm(text):
    return re.sub(r"\s+", " ", text.replace("**", "").replace("`", "")).strip()


def slug(heading):
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def headings(lines):
    """[(slug, level, line index)] in order, with GitHub's -1, -2 suffixes for repeats."""
    out, seen, fence = [], {}, False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else HEADING.match(line)
        if not m:
            continue
        base = slug(m.group(2))
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append((base if n == 0 else f"{base}-{n}", len(m.group(1)), i))
    return out


def _links(text):
    """(line number, link text, target) outside code fences and inline code."""
    fence = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        for m in LINK.finditer(INLINE_CODE.sub("", line)):
            yield n, m.group(1), m.group(2)


QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”')


def _quoted(text):
    """Every quoted part of a link label: 'DOC: "a" and “b”' -> ["a", "b"]."""
    return [a or b for a, b in QUOTED.findall(text)]


def _one(src, label, target, root):
    if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
        return False, "external: not opened"
    path_part, _, frag = target.partition("#")
    path = (src.parent / path_part).resolve() if path_part else src.resolve()
    if not path.is_relative_to(root.resolve()):
        return False, "outside the folder"
    if not path.is_file():
        return False, "missing file"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    scope, where = lines, "file"
    if frag:
        m = LINE_FRAG.match(frag)
        if m:
            a, b = int(m.group(1)), int(m.group(2) or m.group(1))
            if not (1 <= a <= b <= len(lines)):
                return False, f"no line {frag} (file has {len(lines)} lines)"
            scope, where = lines[a - 1:b], f"lines {frag}"
        elif path.suffix.lower() == ".md":
            hs = headings(lines)
            hit = [(lvl, i) for s, lvl, i in hs if s == frag]
            if not hit:
                return False, f"no heading with anchor #{frag}"
            lvl, start = hit[0]
            end = next((i for _, l2, i in hs if i > start and l2 <= lvl), len(lines))
            scope, where = lines[start:end], f"section #{frag}"
        else:
            return False, f"fragment #{frag} on a non-Markdown file is not a line anchor"
    body = _norm("\n".join(scope))
    quotes = _quoted(label)
    missing = [q for q in quotes if _norm(q) not in body]
    if missing:
        return False, f"quoted text not found in {where}: {missing[0]!r}"
    return True, where + (f", {len(quotes)} quoted text(s) found" if quotes else "")


def check(folder, root):
    folder, root = Path(folder), Path(root)
    rows = []
    for src in sorted(folder.glob("*.md")):
        if src.name == OWN_OUTPUT:
            continue
        for n, label, target in _links(src.read_text(encoding="utf-8")):
            ok, why = _one(src, label, target, root)
            rows.append({"source": f"{src.name}:{n}", "text": label, "target": target, "ok": ok, "why": why})
    return rows


def render(rows):
    broken = [r for r in rows if not r["ok"]]
    out = [f"{len(rows)} links: {len(rows) - len(broken)} ok, {len(broken)} broken", "",
           "| Source | Target | Result | Detail |", "|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['source']} | `{r['target']}` | {'ok' if r['ok'] else 'BROKEN'} | {r['why']} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m agent5.linkcheck")
    p.add_argument("folder")
    p.add_argument("--root", default=".")
    p.add_argument("--out")
    a = p.parse_args(argv)
    rows = check(a.folder, a.root)
    text = render(rows)
    if a.out:
        when = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        head = (f"# LINK CHECK — {Path(a.folder).as_posix()}/\n\nOutput of `python -m agent5.linkcheck "
                f"{' '.join(argv if argv is not None else sys.argv[1:])}` at {when}. It checks that each target exists, "
                "that each anchor or line exists, and that quoted link text is there. It does not check that the "
                "words mean what the packet says.\n\n")
        Path(a.out).write_text(head + text, encoding="utf-8")
    sys.stdout.write(text)
    return 1 if any(not r["ok"] for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
