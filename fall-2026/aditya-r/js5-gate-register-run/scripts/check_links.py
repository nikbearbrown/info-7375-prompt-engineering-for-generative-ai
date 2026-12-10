"""Check every relative Markdown link and #anchor in this folder (standard library only).

- Paths are resolved relative to the linking file and must stay inside the folder (links to sibling JS1-JS4
  folders are reported separately: they exist in the repository, not in the ZIP).
- Case is compared exactly, by listing directory entries, so a wrong case fails even on a case-insensitive disk.
- Anchors follow GitHub's heading slugs: lower case; punctuation other than '-' and '_' removed; spaces -> '-';
  duplicates get -1, -2, ...

    python3 scripts/check_links.py        # exit 0 if every in-folder link and anchor resolves
"""
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
SKIP_DIRS = {".venv", "__pycache__", ".git"}


def slug(h):
    h = re.sub(r"<[^>]+>", "", h).strip().lower()
    h = re.sub(r"[`*_~]", lambda m: m.group(0) if m.group(0) == "_" else "", h)
    out = []
    for ch in h:
        if ch.isalnum() or ch in "-_ ":
            out.append(ch)
        elif unicodedata.category(ch).startswith(("L", "N")):
            out.append(ch)
    return "".join(out).replace(" ", "-")


def anchors(md):
    seen, out = {}, set()
    in_code = False
    for line in md.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            s = slug(m.group(2))
            n = seen.get(s, 0)
            out.add(s if n == 0 else f"{s}-{n}")
            seen[s] = n + 1
    return out


def exact_case_exists(path):
    """True only if every path component exists with exactly this case."""
    try:
        rel = path.relative_to(ROOT)
    except ValueError:
        return path.exists()
    cur = ROOT
    for part in rel.parts:
        if not cur.is_dir() or part not in {p.name for p in cur.iterdir()}:
            return False
        cur = cur / part
    return True


def main():
    bad, outside, checked = [], [], 0
    for md in sorted(ROOT.rglob("*.md")):
        if SKIP_DIRS & set(md.relative_to(ROOT).parts):
            continue
        in_code = False
        for n, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for target in LINK.findall(line):
                if re.match(r"^[a-z]+://|^mailto:", target):
                    continue
                checked += 1
                path_s, _, anchor = target.partition("#")
                dest = (md.parent / path_s).resolve() if path_s else md.resolve()
                where = f"{md.relative_to(ROOT)}:{n} -> {target}"
                try:
                    dest.relative_to(ROOT)
                except ValueError:
                    outside.append(where + ("" if dest.exists() else "  (MISSING)"))
                    continue
                if not exact_case_exists(dest):
                    bad.append(where + "  (no such file, exact case)")
                    continue
                if anchor:
                    if dest.suffix != ".md":
                        bad.append(where + "  (anchor on a non-Markdown file)")
                    elif anchor not in anchors(dest):
                        bad.append(where + f"  (no heading anchor #{anchor})")
    print(f"{checked} relative links checked; {len(bad)} broken; {len(outside)} point outside this folder (also failures)")
    for b in bad:
        print("BROKEN  " + b)
    for o in outside:
        print("OUTSIDE " + o)
    return 1 if (bad or outside) else 0   # an outside-folder target does not exist in the ZIP: a failure too


if __name__ == "__main__":
    sys.exit(main())
