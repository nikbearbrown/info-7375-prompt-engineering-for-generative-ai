"""A link is a claim. Open each target of every link in packet/*.md that carries `| expect: "phrase"` and confirm the file exists and contains the phrase.

    python scripts/check_links.py packet/link-check.md

Links to JS1-JS4 resolve in the course repository layout (fall-2026/vrajesh-n/js*/), not inside this folder's standalone zip.
Exit code 1 if any link is broken or its target does not say what the link says.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r'^- \[([^\]]+)\]\(([^)]+)\)\s*\|\s*expect:\s*"([^"]+)"', re.M)


def main(out):
    rows, bad = [], 0
    for doc in sorted((ROOT / "packet").glob("[0-9][0-9]-*.md")):
        text = doc.read_text(encoding="utf-8")
        found = LINK.findall(text)
        for label, target, phrase in found:
            f = (doc.parent / target).resolve()
            if not f.is_file():
                status = "BROKEN: target does not exist"
            elif phrase not in f.read_text(encoding="utf-8", errors="replace"):
                status = "WRONG: target exists but does not contain the phrase"
            else:
                status = "ok"
            bad += status != "ok"
            rows.append((doc.name, label, target, phrase, status))
        if not found and doc.name not in ("09-audit-note.md", "10-transfer-reflection.md"):
            rows.append((doc.name, "(no checked links)", "", "", "WARNING: this document links to nothing"))
    lines = ["# Link check", "", "| Document | Link text | Target | The target must contain | Result |", "|---|---|---|---|---|"]
    lines += [f"| {d} | {a} | `{b}` | \"{c}\" | {e} |" for d, a, b, c, e in rows]
    lines += ["", f"{len(rows)} links checked, {bad} broken or wrong."]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-12:]))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
