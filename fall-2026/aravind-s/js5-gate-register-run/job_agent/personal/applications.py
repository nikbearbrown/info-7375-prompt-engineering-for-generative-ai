"""Past applications (PERSONAL.md, Past applications): imported read-only from the tracker spreadsheet.

The import reads the tracker's "Roles" sheet by its header names (Company, Role, Status, Date applied), keeps
each row whose Status says the author applied (APPLIED_STATUSES), and writes a NEW file in the private folder's
imports/ each time: an import is never overwritten, and a run reads the newest one. The spreadsheet itself is
only read. For each application it keeps the posting's link and three keys:
- the posting, for the three systems the agent reads: system, board and posting id read from the link
  (jobs.ashbyhq.com/<board>/<id>, job-boards.greenhouse.io/<board>/jobs/<id> or a gh_jid parameter,
  jobs.lever.co/<board>/<id>);
- the canonical link (the kit's idea): scheme and host lowercased, tracking parameters dropped (utm_*, gh_src,
  lever-*, ref, source, trk*, ...), the rest sorted, a trailing "/application" or "/apply" dropped;
- the company and the normalized title (lowercased, "&" read as "and", punctuation read as spaces).
A posting that is one of these applications (the same posting id, or the same canonical link) is never shown
as new. A new posting with the same company (or the same board) and the same normalized title at a new link is
shown as a repost: "you applied on <date>", or, when the tracker has no date, what its Status says.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..errors import BrokenInput
from . import privacy
from .xlsx import Workbook, as_date

SHEET = "Roles"
APPLIED_STATUSES = ("Applied", "Applied?", "Screen", "Interviewing", "Offer", "Rejected")
HEADERS = {"company": ("company",), "title": ("role", "role (opens posting)", "title", "job title"),
           "status": ("status",), "applied_on": ("date applied", "applied on", "applied"),
           "link": ("link", "url", "posting", "posting link")}
_TRACKING = re.compile(r"^(?:utm_.*|gh_src|lever-.*|ref|refs|referrer|referral|source|src|trk.*|gclid|fbclid|"
                       r"mc_cid|mc_eid|_hs.*|hsa_.*)$")
_UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
_POSTING_URLS = (
    ("ashby", re.compile(rf"^/(?P<board>[^/]+)/(?P<id>{_UUID})(?:/application)?/?$", re.IGNORECASE),
     ("jobs.ashbyhq.com",)),
    ("greenhouse", re.compile(r"^/(?P<board>[^/]+)/jobs/(?P<id>\d+)/?$"),
     ("job-boards.greenhouse.io", "boards.greenhouse.io", "job-boards.eu.greenhouse.io")),
    ("lever", re.compile(rf"^/(?P<board>[^/]+)/(?P<id>{_UUID})(?:/apply)?/?$", re.IGNORECASE), ("jobs.lever.co",)),
)


# Keys.

def canonical(url: str) -> str:
    parts = urlsplit((url or "").strip())
    query = sorted((k.lower(), v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                   if not _TRACKING.match(k.lower()))
    path = re.sub(r"/(?:application|apply)/?$", "", parts.path.lower()).rstrip("/")
    return urlunsplit(((parts.scheme or "https").lower(), parts.netloc.lower(), path, urlencode(query), ""))


def posting_key(url: str):
    """(system, board, posting id) for a link on one of the three systems, (greenhouse, None, id) for a gh_jid."""
    parts = urlsplit((url or "").strip())
    host = (parts.hostname or "").lower()
    for system, pattern, hosts in _POSTING_URLS:
        if host in hosts:
            match = pattern.match(parts.path)
            if match:
                return system, match.group("board").lower(), match.group("id").lower()
    jid = dict(parse_qsl(parts.query)).get("gh_jid")
    if jid and jid.isdigit():
        return "greenhouse", None, jid
    return None


def company_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (name or "").casefold())


def title_key(title: str) -> str:
    text = (title or "").casefold().replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9+#]", " ", text).split())


# The import.

def read_tracker(path: Path) -> dict:
    """The applications in the tracker's Roles sheet, and what was read, as the import file records them."""
    path = Path(path)
    book = Workbook(path)
    try:
        rows = book.rows(SHEET)
    finally:
        book.close()
    if not rows:
        raise BrokenInput(f'the tracker\'s "{SHEET}" sheet is empty')
    columns = _columns(rows[0]["cells"])
    missing = [name for name in ("company", "title", "status") if name not in columns]
    if missing:
        raise BrokenInput(f'the tracker\'s "{SHEET}" sheet has no column for: ' + ", ".join(missing))
    applied, statuses, problems = [], {}, []
    for row in rows[1:]:
        cells, links = row["cells"], row["links"]
        company = cells.get(columns["company"], "").strip()
        if not company:
            continue
        status = cells.get(columns["status"], "").strip()
        statuses[status or "(blank)"] = statuses.get(status or "(blank)", 0) + 1
        if status not in APPLIED_STATUSES:
            continue
        title = cells.get(columns["title"], "").strip()
        link = links.get(columns["title"]) or (cells.get(columns["link"], "").strip() if "link" in columns else "")
        written = cells.get(columns["applied_on"], "").strip() if "applied_on" in columns else ""
        applied_on = as_date(written)
        if written and applied_on is None:
            problems.append(f"row {row['row']}: the date applied is not a date this import reads")
        key = posting_key(link) if link else None
        applied.append({
            "row": row["row"], "company": company, "title": title, "status": status, "applied_on": applied_on,
            "link": link or None, "canonical": canonical(link) if link else None,
            "posting": {"system": key[0], "board": key[1], "id": key[2]} if key else None,
            "company_key": company_key(company), "title_key": title_key(title),
        })
    return {"source": f'{path.name}, sheet "{SHEET}"', "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "rows_read": sum(statuses.values()), "statuses": dict(sorted(statuses.items())),
            "applied_statuses": list(APPLIED_STATUSES), "applied": applied, "problems": problems}


