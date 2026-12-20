"""Open every link in the packet and the top-level documents, and confirm it holds.

Adapted from my JS5 `packet/linkcheck.py`. Two checks:

1. Every relative markdown link resolves to a file that exists.
2. Every line in a "Links out of this document" section written as
   ``- `path` -- contains `text` `` is opened, and the text must be in it.

Run:  python3 -m packet.linkcheck
Writes: evidence/linkcheck.md
"""

from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
MD_LINK = re.compile(r"\[([^\]]+)\]\((?!https?://)(?!#)([^)\s]+)\)")
CONTAINS = re.compile(r"^-\s+`(?P<target>[^`]+)`\s*(?:--|—)\s*contains\s+`(?P<text>[^`]+)`",
                      re.MULTILINE)


def documents() -> list[pathlib.Path]:
    return sorted(ROOT.glob("packet/*.md")) + sorted(ROOT.glob("*.md"))


def norm(text: str) -> str:
    return " ".join(text.split())


def main() -> int:
    rows, bad = [], []
    for doc in documents():
        text = doc.read_text(encoding="utf-8")
        for _, target in MD_LINK.findall(text):
            clean = target.split("#", 1)[0]
            ok = (doc.parent / clean).exists()
            rows.append((doc, clean, "exists", ok))
        parts = text.split("## Links out of this document", 1)
        if len(parts) == 2:
            for m in CONTAINS.finditer(parts[1]):
                path = doc.parent / m.group("target")
                ok = path.exists() and norm(m.group("text")) in norm(
                    path.read_text(encoding="utf-8", errors="replace"))
                rows.append((doc, m.group("target"), f"contains `{m.group('text')}`", ok))
    bad = [r for r in rows if not r[3]]
    md = ["# Link check", "", "Produced by `python3 -m packet.linkcheck`.", "",
          f"- documents: {len(documents())}",
          f"- links and citations checked: {len(rows)}, failed: {len(bad)}", ""]
    for doc, target, claim, ok in rows:
        md.append(f"- {'ok  ' if ok else 'FAIL'} `{doc.relative_to(ROOT)}` -> `{target}` "
                  f"{claim}")
    out = ROOT / "evidence" / "linkcheck.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:6]))
    for doc, target, claim, _ in bad:
        print(f"FAIL {doc.relative_to(ROOT)} -> {target} {claim}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
