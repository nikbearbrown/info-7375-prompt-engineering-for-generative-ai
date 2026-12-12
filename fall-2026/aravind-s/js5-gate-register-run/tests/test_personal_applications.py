"""PERSONAL.md, Past applications: the tracker read with zipfile and XML only, the keys, and the two checks.

Every workbook here is CONSTRUCTED by personal_helpers.make_xlsx, in the two shapes a tracker can have.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from job_agent.errors import BrokenInput
from job_agent.personal import applications as apps
from job_agent.personal import xlsx

from .personal_helpers import PrivateWorkspace, application, make_xlsx

HEADER = ["#", "Tier", "Company", "Role (opens posting)", "Action", "Status", "Date applied"]
ROWS = [
    HEADER,
    [1, "1A", "Example Co", "Software Engineer (New Grad)", "Apply", "Applied", 46341],
    [2, "1A", "Other Labs", "Backend Engineer", "Apply", "Applied?", None],
    [3, "1B", "Third Inc", "Platform Engineer", "Apply", "Not applied", None],
    [4, "2", "Fourth", "Full Stack Engineer", "Apply", "Rejected", "11/12/2026"],
]
LINKS = {"D2": "https://jobs.ashbyhq.com/Example/0f0e0d0c-0b0a-4909-8807-060504030201?utm_source=x",
         "D3": "https://job-boards.greenhouse.io/otherlabs/jobs/4730836005",
         "D4": "https://jobs.lever.co/third/11111111-2222-4333-8444-555555555555",
         "D5": "https://careers.example.com/jobs/listing?gh_jid=987654&gh_src=abc"}


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def read(self, google=False):
        path = make_xlsx(self.dir / ("google.xlsx" if google else "tracker.xlsx"), ROWS, LINKS, google=google)
        return apps.read_tracker(path)

    def test_both_shapes_read_the_same(self):
        for google in (False, True):
            with self.subTest(google=google):
                data = self.read(google)
                self.assertEqual(data["rows_read"], 4)
                self.assertEqual(data["statuses"], {"Applied": 1, "Applied?": 1, "Not applied": 1, "Rejected": 1})
                self.assertEqual([r["company"] for r in data["applied"]], ["Example Co", "Other Labs", "Fourth"])
                first, second, third = data["applied"]
                self.assertEqual(first["applied_on"], "2026-11-15")  # Excel's serial day 46341
                self.assertIsNone(second["applied_on"])
                self.assertEqual(third["applied_on"], "2026-11-12")
                self.assertEqual(first["posting"], {"system": "ashby", "board": "example",
                                                    "id": "0f0e0d0c-0b0a-4909-8807-060504030201"})
                self.assertEqual(second["posting"], {"system": "greenhouse", "board": "otherlabs", "id": "4730836005"})
                self.assertEqual(third["posting"], {"system": "greenhouse", "board": None, "id": "987654"})
                self.assertEqual(first["title_key"], "software engineer new grad")

    def test_the_tracker_is_only_read(self):
        path = make_xlsx(self.dir / "tracker.xlsx", ROWS, LINKS)
        before = path.read_bytes()
        apps.read_tracker(path)
        self.assertEqual(path.read_bytes(), before)

    def test_a_tracker_without_the_needed_columns_is_broken_input(self):
        path = make_xlsx(self.dir / "t.xlsx", [["Company", "Role"], ["A", "B"]])
        with self.assertRaises(BrokenInput) as caught:
            apps.read_tracker(path)
        self.assertIn("status", str(caught.exception))

    def test_a_file_that_is_not_xlsx_is_broken_input(self):
        path = self.dir / "t.xlsx"
        path.write_text("not a zip", encoding="utf-8")
        with self.assertRaises(BrokenInput):
            apps.read_tracker(path)

    def test_dates(self):
        self.assertEqual(xlsx.as_date("46342"), "2026-11-16")
        self.assertEqual(xlsx.as_date("2026-11-16"), "2026-11-16")
        self.assertEqual(xlsx.as_date("Nov 16, 2026"), "2026-11-16")
        self.assertIsNone(xlsx.as_date("soon"))
        self.assertIsNone(xlsx.as_date("12"))


class KeysTest(unittest.TestCase):
    def test_canonical_drops_tracking_and_sorts(self):
        self.assertEqual(apps.canonical("HTTPS://Jobs.Lever.co/Acme/abc/apply?lever-source=x&b=2&a=1&utm_x=3"),
                         "https://jobs.lever.co/acme/abc?a=1&b=2")
        self.assertEqual(apps.canonical("https://jobs.ashbyhq.com/acme/abc/application"),
                         apps.canonical("https://jobs.ashbyhq.com/acme/abc"))

    def test_title_and_company_keys(self):
        self.assertEqual(apps.title_key("Software Engineer - New Grad"), apps.title_key("Software Engineer, New Grad"))
        self.assertEqual(apps.title_key("R&D Engineer"), "r and d engineer")
        self.assertEqual(apps.company_key("Scale AI"), "scaleai")


class MatchTest(unittest.TestCase):
    def setUp(self):
        self.applied = apps.Applied([
            application("Example Co", "Software Engineer (New Grad)",
                        link="https://jobs.ashbyhq.com/example/0f0e0d0c-0b0a-4909-8807-060504030201"),
            application("Other Labs", "Backend Engineer", link="https://careers.example.com/x?gh_jid=987654",
                        status="Applied?", applied_on=None),
        ])

    def test_the_same_posting_is_found_by_id_or_by_gh_jid(self):
        found = self.applied.exact("ashby", "Example", {"id": "0f0e0d0c-0b0a-4909-8807-060504030201"})
        self.assertEqual(found["company"], "Example Co")
        self.assertIsNotNone(self.applied.exact("greenhouse", "otherlabs", {"id": "987654"}))
        self.assertIsNone(self.applied.exact("ashby", "example", {"id": "another-id"}))

    def test_a_repost_is_the_same_company_and_title_at_a_new_link(self):
        posting = {"id": "new-id", "title": "Software Engineer - New Grad", "jobUrl": "https://jobs.ashbyhq.com/x/new"}
        found = self.applied.repost("ashby", "example", "Example Co", posting)
        self.assertEqual(found["applied_on"], "2026-11-15")
        self.assertEqual(apps.when(found), "you applied on 2026-11-15")
        self.assertIsNone(self.applied.repost("ashby", "example", "Example Co", {"title": "Staff Engineer"}))

    def test_when_there_is_no_date_the_status_is_quoted(self):
        record = self.applied.records[1]
        self.assertEqual(apps.when(record), 'your tracker says "Applied?" (no date recorded)')


class ImportFileTest(unittest.TestCase):
    def setUp(self):
        self.space = PrivateWorkspace()
        self.addCleanup(self.space.cleanup)

    def test_each_import_is_a_new_file_and_the_newest_is_read(self):
        from datetime import datetime, timezone
        first = apps.write_import(self.space.private, {"applied": [], "source": "a"},
                                  now=lambda: datetime(2026, 11, 20, 1, tzinfo=timezone.utc))
        second = apps.write_import(self.space.private, {"applied": [], "source": "b"},
                                   now=lambda: datetime(2026, 11, 20, 2, tzinfo=timezone.utc))
        self.assertNotEqual(first, second)
        path, data = apps.newest(self.space.private, self.space.private.files())
        self.assertEqual((path, data["source"]), (second, "b"))
        with self.assertRaises(FileExistsError):  # an import that exists is never replaced
            apps.write_import(self.space.private, {"applied": []},
                              now=lambda: datetime(2026, 11, 20, 2, tzinfo=timezone.utc))
        self.assertEqual(json.loads(second.read_text(encoding="utf-8"))["_private"][:12], "PRIVATE-MODE")


if __name__ == "__main__":
    unittest.main()
