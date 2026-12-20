"""The documents-and-links and sign-off checks of verify.py (C5).

check_documents(root): FAIL when one of the ten docs/ files is missing or empty, or when
check_links.py reports any broken link; else PASS.
check_signoff(root): reads the last `## ` section of the JS5 README.md (the sign-off). FAIL when a
required `### ` subsection is missing, Not checked has fewer than 3 items, or Decision holds a value
other than PENDING / ship / narrow / defer / stop. Otherwise PENDING while any person-only field is
still open, naming them in a fixed order: Cleared by, Review verdicts (audit/REVIEW_TABLE.md missing
or any verdict PENDING), Decision, Signed. PASS when all are filled.
"""

import re
import subprocess
import sys
from pathlib import Path

JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
DOCS = ("01-brief.md", "02-data-boundary.md", "03-action-surface-map.md", "04-plan.md", "05-gates.md",
        "06-premortem.md", "07-evidence.md", "08-artifact.md", "09-audit-note.md", "10-transfer-reflection.md")
SUBSECTIONS = ("checked", "how", "not checked", "not claiming", "cleared by", "decision",
               "signed or withheld", "driver's seat")
DECISIONS = ("ship", "narrow", "defer", "stop")
VERDICT_COLUMN = "Real issue / False positive"
BULLET = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\S")


def check_documents(root: Path) -> tuple[str, str]:
    folder = root / JS5
    missing = [d for d in DOCS if not (folder / "docs" / d).is_file()
               or not (folder / "docs" / d).read_text(encoding="utf-8").strip()]
    if missing:
        return "FAIL", "missing or empty docs: " + ", ".join(missing)
    result = subprocess.run([sys.executable, str(folder / "check_links.py")], cwd=root,
                            capture_output=True, text=True)
    found = re.findall(r"^broken: (\d+)\s*$", result.stdout, re.MULTILINE)
    if not found:
        return "FAIL", "check_links.py printed no broken count: " + result.stderr.strip()[-300:]
    if int(found[-1]) or result.returncode:
        bad = [line for line in result.stdout.splitlines() if line.startswith("BROKEN")]
        return "FAIL", f"broken: {found[-1]}; " + "; ".join(bad[:5])
    return "PASS", "ten documents present; broken: 0"


def sections(text: str, marker: str) -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith(marker):
            out.append((line[len(marker):].strip(), []))
        elif out:
            out[-1][1].append(line)
    return out


def first_value(body: list[str]) -> str:
    for line in body:
        if line.strip():
            return line.strip().strip("*_`> ").strip()
    return ""


def verdicts_pending(folder: Path) -> bool:
    path = folder / "audit" / "REVIEW_TABLE.md"
    if not path.is_file():
        return True
    lines = path.read_text(encoding="utf-8").splitlines()
    head = next((i for i, line in enumerate(lines) if line.strip().startswith("|") and VERDICT_COLUMN in line), None)
    if head is None:
        return True
    cells = [c.strip() for c in lines[head].strip().strip("|").split("|")]
    col = next(i for i, c in enumerate(cells) if VERDICT_COLUMN in c)
    rows = [line for line in lines[head + 2:] if line.strip().startswith("|")]
    values = [[c.strip().strip("*_`") for c in r.strip().strip("|").split("|")] for r in rows]
    return not rows or any(len(v) <= col or v[col] in ("", "PENDING") for v in values)


def check_signoff(root: Path) -> tuple[str, str]:
    folder = root / JS5
    readme = folder / "README.md"
    if not readme.is_file():
        return "FAIL", f"{readme} is missing"
    h2 = sections(readme.read_text(encoding="utf-8"), "## ")
    if not h2 or "sign-off" not in h2[-1][0].lower():
        return "FAIL", "the last ## section of README.md is not the sign-off"
    subs = {name.lower().replace("’", "'"): body for name, body in sections("\n".join(h2[-1][1]), "### ")}

    def pick(prefix: str) -> list[str] | None:
        return next((body for name, body in subs.items() if name.startswith(prefix)), None)

    absent = [s for s in SUBSECTIONS if pick(s) is None]
    if absent:
        return "FAIL", "sign-off lacks subsections: " + ", ".join(absent)
    not_checked = len([line for line in pick("not checked") or [] if BULLET.match(line)])
    if not_checked < 3:
        return "FAIL", f"Not checked lists {not_checked} items; at least 3 are required"
    decision = first_value(pick("decision") or []).lower()
    if decision not in ("pending", *DECISIONS):
        return "FAIL", f"Decision is {decision!r}; expected one of ship, narrow, defer, stop"
    pending = []
    if first_value(pick("cleared by") or []) in ("", "PENDING"):
        pending.append("Cleared by")
    if verdicts_pending(folder):
        pending.append("Review verdicts")
    if decision == "pending":
        pending.append("Decision")
    if first_value(pick("signed or withheld") or []) in ("", "PENDING"):
        pending.append("Signed")
    if pending:
        return "PENDING", "(" + ", ".join(pending) + ")"
    return "PASS", "every sign-off field is filled"
