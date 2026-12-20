"""Check every relative link and #anchor in the project's Markdown files. Read-only.

Usage, from the project folder:  python3 scripts/check_links.py [--tracked] [ROOT]
ROOT defaults to the project folder. With --tracked, only files git tracks are scanned and a
target that exists on disk but is not tracked counts as broken ("not committed"): what a
fresh clone would see. Prints each broken link as
    FILE:LINE  TARGET  reason
then a summary line. Exit 0 when nothing is broken, 1 otherwise.

Checked: inline links and images `[text](target)` / `![alt](target)`, reference definitions
`[id]: target`, and `href`/`src` attributes in inline HTML. External schemes (http, https,
mailto, ...) are skipped, as is anything inside fenced code blocks or inline code spans.
A target must exist relative to the linking file (or the root, for a leading `/`). A
`#anchor` must match a heading in the target Markdown file (GitHub-style slug, with -1, -2
for repeats) or an explicit `id`/`name` attribute; in an HTML target it must match an
`id` or `name` attribute.
"""
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

SKIP_DIRS = {".git", "__pycache__", "cache", "state"}
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
INLINE = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*(<[^>]*>|[^()\s]*(?:\([^()]*\)[^()\s]*)*)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^()]*\)))?\s*\)")
REFDEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
HTMLATTR = re.compile(r"""\b(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
IDATTR = re.compile(r"""\b(?:id|name)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
FENCE = re.compile(r"^\s{0,3}(```+|~~~+)")
CODESPAN = re.compile(r"(`+)(.+?)\1")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")


def slug(text):
    """GitHub's heading anchor: strip markup, lowercase, drop punctuation, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("`", "")
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def strip_code(lines):
    """Yield (line_no, text) with fenced blocks blanked and inline code spans removed."""
    fence = None
    for n, line in enumerate(lines, 1):
        m = FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            yield n, ""
            continue
        if m:
            fence = m.group(1)
            yield n, ""
            continue
        yield n, CODESPAN.sub("", line)


_anchor_cache = {}


def anchors(path):
    if path in _anchor_cache:
        return _anchor_cache[path]
    found = set()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        _anchor_cache[path] = found
        return found
    if path.suffix.lower() == ".md":
        counts = {}
        for _, line in strip_code(text.splitlines()):
            m = HEADING.match(line)
            if m:
                base = slug(m.group(2))
                k = counts.get(base, 0)
                found.add(base if k == 0 else "%s-%d" % (base, k))
                counts[base] = k + 1
    for m in IDATTR.finditer(text):
        found.add(m.group(1) if m.group(1) is not None else m.group(2))
    _anchor_cache[path] = found
    return found


def targets(line):
    for m in INLINE.finditer(line):
        yield m.group(1)
    m = REFDEF.match(line)
    if m:
        yield m.group(1)
    for m in HTMLATTR.finditer(line):
        yield m.group(1) if m.group(1) is not None else m.group(2)


def tracked_files(root):
    out = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), capture_output=True, check=True).stdout
    return {(root / p).resolve() for p in out.decode("utf-8").split("\0") if p}


def check_file(md, root, tracked=None):
    broken = []
    lines = md.read_text(encoding="utf-8", errors="replace").splitlines()
    for n, line in strip_code(lines):
        for raw in targets(line):
            t = raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
            if not t or SCHEME.match(t) or t.startswith("//"):
                continue
            path_part, _, anchor = t.partition("#")
            path_part = unquote(path_part.split("?", 1)[0])
            if path_part:
                base = root if path_part.startswith("/") else md.parent
                target = (base / path_part.lstrip("/")).resolve()
            else:
                target = md.resolve()
            if not target.exists():
                broken.append((n, t, "missing file"))
                continue
            if tracked is not None and target.is_file() and target not in tracked:
                broken.append((n, t, "not committed"))
                continue
            if tracked is not None and target.is_dir() and not any(x == target or target in x.parents for x in tracked):
                broken.append((n, t, "not committed"))
                continue
            if anchor and target.is_file() and target.suffix.lower() in (".md", ".html", ".htm"):
                if unquote(anchor) not in anchors(target) and unquote(anchor).lower() not in anchors(target):
                    broken.append((n, t, "missing anchor #%s" % anchor))
    return broken


def main(argv):
    args = [a for a in argv[1:] if a != "--tracked"]
    root = Path(args[0]).resolve() if args else Path(__file__).resolve().parents[1]
    tracked = tracked_files(root) if "--tracked" in argv[1:] else None
    files = sorted(p for p in root.rglob("*.md") if not any(part in SKIP_DIRS for part in p.relative_to(root).parts))
    if tracked is not None:
        files = [p for p in files if p.resolve() in tracked]
    total = 0
    for md in files:
        for n, t, why in check_file(md, root, tracked):
            total += 1
            print("%s:%d  %s  %s" % (md.relative_to(root).as_posix(), n, t, why))
    print("%d Markdown file(s) checked, %d broken link(s)" % (len(files), total))
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
