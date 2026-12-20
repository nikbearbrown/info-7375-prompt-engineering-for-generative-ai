"""Packet link validator (Phase G).

    python3 -m js5.check_links [FILE_OR_DIR ...]     default: packet/ and the top-level *.md files

Opens every relative Markdown link target: the file must exist and, if the link has a #fragment,
the target Markdown file must contain a heading whose GitHub-style slug equals the fragment.
External links (http, https, mailto) are listed, never fetched. Exit 1 on any broken link.
Also checks that every packet document links to at least two other packet documents.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PACKET_DOCS = ("brief.md", "data-boundary.md", "action-surface-map.md", "plan.md", "gates.md", "premortem.md",
               "evidence.md", "artifact.md", "audit-note.md", "transfer-reflection.md")
LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
CODE = re.compile(r"`[^`\n]*`")
# Backticked repository paths are checked too (review finding R12). Paths documented as not existing
# yet, or as never committed, are listed here; anything else must exist.
REPO_PATH = re.compile(r"(?:js5|tests|inputs|output|eval|evidence|packet|approvals)/[\w./-]+(?:::\w+)?|[A-Z][A-Z_]+\.md")
ABSENT_OK = ("output/approved_shortlist.json", "output/demo/fabricated_production_record_refused/approved_shortlist.json", "output/refresh", "approvals/", "output/runs/X")
HISTORICAL = {"ARCHITECTURE.md"}   # Phase 1 proposal, kept as written; its planned file names are not links


def slug(heading: str) -> str:
    """GitHub's anchor rule: lowercase, drop punctuation except - and _, spaces to hyphens."""
    text = unicodedata.normalize("NFC", heading.strip().lower())
    text = re.sub(r"[`*]", "", text)
    out = "".join(ch for ch in text if ch.isalnum() or ch in " -_")
    return out.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    seen: dict[str, int] = {}
    result = set()
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            s = slug(m.group(2))
            n = seen.get(s, 0)
            result.add(s if n == 0 else f"{s}-{n}")
            seen[s] = n + 1
    return result


def links(path: Path) -> list[tuple[int, str]]:
    text = path.read_text(encoding="utf-8")
    text = FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in LINK.finditer(CODE.sub("", line)):
            out.append((i, m.group(2)))
    return out


def code_paths(path: Path) -> list[tuple[int, str]]:
    """Backticked spans that are exactly a repository path (no placeholders such as <stamp> or *)."""
    text = FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), path.read_text(encoding="utf-8"))
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in CODE.finditer(line):
            span = m.group(0)[1:-1]
            # "JS3 `output/x.json`" names a file in an earlier project, not in this repository
            if REPO_PATH.fullmatch(span) and not re.search(r"JS[1-4]\s*$", line[:m.start()]):
                out.append((i, span))
    return out


def check(files: list[Path], root: Path = REPO) -> tuple[list[str], int, list[str]]:
    problems, external, count = [], [], 0
    for f in files:
        for line, target in links(f):
            count += 1
            if re.match(r"^(https?|mailto):", target):
                external.append(f"{f.relative_to(root)}:{line} {target}")
                continue
            path_part, _, frag = target.partition("#")
            dest = f if path_part == "" else (f.parent / path_part).resolve()
            where = f"{f.relative_to(root)}:{line} -> {target}"
            if not dest.exists():
                problems.append(f"{where}: target does not exist")
                continue
            if not dest.resolve().is_relative_to(root.resolve()):
                problems.append(f"{where}: target outside the repository")
                continue
            if frag:
                if dest.suffix != ".md" or frag not in anchors(dest):
                    problems.append(f"{where}: no heading #{frag} in {dest.name}")
        if f.name not in HISTORICAL:
            for line, ref in code_paths(f):
                count += 1
                path_part, _, test = ref.partition("::")
                dest = root / path_part.rstrip("/")
                where = f"{f.relative_to(root)}:{line} `{ref}`"
                if not dest.exists():
                    if not path_part.startswith(ABSENT_OK):
                        problems.append(f"{where}: path does not exist")
                elif test and not re.search(rf"^def {re.escape(test)}\(", dest.read_text(encoding="utf-8"), re.M):
                    problems.append(f"{where}: no function {test} in {path_part}")
    return problems, count, external


def packet_problems(root: Path = REPO) -> list[str]:
    pk = root / "packet"
    problems = [f"packet/{d} missing" for d in PACKET_DOCS if not (pk / d).is_file()]
    for d in PACKET_DOCS:
        if not (pk / d).is_file():
            continue
        others = {Path(t.partition("#")[0]).name for _, t in links(pk / d)} & (set(PACKET_DOCS) - {d})
        if len(others) < 2:
            problems.append(f"packet/{d} links to {len(others)} other packet documents (need >= 2)")
    return problems


def default_files(root: Path = REPO) -> list[Path]:
    return sorted((root / "packet").glob("*.md")) + sorted(root.glob("*.md"))


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    files = []
    for a in args:
        p = Path(a).resolve()
        files += sorted(p.glob("*.md")) if p.is_dir() else [p]
    files = files or default_files()
    problems, count, external = check(files)
    problems += packet_problems() if not args else []
    print(f"{len(files)} files, {count} links, {len(external)} external (not fetched), {len(problems)} problems")
    for p in problems:
        print("BROKEN", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
