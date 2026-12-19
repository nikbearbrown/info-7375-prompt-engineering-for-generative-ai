"""Test doubles for private mode (PERSONAL.md). Everything here is CONSTRUCTED: no real person, no real profile.

A temporary private folder (outside the repo, outside git) holds a constructed private-shaped profile, an
approved board list and, when a test wants one, an applications import. Board answers are built here and handed
out by loop_helpers.FakeNet, so nothing touches the network.
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from job_agent.fetch import Response
from job_agent.personal import boards, privacy

from .loop_helpers import url

REPO = Path(__file__).resolve().parent.parent

PROFILE = {
    "_comment": "CONSTRUCTED TEST PROFILE: made up, not anyone's real data. It is private-shaped (no contact fields, "
                "marked private) so that private mode accepts it.",
    "private": True,
    "fictional": False,
    "headline": "Example backend engineer (constructed)",
    "education": [{"institution": "Example State University", "degree": "MS, Computer Science",
                   "end_date": "2027-04", "status": "in progress"}],
    "experience": {"full_time_years": 3, "full_time_months": 38, "roles": []},
    "projects": [],
    "skills": {"languages": ["Python", "Go"]},
    "work_authorization": {"status": "F-1 (constructed)", "us_person": False, "needs_sponsorship": True},
    "availability": {"earliest_full_time_start": "2027-05", "graduation": "2027-04"},
    "preferences": {
        "employment_types": ["FullTime"],
        "regions": ["California"],
        "cities": ["Austin", "Boston", "Cambridge", "New York", "Seattle", "Bellevue", "San Francisco"],
        "remote_locations": ["US - Remote", "Remote - US"],
        "title_includes": ["Engineer", "Engineering", "Developer", "Member of Technical Staff"],
        "title_excludes": [],
        "outside_lanes": ["Sales", "Solutions", "Support", "Account", "Mechanical", "Civil", "Recruiter",
                          "Relations"],
        "off_target": ["Machine Learning", "ML", "Frontend", "Mobile", "Security", "Data Engineer"],
        "level_words": ["Senior", "Sr", "Staff", "Principal", "Lead", "Manager", "Director"],
        "skills": ["Python", "Go", "PostgreSQL", "Kubernetes", "AWS"],
    },
}


def profile(**changes) -> dict:
    data = copy.deepcopy(PROFILE)
    for dotted, value in changes.items():
        target = data
        parts = dotted.split("__")
        for part in parts[:-1]:
            target = target[part]
        target[parts[-1]] = value
    return data


TODAY = datetime(2026, 11, 20, 13, 0, 0, tzinfo=timezone.utc)


def ashby(i, board="example", title="Software Engineer, New Grad", published="2026-11-20T10:00:00.000+00:00",
          text="A constructed posting. You will build services in Python and Go.", **extra) -> dict:
    data = {"id": i, "title": title, "employmentType": "FullTime", "location": "San Francisco",
            "secondaryLocations": [], "workplaceType": "Hybrid", "isListed": True,
            "jobUrl": f"https://jobs.ashbyhq.com/{board}/{i}", "publishedAt": published,
            "address": {"postalAddress": {"addressCountry": "United States", "addressRegion": "California",
                                          "addressLocality": "San Francisco"}},
            "descriptionPlain": text}
    data.update(extra)
    return data


def greenhouse(i, board="examplegh", title="Backend Software Engineer", place="Seattle, WA",
               published="2026-11-19T09:00:00-05:00", text="<p>A constructed posting in Python.</p>", **extra) -> dict:
    data = {"id": i, "title": title, "location": {"name": place},
            "absolute_url": f"https://job-boards.greenhouse.io/{board}/jobs/{i}",
            "metadata": [{"name": "Employment Type", "value": "Full-Time"}], "first_published": published,
            "updated_at": published, "content": escape(text)}
    data.update(extra)
    return data


def lever(i, board="examplelever", title="Software Engineer", place="New York, NY", created=1795500000000,
          text="A constructed posting.", **extra) -> dict:
    data = {"id": i, "text": title, "hostedUrl": f"https://jobs.lever.co/{board}/{i}", "country": "US",
            "workplaceType": "hybrid", "createdAt": created,
            "categories": {"commitment": "Full-time", "location": place, "allLocations": [place]},
            "descriptionPlain": text, "lists": [], "additionalPlain": ""}
    data.update(extra)
    return data


def answer(system, name, jobs, status=200) -> Response:
    if system == "lever":
        body = json.dumps(jobs).encode("utf-8")
    else:
        body = json.dumps({"_fixture": "CONSTRUCTED TEST FIXTURE", "jobs": jobs}).encode("utf-8")
    return Response(url=url(system, name), status=status, headers={"Content-Type": "application/json"}, body=body,
                    received_at="2026-11-20T13:00:00Z")


class PrivateWorkspace:
    """A temporary private folder with a constructed profile and an approved board list."""

    def __init__(self, board_entries=(("ashby", "example", "Example Co"),), profile_data=None):
        self.root = Path(tempfile.mkdtemp(prefix="job-agent-private-test-")).resolve()
        self.private = privacy.open_private_dir(self.root)
        for name in (privacy.IMPORTS, privacy.STATE, privacy.RUNS):
            (self.root / name).mkdir()
        self.write_profile(profile_data or PROFILE)
        self.set_boards(board_entries)
        self.screen, self.sleeps, self.hour = [], [], 0

    def write_profile(self, data):
        (self.root / privacy.PROFILE).write_text(json.dumps(data), encoding="utf-8")

    def set_boards(self, entries, approve=True):
        listed = [{"system": s, "name": n, "company": c} for s, n, c in entries]
        (self.root / privacy.BOARDS).write_text(json.dumps({"boards": listed, "approval": None}), encoding="utf-8")
        if approve:
            boards.approve(self.private, by="test", words="constructed approval for a test")

    def import_applications(self, records):
        data = {"source": "constructed", "rows_read": len(records), "applied": records, "imported_at": "test"}
        (self.root / privacy.IMPORTS / "2026-11-20T000000Z-applications.json").write_text(
            json.dumps(data), encoding="utf-8")

    def now(self):
        moment = TODAY.replace(hour=13 + self.hour)
        return moment

    def run(self, net, budgets=None, approve=None, monotonic=None):
        from job_agent.personal import run
        from .loop_helpers import Clock
        self.hour += 1
        return run.run(self.private, budgets=budgets, approve=approve, get=net, now=self.now,
                       monotonic=monotonic or Clock(), sleep=self.sleeps.append, say=self.screen.append, pause=0.5)

    def run_dirs(self):
        return sorted(p for p in (self.root / privacy.RUNS).iterdir() if p.is_dir())

    def state(self, system, name):
        path = self.root / privacy.STATE / f"{system}-{name}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def files(self):
        return sorted(p for p in self.root.rglob("*") if p.is_file())

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def application(company, title, link=None, status="Applied", applied_on="2026-11-15", posting=None) -> dict:
    from job_agent.personal import applications as apps
    key = apps.posting_key(link) if link else None
    return {"row": 2, "company": company, "title": title, "status": status, "applied_on": applied_on, "link": link,
            "canonical": apps.canonical(link) if link else None,
            "posting": posting or ({"system": key[0], "board": key[1], "id": key[2]} if key else None),
            "company_key": apps.company_key(company), "title_key": apps.title_key(title)}


# A constructed .xlsx, built the two ways a tracker can be saved: links as hyperlink relationships with inline
# strings (how the tracker was written), or as HYPERLINK formulas with shared strings (how Google Sheets saves).

def make_xlsx(path: Path, rows: list, links: dict = None, google: bool = False, sheet: str = "Roles") -> Path:
    """rows: lists of cell values (str or number); links: {"D2": url}. Returns the path."""
    links = links or {}
    shared, cells_xml = [], []
    for r, row in enumerate(rows, start=1):
        cells = []
        for c, value in enumerate(row):
            ref = f"{chr(65 + c)}{r}"
            if value is None:
                continue
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            elif google and ref in links:
                formula = escape(f'HYPERLINK("{links[ref]}","{value}")')
                cells.append(f'<c r="{ref}" t="str"><f>{formula}</f><v>{escape(value)}</v></c>')
            elif google:
                shared.append(value)
                cells.append(f'<c r="{ref}" t="s"><v>{len(shared) - 1}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
        cells_xml.append(f'<row r="{r}">{"".join(cells)}</row>')
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg = "http://schemas.openxmlformats.org/package/2006/relationships"
    hyper = ""
    sheet_rels = f'<Relationships xmlns="{pkg}">'
    if links and not google:
        hyper = "<hyperlinks>" + "".join(f'<hyperlink ref="{ref}" r:id="rId{i}"/>'
                                         for i, ref in enumerate(links, start=1)) + "</hyperlinks>"
        sheet_rels += "".join(f'<Relationship Id="rId{i}" Type="{rel}/hyperlink" Target="{escape(target)}" '
                              f'TargetMode="External"/>' for i, target in enumerate(links.values(), start=1))
    sheet_rels += "</Relationships>"
    sheet_xml = (f'<worksheet xmlns="{main}" xmlns:r="{rel}"><sheetData>{"".join(cells_xml)}</sheetData>'
                 f'{hyper}</worksheet>')
    workbook = (f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets><sheet name="Notes" sheetId="1" r:id="rId1"/>'
                f'<sheet name="{sheet}" sheetId="2" r:id="rId2"/></sheets></workbook>')
    workbook_rels = (f'<Relationships xmlns="{pkg}">'
                     f'<Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/>'
                     f'<Relationship Id="rId2" Type="{rel}/worksheet" Target="worksheets/sheet2.xml"/></Relationships>')
    with zipfile.ZipFile(path, "w") as book:
        book.writestr("xl/workbook.xml", workbook)
        book.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        book.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{main}"><sheetData/></worksheet>')
        book.writestr("xl/worksheets/sheet2.xml", sheet_xml)
        book.writestr("xl/worksheets/_rels/sheet2.xml.rels", sheet_rels)
        if shared:
            book.writestr("xl/sharedStrings.xml", f'<sst xmlns="{main}">' + "".join(
                f"<si><t>{escape(s)}</t></si>" for s in shared) + "</sst>")
    return path
