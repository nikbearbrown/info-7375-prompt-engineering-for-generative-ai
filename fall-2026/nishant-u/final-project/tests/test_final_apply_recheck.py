"""CONTRACT-FINAL.md item 1: apply re-checks every approved posting live and refuses if any is gone or
changed: "The approved batch is no longer valid. Require a fresh review and approval."

Written before the code. Every test drives agent5.cli in a temp root with CONSTRUCTED memory, a
CONSTRUCTED run and SIMULATED decisions; "live" responses come from a replay manifest, so nothing touches
the network. Greenhouse postings are re-checked with a per-job GET, Ashby postings by re-fetching the list,
within config/budgets.json (copied from this folder; agent4.budget refuses one that differs from PLAN.md).
"""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "2099-01-01-r9"
CREATED = datetime(2099, 1, 1, 12, 0, tzinfo=timezone.utc)
NOW = CREATED + timedelta(hours=1)
GH_LIST = "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true"
GH_JOB = "https://boards-api.greenhouse.io/v1/boards/{}/jobs/{}"
ASHBY_LIST = "https://api.ashbyhq.com/posting-api/job-board/poshmark"
MESSAGE = "The approved batch is no longer valid. Require a fresh review and approval."
TEXT = "<p>We use Python and SQL every day. " + "Build dashboards with the team. " * 12 + "</p>"


def cli(root, *args):
    from agent5 import cli as cli_mod
    out = io.StringIO()
    code, msg = 0, None
    with contextlib.redirect_stdout(out):
        try:
            cli_mod.main(["--root", str(root), *args])
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            msg = None if isinstance(e.code, int) else str(e.code)
    try:
        return code, json.loads(out.getvalue()), msg
    except ValueError:
        return code, out.getvalue(), msg


def gh_job(i, title, location="Boston, MA", content=TEXT):
    return {"id": i, "title": title, "location": {"name": location}, "content": content,
            "absolute_url": f"https://boards.greenhouse.io/x/jobs/{i}"}


def ashby_job(i, title, location="US California (Redwood City) - Office"):
    return {"id": i, "title": title, "location": location, "descriptionPlain": "Python and SQL. " * 30}


