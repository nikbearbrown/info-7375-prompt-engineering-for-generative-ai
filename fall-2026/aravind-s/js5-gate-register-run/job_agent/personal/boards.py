"""The private board list (PERSONAL.md, The board list): the course's board-list format, kept in the private
folder, with the author's approval bound to a fingerprint of the list.

Each entry is a system and a board name, never a URL, as GATE.md requires, plus the company's name. The approval
records who approved, when, the words of the approval and the SHA-256 of the sorted system/name pairs. A run
refuses a list with no approval, or one whose boards changed since the approval: adding or dropping a board needs
the author's approval again (GATE.md: an allow-list change is the author's decision).

draft_from_ranked() drafts the list from the author's ranked list of openings (a Markdown file of tables). It
takes every posting link on Ashby, Greenhouse and Lever in the ranked sections, reads the board name from the
link and lowercases it. A name the gate's board-name rule refuses (GATE.md, Boards: lowercase letters, digits and
hyphens) is set aside with the reason, never changed further. The draft has no approval until the author gives it.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from .. import providers
from ..errors import BrokenInput, Refused
from . import privacy

_LINKS = (
    ("ashby", re.compile(r"https?://jobs\.ashbyhq\.com/(?P<board>[^/\s)\]]+)/[0-9a-fA-F-]{36}")),
    ("greenhouse", re.compile(r"https?://(?:job-boards|boards)\.greenhouse\.io/(?P<board>[^/\s)\]]+)/jobs/\d+")),
    ("lever", re.compile(r"https?://jobs\.lever\.co/(?P<board>[^/\s)\]]+)/[0-9a-fA-F-]{36}")),
)
_SECTION = re.compile(r"^##\s+(?P<number>\d+)\.")


def fingerprint(entries: list) -> str:
    pairs = sorted(f"{e.get('system')}/{e.get('name')}" for e in entries)
    return hashlib.sha256("\n".join(pairs).encode("utf-8")).hexdigest()


def load(path: Path) -> dict:
    """The board list, if the author approved exactly these boards; Refused otherwise."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise BrokenInput(f"the private board list is unreadable ({type(exc).__name__})") from None
    if not isinstance(data, dict) or not isinstance(data.get("boards"), list) or not data["boards"]:
        raise BrokenInput("the private board list has no boards")
    approval = data.get("approval")
    if not isinstance(approval, dict) or not all(isinstance(approval.get(k), str) and approval[k].strip()
                                                 for k in ("by", "on", "words", "fingerprint")):
        raise Refused("refused: the private board list has no approval yet; GATE.md makes the board list the "
                      "author's decision (python3 -m job_agent private approve-boards)")
    if approval["fingerprint"] != fingerprint(data["boards"]):
        raise Refused("refused: the private board list changed since it was approved; approve it again "
                      "(python3 -m job_agent private approve-boards)")
    return data


def draft_from_ranked(text: str, sections=(1, 2)) -> dict:
    """The boards linked from the ranked sections, and the names set aside, with what was read."""
    entries, set_aside, order = {}, {}, []
    section, company_column, rows = None, None, 0
    for line in text.splitlines():
        heading = _SECTION.match(line)
        if heading:
            section, company_column = int(heading.group("number")), None
            continue
        if line.startswith("## "):
            section = None
            continue
        if section not in sections or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if company_column is None:
            names = [c.strip("* ").lower() for c in cells]
            company_column = names.index("company") if "company" in names else -1
            continue
        if set(line.replace("|", "").strip()) <= set("-: "):
            continue
        company = cells[company_column].replace("*", "").strip() if 0 <= company_column < len(cells) else ""
        linked = False
        for system, pattern in _LINKS:
            for match in pattern.finditer(line):
                linked = True
                raw = match.group("board")
                name = raw.lower()
                if not providers.NAME.fullmatch(name):
                    set_aside.setdefault((system, raw), {"system": system, "name_in_link": raw, "company": company,
                                                         "why": _why_refused(raw)})
                    continue
                key = (system, name)
                if key not in entries:
                    entries[key] = {"system": system, "name": name, "company": company, "ranked_rows": 0}
                    order.append(key)
                    if raw != name:
                        entries[key]["name_in_link"] = raw
                entries[key]["ranked_rows"] += 1
        rows += linked
    boards = [entries[key] for key in order]
    return {"boards": boards, "set_aside": list(set_aside.values()), "rows_with_links": rows,
            "by_system": {s: sum(1 for b in boards if b["system"] == s) for s, _ in _LINKS}}


def _why_refused(raw: str) -> str:
    if "%20" in raw or " " in raw:
        return "the name in the link has a space, and the gate's board names have none"
    if "." in raw:
        return "the name in the link has a dot, and the gate's board names have none"
    return "the name in the link is not lowercase letters, digits and hyphens (GATE.md, Boards)"


def write_draft(private: "privacy.PrivateDir", draft: dict, source: str, now=None) -> Path:
    """boards.json with no approval. Refused when the file exists: an approved list is never replaced here."""
    files = private.board_list_files()
    target = files.check_write(private.boards)
    if target.exists():
        raise Refused("refused: boards.json already exists; a board list is never replaced by a draft "
                      "(move it away first if you mean to start over)")
    moment = (now or (lambda: datetime.now(timezone.utc)))()
    data = privacy.stamped({
        "about": "The author's private board list (PERSONAL.md, The board list): each board is a job system and a "
                 "name; the program builds the URL. A run refuses it until the author approves exactly these boards.",
        "drafted_at": moment.astimezone(timezone.utc).isoformat(timespec="seconds"), "drafted_from": source,
        "set_aside": draft["set_aside"], "boards": draft["boards"], "approval": None})
    _write(target, data, files)
    return target


def approve(private: "privacy.PrivateDir", by: str, words: str, now=None) -> dict:
    """Record the author's approval of exactly the boards now in boards.json."""
    if not (by or "").strip() or not (words or "").strip():
        raise Refused("refused: an approval needs who approved (--by) and the words of the approval (--words)")
    files = private.board_list_files()
    target = files.check_write(private.boards)
    try:
        data = json.loads(files.check_read(target).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise BrokenInput(f"the private board list is unreadable ({type(exc).__name__})") from None
    if not isinstance(data, dict) or not isinstance(data.get("boards"), list) or not data["boards"]:
        raise BrokenInput("the private board list has no boards")
    for index, entry in enumerate(data["boards"]):
        providers.board_url(entry.get("system"), entry.get("name"))  # BrokenInput for a bad entry, as a run would
        if "url" in entry:
            raise BrokenInput(f"board {index} gives a URL; the list names a system and a board, never a URL")
    moment = (now or (lambda: datetime.now(timezone.utc)))()
    data["approval"] = {"by": by.strip(), "on": moment.astimezone(timezone.utc).isoformat(timespec="seconds"),
                        "words": words.strip(), "boards": len(data["boards"]),
                        "fingerprint": fingerprint(data["boards"])}
    _write(target, privacy.stamped(data), files)
    return data["approval"]


def _write(target: Path, data: dict, files=None) -> None:
    tmp = target.with_name(target.name + ".tmp")
    if files is not None:
        files.check_write(tmp)
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, target)
