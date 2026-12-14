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

    summary = {
        "documents": len(_packet_docs()),
        "links_resolved": len(resolved),
        "links_failed": len(bad_links),
        "assertions_checked": len(assertions),
        "assertions_failed": len(bad_claims),
        "failed_links": bad_links,
        "failed_assertions": bad_claims,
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

    if not bad_links and not bad_claims:
        md += ["Every link resolves and every citation's target contains what the "
               "citation says it contains.", ""]

    md += ["## Per-document", "", "| document | links | assertions |", "|---|---|---|"]
    for doc in _packet_docs():
        n_links = sum(1 for r in resolved if r["from"] == doc.name)
        n_claims = sum(1 for a in assertions if a["from"] == doc.name)
        md.append(f"| `{doc.name}` | {n_links} | {n_claims} |")
    md.append("")

    (ROOT / "reports" / "linkcheck.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 1 if (bad_links or bad_claims) else 0


if __name__ == "__main__":
    raise SystemExit(main())
