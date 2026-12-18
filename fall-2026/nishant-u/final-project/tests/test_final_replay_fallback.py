"""Tests for agent5.replay_fallback: the SIMULATED re-check replay for the controlled failure, used only if
nothing in the approved batch has closed by the time of the live apply. Written before the code (2026-12-18).

The replay answers every posting in the reviewed batch from the run's saved list bodies, unchanged, except
one key chosen by Nishant U on the command line (no default), which answers 404 (Greenhouse) or is left out
of the board's list (Ashby). Every file it writes says SIMULATED.
"""
import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from agent4.http import ReplayClient
from agent5 import attention, recheck

FOLDER = Path(__file__).resolve().parent.parent
RUN = "2099-01-01-run"
GH = [{"id": 101, "title": "Data Analyst", "location": {"name": "Boston, MA"}, "content": "&lt;p&gt;SQL and Python.&lt;/p&gt;",
       "absolute_url": "https://example.com/101"},
      {"id": 102, "title": "Data Scientist", "location": {"name": "New York, NY"}, "content": "&lt;p&gt;Python.&lt;/p&gt;",
       "absolute_url": "https://example.com/102"}]
ASHBY = [{"id": "a-1", "title": "Analytics Engineer", "location": "Remote", "descriptionPlain": "dbt and SQL."},
         {"id": "a-2", "title": "Data Analyst", "location": "Remote", "descriptionPlain": "SQL."}]


def make_root(tc):
    root = Path(tempfile.mkdtemp())
    tc.addCleanup(shutil.rmtree, root, ignore_errors=True)
    for rel in ("config/budgets.json", "PLAN.md"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(FOLDER / rel, root / rel)
    for worker, name, body in (("W-GH", "01-greenhouse-faire", {"jobs": GH}),
                               ("W-ASHBY", "01-ashby-poshmark", {"jobs": ASHBY})):
        raw = root / "runs" / RUN / worker / "raw"
        raw.mkdir(parents=True)
        (raw / f"{name}.body").write_text(json.dumps(body), encoding="utf-8")
        (raw / f"{name}.meta.json").write_text(json.dumps({"http_status": 200, "fetched_at": "2099-01-01T00:00:00+00:00"}),
                                               encoding="utf-8")
    saved = recheck.saved_postings(root / "runs" / RUN)
    entries = [{"key": k, "title": p["title"], "location": p["location"]} for k, p in saved.items()]
    proposal = {"run_id": RUN, "run_date": "2099-01-01", "scope": ["ashby:poshmark", "greenhouse:faire"],
                "created_at": "2099-01-01T00:00:00+00:00", "expires_at": "2099-01-03T00:00:00+00:00", "entries": entries}
    path = root / "proposal.json"
    path.write_text(json.dumps(proposal), encoding="utf-8")
    return root, path, proposal


def run_recheck(root, proposal, manifest):
    return recheck.recheck(root, attention.batch(proposal), root / "runs" / RUN, ReplayClient(manifest), time.monotonic)


class ReplayFallback(unittest.TestCase):
    def setUp(self):
        from agent5 import replay_fallback
        self.rf = replay_fallback

    def test_greenhouse_key_gone_others_same(self):
        root, path, proposal = make_root(self)
        manifest = self.rf.build(root, path, "greenhouse:faire:101", root / "replay")
        r = run_recheck(root, proposal, manifest)
        by = {e["key"]: e["result"] for e in r["entries"]}
        self.assertEqual(by.pop("greenhouse:faire:101"), "gone")
        self.assertEqual(set(by.values()), {"same"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["reasons"], ["recheck_gone"])

    def test_ashby_key_left_out_of_list(self):
        root, path, proposal = make_root(self)
        manifest = self.rf.build(root, path, "ashby:poshmark:a-2", root / "replay")
        by = {e["key"]: e["result"] for e in run_recheck(root, proposal, manifest)["entries"]}
        self.assertEqual(by["ashby:poshmark:a-2"], "gone")
        self.assertEqual(by["ashby:poshmark:a-1"], "same")

    def test_key_not_in_batch_refused(self):
        root, path, _ = make_root(self)
        with self.assertRaises(ValueError):
            self.rf.build(root, path, "greenhouse:faire:999", root / "replay")
        self.assertFalse((root / "replay").exists())

    def test_existing_folder_never_overwritten(self):
        root, path, _ = make_root(self)
        (root / "replay").mkdir()
        with self.assertRaises(FileExistsError):
            self.rf.build(root, path, "greenhouse:faire:101", root / "replay")

    def test_every_written_file_says_simulated(self):
        root, path, _ = make_root(self)
        manifest = self.rf.build(root, path, "greenhouse:faire:101", root / "replay")
        label = (manifest.parent / "LABEL.md").read_text(encoding="utf-8")
        self.assertIn("SIMULATED", label)
        self.assertIn("greenhouse:faire:101", label)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertIn("SIMULATED", data["_label"]["status"])
        self.assertIn("SIMULATED", manifest.parent.name.upper() + label)

    def test_manifest_covers_only_the_batch(self):
        root, path, proposal = make_root(self)
        manifest = self.rf.build(root, path, "greenhouse:faire:101", root / "replay")
        urls = {u for u in json.loads(manifest.read_text(encoding="utf-8")) if not u.startswith("_")}
        self.assertEqual(urls, {"https://boards-api.greenhouse.io/v1/boards/faire/jobs/101",
                                "https://boards-api.greenhouse.io/v1/boards/faire/jobs/102",
                                "https://api.ashbyhq.com/posting-api/job-board/poshmark"})

    def test_cli_requires_gone_key(self):
        root, path, _ = make_root(self)
        with self.assertRaises(SystemExit):
            self.rf.main(["--root", str(root), "--proposal", str(path), "--out", str(root / "replay")])


if __name__ == "__main__":
    unittest.main()