def _columns(header: dict) -> dict:
    found = {}
    for column, text in header.items():
        name = (text or "").strip().lower()
        for field, names in HEADERS.items():
            if field not in found and (name in names or (field == "title" and name.startswith("role"))):
                found[field] = column
    return found


def write_import(private: "privacy.PrivateDir", data: dict, now=None) -> Path:
    """A new file in imports/, never an overwrite. Returns its path."""
    moment = (now or (lambda: datetime.now(timezone.utc)))()
    files = private.import_files()
    folder = files.check_write(private.imports)
    folder.mkdir(exist_ok=True)
    target = files.check_write(folder / f"{moment.strftime('%Y-%m-%dT%H%M%SZ')}-applications.json")
    record = privacy.stamped({"imported_at": moment.astimezone(timezone.utc).isoformat(timespec="seconds"), **data})
    with open(target, "x", encoding="utf-8") as handle:  # "x": an import that already exists is never replaced
        handle.write(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return target


def newest(private: "privacy.PrivateDir", files):
    """(path, data) of the newest import, or (None, None) when there is none yet."""
    folder = files.check_read(private.imports)
    found = sorted(folder.glob("*-applications.json")) if folder.is_dir() else []
    if not found:
        return None, None
    path = files.check_read(found[-1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise BrokenInput(f"the applications import {path.name} is unreadable ({type(exc).__name__})") from None
    if not isinstance(data, dict) or not isinstance(data.get("applied"), list):
        raise BrokenInput(f"the applications import {path.name} has no list of applications")
    return path, data


# Matching.

class Applied:
    """The imported applications, indexed for the two checks a new posting gets."""

    def __init__(self, records: list):
        self.records = list(records)
        self.by_posting, self.by_canonical, self.by_name, self.by_board = {}, {}, {}, {}
        for record in self.records:
            posting = record.get("posting") or None
            if posting:
                self.by_posting.setdefault((posting["system"], posting["board"], posting["id"]), record)
            if record.get("canonical"):
                self.by_canonical.setdefault(record["canonical"], record)
            self.by_name.setdefault((record["company_key"], record["title_key"]), []).append(record)
            if posting and posting["board"]:
                self.by_board.setdefault((posting["system"], posting["board"], record["title_key"]), []).append(record)

    def exact(self, system: str, board: str, posting: dict):
        """The application for this very posting (same posting id, or same canonical link), or None."""
        pid = str(posting.get("id") or "").lower()
        for key in ((system, board.lower(), pid), (system, None, pid)):
            if key in self.by_posting:
                return self.by_posting[key]
        link = posting.get("jobUrl")
        if link:
            if canonical(link) in self.by_canonical:
                return self.by_canonical[canonical(link)]
            key = posting_key(link)
            if key and (key in self.by_posting or (key[0], None, key[2]) in self.by_posting):
                return self.by_posting.get(key) or self.by_posting[(key[0], None, key[2])]
        return None

    def repost(self, system: str, board: str, company: str, posting: dict):
        """An application with the same company (or board) and normalized title at another link, or None."""
        wanted = title_key(posting.get("title") or "")
        matches = self.by_board.get((system, board.lower(), wanted), []) + self.by_name.get((company_key(company), wanted), [])
        return matches[0] if matches else None


def when(record: dict) -> str:
    """How the digest says when the author applied."""
    if record.get("applied_on"):
        return f"you applied on {record['applied_on']}"
    return f'your tracker says "{record.get("status")}" (no date recorded)'
