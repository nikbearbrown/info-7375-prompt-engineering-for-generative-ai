"""Open every link in the packet and confirm the target says what the link says.

A link is a claim. Two kinds of claim are checked here:

1. **The target exists.** Every markdown link and every backticked relative path in a
   packet document is resolved. A path that does not resolve is a failure, not a
   warning.
2. **The target says it.** Each document ends with a "Links out of this document"
   section whose entries are written as::

       - `path/to/file` -- contains `the exact text`

   For each of those the file is opened and the text looked for. A citation whose
   target does not contain what the citation claims is the failure this checker exists
   for, and it is the one a path-resolving link checker cannot see.

Run:  python3 -m packet.linkcheck
Writes: reports/linkcheck.md, reports/linkcheck.json
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKET = ROOT / "packet"

#: `[text](target)` where target is not a URL and not a bare anchor.
MD_LINK = re.compile(r"\[([^\]]+)\]\((?!https?://)(?!#)([^)]+)\)")

#: A "contains" assertion in a Links-out section. The target may be written with or
#: without backticks; the asserted text is always inside backticks.
#: Matches both `- \`path\` -- contains \`text\`` and the em-dash spelling.
CONTAINS = re.compile(
    r"^-\s+`?(?P<target>[^`\s]+?)`?\s*(?:--|—)\s*contains\s+`(?P<text>[^`]+)`",
    re.MULTILINE,
)


#: A backticked path that names a file in this folder, e.g. `reports/evalset.md` or
#: `AUDIT.md`. Deliberately narrow: it must contain a dot and an extension this
#: repository actually uses, so prose like `locations_ok` or `--approver` is not
#: mistaken for a filename.
NAMED_FILE = re.compile(r"`([A-Za-z0-9_./-]+\.(?:md|txt|json|py|jsonl))`")

#: Bare filenames that belong to JS1-JS4 and are cited without a path.
SIBLING_BARE = {
    "CONTRACT.md", "GATE.md", "FILTER.md", "PLAN.md", "CLAUDE.md",
    "corpus.json", "decisions.json", "liveness-diff.json", "claims-matrix.json",
    "board-day1.json", "resume.persona.json", "rule.py", "pipeline.py",
    "gates.py", "score.py", "corpus.py", "plan.json", "runner.py", "caps.py",
    "netguard.py", "index.html", "json.py", "requirements-dev.txt",
}


def _known_absent() -> dict[str, str]:
    """Names referenced on purpose that are not files here, each with a reason.

    Kept as data in packet/known_absent.json rather than as a set in this file, so
    adding one is a visible edit with a reason attached rather than a quiet append.
    """
    path = PACKET / "known_absent.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())["names"]


def _all_text_files() -> list[pathlib.Path]:
    """Every document and script in this folder, not just the packet.

    The checker used to read `packet/*.md` alone. The supervised run on 2026-12-13
    then produced a report containing two references to `AUDIT.md`, a file that does
    not exist -- the audit note is `packet/09-audit-note.md` -- and the same dead name
    was also sitting in `REGISTER.md` and `approval/approvers.txt`. None of them was
    in the packet, so none was ever opened. A link checker with a blind spot the size
    of "every file outside one directory" is the kind of check this assignment is
    about, so it now reads the whole folder.
    """
    out: list[pathlib.Path] = []
    for pattern in ("*.md", "*.txt", "*/*.md", "*/*.txt", "*/*.py"):
        out += [p for p in ROOT.glob(pattern) if "__pycache__" not in p.parts]
    return sorted(set(out))


def _named_file_misses() -> list[dict]:
    """Backticked filenames, anywhere in the folder, that do not resolve."""
    misses = []
    absent = _known_absent()
    for doc in _all_text_files():
        # Three kinds of file quote names on purpose: the verbatim review
        # transcript (it found some of them wrong), this checker's own report (it
        # quotes every miss), and the tests (they construct names precisely to show
        # the checker rejecting them). Skipping tests/ is a real trade -- a dead
        # reference inside a test docstring is invisible to this check -- and it is
        # the smaller cost than a check that reports its own fixtures.
        if doc.name in ("review-reply.md", "linkcheck.md"):
            continue
        if "tests" in doc.relative_to(ROOT).parts:
            continue
        text = doc.read_text(encoding="utf-8", errors="replace")
        for name in sorted(set(NAMED_FILE.findall(text))):
            if name.startswith(("../", "fall-2026/", "js1-", "js2-", "js3-", "js4-")):
                continue
            if name in SIBLING_BARE or name in absent:
                continue
            if (ROOT / name).exists() or (doc.parent / name).exists():
                continue
            # Prose cites files by basename ("`gate.py`", "`a1-observed.txt`").
            # A basename that matches a real file in this folder is a real reference;
            # one that matches nothing, like `AUDIT.md`, is not.
            if "/" not in name and any(ROOT.glob(f"*/{name}")):
                continue
            misses.append({
                "from": str(doc.relative_to(ROOT)),
                "name": name,
                "why": "no such file in this folder, and not declared in "
                       "packet/known_absent.json with a reason",
            })
    return misses


def _packet_docs() -> list[pathlib.Path]:
    return sorted(p for p in PACKET.glob("*.md"))


def _normalise(text: str) -> str:
    """Collapse the line wrapping this repository's documents use.

    An assertion written across two lines in a Links-out list is one string in the
    author's head and two in the file, so both sides are collapsed before comparing.
    Nothing else is changed: case and punctuation still have to match.
    """
    return " ".join(text.split())


def main() -> int:
    resolved: list[dict] = []
    assertions: list[dict] = []

    for doc in _packet_docs():
        text = doc.read_text(encoding="utf-8")

        # --- 1. every markdown link resolves ---------------------------------------
        for label, target in MD_LINK.findall(text):
            clean = target.split("#", 1)[0].strip()
            if not clean:
                continue
            path = (doc.parent / clean).resolve()
            resolved.append({
                "from": doc.name,
                "label": label,
                "target": clean,
                "ok": path.exists(),
                "why": "exists" if path.exists() else "does not resolve",
            })

        # --- 2. every "contains" assertion holds -----------------------------------
        section = text.split("## Links out of this document", 1)
        if len(section) == 2:
            for match in CONTAINS.finditer(section[1]):
                target = match.group("target")
                wanted = _normalise(match.group("text"))
                path = (doc.parent / target).resolve()
                if not path.exists():
                    assertions.append({"from": doc.name, "target": target,
                                       "wanted": wanted, "ok": False,
                                       "why": "target does not exist"})
                    continue
                body = _normalise(path.read_text(encoding="utf-8", errors="replace"))
                found = wanted in body
                assertions.append({
                    "from": doc.name, "target": target, "wanted": wanted,
                    "ok": found,
                    "why": "the target contains it" if found
                           else "THE TARGET DOES NOT CONTAIN THIS",
                })

    bad_links = [r for r in resolved if not r["ok"]]
    bad_claims = [a for a in assertions if not a["ok"]]
    bad_names = _named_file_misses()

    summary = {
        "documents": len(_packet_docs()),
        "files_scanned_for_named_files": len(_all_text_files()),
        "links_resolved": len(resolved),
        "links_failed": len(bad_links),
        "assertions_checked": len(assertions),
        "assertions_failed": len(bad_claims),
        "named_files_missing": len(bad_names),
        "failed_links": bad_links,
        "failed_assertions": bad_claims,
        "failed_named_files": bad_names,
        "all": {"links": resolved, "assertions": assertions},
    }
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "linkcheck.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=True) + "\n")

    md = [
        "# Link check",
        "",
        "Produced by `python3 -m packet.linkcheck`. A packet of ten documents with no "
        "working links between them is ten islands, so every link is resolved and "
        "every citation that says what its target contains is opened and read.",
        "",
        f"- documents: **{len(_packet_docs())}**",
        f"- links resolved: **{len(resolved)}**, failed: **{len(bad_links)}**",
        f"- \"contains\" assertions checked: **{len(assertions)}**, "
        f"failed: **{len(bad_claims)}**",
        f"- backticked filenames checked across **{len(_all_text_files())}** files in "
        f"the whole folder, not just the packet: **{len(bad_names)}** do not exist",
        "",
    ]

    if bad_links:
        md += ["## Links that do not resolve", ""]
        for r in bad_links:
            md.append(f"- `{r['from']}` -> `{r['target']}` ({r['label']}) — {r['why']}")
        md.append("")

    if bad_claims:
        md += ["## Citations whose target does not say what the citation claims", "",
               "These are the failures a path-resolving link checker cannot see.", ""]
        for a in bad_claims:
            md.append(f"- `{a['from']}` cites `{a['target']}` as containing "
                      f"`{a['wanted'][:110]}` — **{a['why']}**")
        md.append("")

    if bad_names:
        md += ["## Backticked filenames that do not exist", "",
               "Anywhere in the folder, not only in the packet. This check exists "
               "because the supervised run produced a report citing `AUDIT.md`, which "
               "has never existed -- the audit note is `packet/09-audit-note.md` -- "
               "and the same dead name was also in `REGISTER.md` and "
               "`approval/approvers.txt`. None was in the packet, so the earlier "
               "checker never opened any of them.", ""]
        for n in bad_names:
            md.append(f"- `{n['from']}` names `{n['name']}` — {n['why']}")
        md.append("")

    if not bad_links and not bad_claims and not bad_names:
        md += ["Every link resolves, every citation's target contains what the "
               "citation says it contains, and every backticked filename in the "
               "folder exists.", ""]

    md += ["## Per-document", "", "| document | links | assertions |", "|---|---|---|"]
    for doc in _packet_docs():
        n_links = sum(1 for r in resolved if r["from"] == doc.name)
        n_claims = sum(1 for a in assertions if a["from"] == doc.name)
        md.append(f"| `{doc.name}` | {n_links} | {n_claims} |")
    md.append("")

    (ROOT / "reports" / "linkcheck.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 1 if (bad_links or bad_claims or bad_names) else 0


if __name__ == "__main__":
    raise SystemExit(main())
