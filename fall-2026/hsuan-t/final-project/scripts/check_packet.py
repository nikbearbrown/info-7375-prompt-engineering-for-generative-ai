"""Check that the packet has every sub-item the brief names, by name.

Why: JS5 lost points because a required sub-item (for example retention per file) was missing and
nobody checked the brief line by line (task log D18). This script turns each brief sub-item into a
text search, so a missing one fails loudly. It checks presence, not quality: a person still reads.
Run from final-project/:  python3 scripts/check_packet.py      Exit 1 if anything is missing.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "docs"

# file -> list of (brief sub-item, regex that must match the file's text, case ignored)
REQUIRED = {
    "01-brief.md": [("the need", r"^## The need"), ("who owns it", r"^## Who owns it"),
                    ("who is affected", r"^## Who is affected"), ("what success looks like", r"^## What success looks like"),
                    ("what it is not for", r"^## What it is not for"), ("what would make it inappropriate", r"^## When it would be inappropriate"),
                    ("must never (R50)", r"^## Must never")],
    "02-data-boundary.md": [("label policy", r"^## Labels"), ("retention column", r"Kept how long"),
                            ("deletion column", r"Deleted how"), ("others' data: whose / consent / contest", r"\*\*Whose:.*[\s\S]*\*\*Consent:[\s\S]*\*\*Contest:"),
                            ("site terms (R55)", r"^## The sites' terms"), ("fictional persona", r"Aarav Patel.*synthetic")],
    "03-action-surface-map.md": [("read", r"\*\*Read\*\*"), ("write", r"\*\*Write\*\*"), ("send", r"\*\*Send\*\*"),
                                 ("authority column", r"Authority it needs"), ("ownership and must-never", r"^## Ownership and must-never"),
                                 ("pause", r"^## Pause")],
    "04-plan.md": [("steps", r"^## One run"), ("dependencies", r"Depends on"), ("evidence on each edge", r"Evidence that the edge holds"),
                   ("stop paths", r"exit budget-exhausted|stop"), ("refusal paths", r"\*\*Refusal paths:\*\*")],
    "05-gates.md": [("approvals", r"^## Project gates"), ("what the approver saw", r"What the approver saw"), ("cleared by", r"Cleared by")],
    "06-premortem.md": [("prediction before build", r"before the trigger"), ("link to premortem", r"failure/PREMORTEM\.md")],
    "07-evidence.md": [("code inspection", r"^## A\. Code inspection"), ("fixture output", r"^## B\. Fixture output"),
                       ("model output", r"^## C\. Model output"), ("human observation", r"^## D\. Human observation")],
    "08-artifact.md": [("how to run", r"README\.md")],
    "09-audit-note.md": [("predictions before critique", r"^## 1\. Predictions before critique"), ("findings", r"^## 3\. Findings"),
                         ("judged genuine or false positive by Isaac", r"Isaac: genuine / false positive"),
                         ("failed cases", r"^## 4\. Failed cases"), ("Gap Account", r"^## 5\. Gap Account")],
    "10-transfer-reflection.md": [("hand to an agent", r"hand to an agent"), ("keep practicing", r"keep practicing"),
                                  ("ship / narrow / defer / stop", r"ship / narrow / defer / stop")],
    "SIGN-OFF.md": [("what was checked and how", r"^## What was checked, and how"), ("not checked", r"^## Not checked\n\n- \S"),
                    ("not claimed", r"^## What is not claimed"), ("signed or withheld", r"^## Signed or withheld")],
    "DRIVERS-SEAT.md": [("what Claude did", r"^## What Claude did"), ("what Isaac did", r"^## What Isaac did"),
                        ("why that part stays mine", r"^## Why that part stays mine")],
}
LABELS = {"public", "synthetic", "internal", "personal", "unknown"}


def data_boundary_rows() -> list[str]:
    """Every row of the sources table must carry a known label and five filled cells (D18: JS5 lost
    5.5 points for rows without retention / deletion)."""
    text = (D / "02-data-boundary.md").read_text()
    table = text.split("## Sources and files", 1)[1].split("\n## ", 1)[0]
    problems = []
    for line in table.splitlines():
        if not line.startswith("|") or line.startswith("|---") or line.startswith("| Source"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 5 or not all(cells):
            problems.append(f"row without 5 filled cells: {line[:70]}")
        elif not any(l in cells[1].lower() for l in LABELS):
            problems.append(f"row without a label: {line[:70]}")
    return problems


def main() -> int:
    missing = []
    for name, items in REQUIRED.items():
        path = D / name
        if not path.exists():
            missing.append(f"{name}: file missing")
            continue
        text = path.read_text()
        for item, rx in items:
            ok = re.search(rx, text, re.I | re.M)
            print(f"{'ok     ' if ok else 'MISSING'} {name}: {item}")
            if not ok:
                missing.append(f"{name}: {item}")
    rows = data_boundary_rows()
    print(f"{'ok     ' if not rows else 'MISSING'} 02-data-boundary.md: every row labeled, with storage, retention, deletion")
    missing += rows
    print(f"\n{len(missing)} missing" + "".join(f"\n  {m}" for m in missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