class Base(unittest.TestCase):
    GH = {"faire": [gh_job(101, "Data Analyst"), gh_job(102, "Data Scientist")],
          "instacart": [gh_job(201, "Analytics Engineer", "United States - Remote")]}
    ASHBY = [ashby_job("p-1", "Data Analyst")]

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="final-recheck-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        for rel in ("config/budgets.json", "PLAN.md"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, self.root / rel)
        self.write_run_and_memory()
        code, out, msg = cli(self.root, "propose", "--run-id", RUN_ID, "--created-at", CREATED.isoformat())
        self.assertEqual(code, 0, msg)
        self.proposal = self.root / out["proposal"]
        from agent5 import attention, gate
        batch = attention.batch(json.loads(self.proposal.read_text(encoding="utf-8")))
        self.fp = gate.fingerprint(batch)
        self.batch_keys = [e["key"] for e in batch["entries"]]
        code, _, msg = cli(self.root, "approve", "--proposal", str(self.proposal), "--decision-id", "d-1",
                           "--approver", "Nishant U", "--typed-prefix", self.fp[:12], "--now", CREATED.isoformat())
        self.assertEqual(code, 0, msg)
        self.live = {}            # url -> (status, body dict or bytes); default: the saved posting, unchanged
        self.calls_file = self.root / "replay" / "manifest.json"

    def write_run_and_memory(self):
        mem = {"version": 8, "postings": {}}
        for n, (system, board, jobs, url) in enumerate(
                [("greenhouse", b, j, GH_LIST.format(b)) for b, j in self.GH.items()]
                + [("ashby", "poshmark", self.ASHBY, ASHBY_LIST)], 1):
            worker = "W-ASHBY" if system == "ashby" else "W-GH"
            raw = self.root / "runs" / RUN_ID / worker / "raw"
            raw.mkdir(parents=True, exist_ok=True)
            body = json.dumps({"jobs": jobs}).encode("utf-8")
            stem = f"{n:02d}-{system}-{board}"
            (raw / f"{stem}.body").write_bytes(body)
            import hashlib
            (raw / f"{stem}.meta.json").write_text(json.dumps({
                "url": url, "sha256": hashlib.sha256(body).hexdigest(), "http_status": 200,
                "fetched_at": "2099-01-01T11:00:00+00:00", "mode": "constructed"}), encoding="utf-8")
            for j in jobs:
                loc = j["location"]["name"] if system == "greenhouse" else j["location"]
                mem["postings"][f"{system}:{board}:{j['id']}"] = {
                    "status": "live", "filter_verdict": "accept", "filter_version": 2, "source": url,
                    "title": j["title"], "last_seen": "2099-01-01T11:00:00+00:00",
                    "facts": [{"claim": "location", "value": loc, "verdict": "verified"}]}
        (self.root / "memory").mkdir(exist_ok=True)
        (self.root / "memory" / "memory.json").write_text(json.dumps(mem), encoding="utf-8")

    def manifest(self):
        """The replay manifest: per-job GETs for Greenhouse keys, the list for Ashby, with overrides."""
        folder = self.calls_file.parent
        folder.mkdir(parents=True, exist_ok=True)
        entries = {}
        for board, jobs in self.GH.items():
            for j in jobs:
                entries[GH_JOB.format(board, j["id"])] = (200, j)
        entries[ASHBY_LIST] = (200, {"jobs": self.ASHBY})
        entries.update(self.live)
        manifest = {}
        for n, (url, (status, body)) in enumerate(entries.items()):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            (folder / f"{n}.body").write_bytes(data)
            manifest[url] = {"status": status, "body": f"{n}.body", "fetched_at": NOW.isoformat()}
        self.calls_file.write_text(json.dumps(manifest), encoding="utf-8")
        return self.calls_file

    def apply(self, *extra):
        args = ["apply", "--decision", "d-1", "--now", NOW.isoformat()]
        if not extra:
            extra = ("--recheck-replay", str(self.manifest()))
        return cli(self.root, *args, *extra)

    def log(self):
        path = self.root / "approved" / "outcomes.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        return [json.loads(x) for x in lines if json.loads(x).get("outcome") == "apply"]

    def approved_md(self):
        return self.root / "approved" / "d-1.md"


class Unchanged(Base):
    def test_every_posting_live_and_unchanged_is_approved_and_the_recheck_is_logged(self):
        code, out, msg = self.apply()
        self.assertEqual(code, 0, (out, msg))
        self.assertTrue(self.approved_md().exists())
        rec = self.log()[-1]
        self.assertEqual(rec["result"], "approved")
        results = {e["key"]: e["result"] for e in rec["recheck"]["entries"]}
        self.assertEqual(set(results), set(self.batch_keys))
        self.assertEqual(set(results.values()), {"same"})
        self.assertEqual(rec["recheck"]["budget"]["requests_used"], 4)   # 3 per-job GETs + 1 Ashby list

    def test_without_live_or_a_replay_apply_refuses_and_sends_nothing(self):
        code, out, msg = cli(self.root, "apply", "--decision", "d-1", "--now", NOW.isoformat())
        self.assertNotEqual(code, 0)
        self.assertFalse(self.approved_md().exists())
        self.assertEqual(self.log()[-1]["reasons"], ["recheck_required"])
        self.assertIsNone(self.log()[-1].get("recheck"))


class GoneOrChanged(Base):
    def assert_refused(self, reason):
        code, out, msg = self.apply()
        self.assertEqual(code, 1, (out, msg))
        self.assertEqual(out["message"], MESSAGE)
        self.assertFalse(self.approved_md().exists())
        rec = self.log()[-1]
        self.assertEqual(rec["result"], "refused")
        self.assertIn(reason, rec["reasons"])
        return rec

    def test_a_greenhouse_posting_that_closed_is_refused(self):
        self.live[GH_JOB.format("faire", 101)] = (404, b'{"status": 404, "error": "Job not found"}')
        rec = self.assert_refused("recheck_gone")
        gone = [e for e in rec["recheck"]["entries"] if e["result"] == "gone"]
        self.assertEqual([e["key"] for e in gone], ["greenhouse:faire:101"])
        self.assertEqual(gone[0]["http_status"], 404)

    def test_an_ashby_posting_missing_from_the_list_is_refused(self):
        self.live[ASHBY_LIST] = (200, {"jobs": []})
        self.assert_refused("recheck_gone")

    def test_a_changed_title_location_or_text_is_refused(self):
        for change, job in (("title", gh_job(102, "Senior Data Scientist")),
                            ("location", gh_job(102, "Data Scientist", "Toronto, ON")),
                            ("text", gh_job(102, "Data Scientist", content=TEXT + "<p>Candidates must be authorized "
                                            "to work in the US without sponsorship.</p>"))):
            with self.subTest(change=change):
                self.setUp()
                self.live[GH_JOB.format("faire", 102)] = (200, job)
                rec = self.assert_refused("recheck_changed")
                entry = next(e for e in rec["recheck"]["entries"] if e["key"] == "greenhouse:faire:102")
                self.assertIn(change, entry["changed"])


class Unverified(Base):
    def test_a_5xx_is_retried_once_then_counts(self):
        url = GH_JOB.format("faire", 101)
        self.live[url] = (503, b"")
        # one retry is allowed: the replay serves the same 503 again, so the posting stays unverified
        code, out, _ = self.apply()
        self.assertEqual(code, 1)
        rec = self.log()[-1]
        self.assertIn("recheck_unverified", rec["reasons"])
        entry = next(e for e in rec["recheck"]["entries"] if e["key"] == "greenhouse:faire:101")
        self.assertEqual(entry["attempts"], 2)

    def test_403_429_and_3xx_are_unverified_without_a_retry(self):
        for status in (301, 403, 429):
            with self.subTest(status=status):
                self.setUp()
                self.live[GH_JOB.format("faire", 101)] = (status, b"")
                code, out, _ = self.apply()
                self.assertEqual(code, 1)
                entry = next(e for e in self.log()[-1]["recheck"]["entries"] if e["key"] == "greenhouse:faire:101")
                self.assertEqual((entry["result"], entry["attempts"]), ("unverified", 1))


class GateFirst(Base):
    def test_a_gate_refusal_sends_no_request(self):
        mem_path = self.root / "memory" / "memory.json"
        mem = json.loads(mem_path.read_text(encoding="utf-8"))
        mem["postings"]["greenhouse:faire:101"]["title"] = "Data Analyst II"       # fingerprint changes
        mem_path.write_text(json.dumps(mem), encoding="utf-8")
        code, out, _ = self.apply()
        self.assertEqual(code, 1)
        rec = self.log()[-1]
        self.assertIn("fingerprint", rec["reasons"])
        self.assertIsNone(rec.get("recheck"))


class Budget(Base):
    GH = {"faire": [gh_job(100 + i, f"Data Analyst {i}") for i in range(4)],
          "instacart": [gh_job(200 + i, f"Data Scientist {i}") for i in range(4)]}
    ASHBY = []

    def test_more_greenhouse_postings_than_the_per_job_budget_are_unverified_and_refused(self):
        code, out, _ = self.apply()
        self.assertEqual(code, 1)
        rec = self.log()[-1]
        self.assertIn("recheck_unverified", rec["reasons"])
        results = [e["result"] for e in rec["recheck"]["entries"]]
        self.assertEqual(results.count("same"), 6)
        self.assertEqual(results.count("unverified"), 2)
        self.assertEqual(rec["recheck"]["budget"]["requests_used"], 6)


if __name__ == "__main__":
    unittest.main()
