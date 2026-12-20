"""The gate against the independent checker (APPROVAL.md, Section 8): one whole run through the real gate, then
tools/check_approval.py on what it wrote.

The checker shares no code with the gate, so a run the gate calls good must pass every check, and a run edited
afterwards must fail one. The postings are made-up fixtures with the awkward text Section 2 names (a no-break
space, an id in decomposed Unicode, block and inline tags, any-case employment, Lever's list of places, location
facts). Boards answer from a fake: no network. Run from the repo root:
  python3 -m unittest tests.test_crosscheck_approval
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from job_agent import approval as gate
from job_agent import filter as flt
from job_agent import providers

REPO = Path(__file__).resolve().parent.parent
CHECKER = REPO / "tools" / "check_approval.py"
T0 = datetime(2026, 12, 7, 23, 0, 0, tzinfo=timezone.utc)

ASHBY = {"jobs": [
    {"id": "fixture-café-1", "title": "Software Engineer, Fixture 1", "jobUrl": "https://jobs.example/1",
     "location": "San Francisco, CA", "employmentType": "FullTime", "workplaceType": "Hybrid",
     "address": {"postalAddress": {"addressCountry": "United States", "addressRegion": "California",
                                   "addressLocality": "San Francisco"}},
     "secondaryLocations": [{"location": "New York, NY"}],
     "descriptionPlain": "FIXTURE posting 1.\n  Build   backend services in Python. "},
    {"id": "fixture-2", "title": "Backend Engineer, Fixture 2", "jobUrl": "https://jobs.example/2",
     "location": "Remote", "employmentType": "FullTime", "workplaceType": "Remote",
     "address": {"postalAddress": {"addressCountry": "United States"}},
     "descriptionPlain": "FIXTURE posting 2. Sponsorship available."},
]}
LEVER = [
    {"id": "fixture-3", "text": "Full-Stack Engineer, Fixture 3", "hostedUrl": "https://jobs.example/3",
     "categories": {"commitment": " FULL-TIME ", "allLocations": ["Seattle, WA", " Austin, TX "]},
     "country": "US", "workplaceType": "onsite", "descriptionPlain": "FIXTURE posting 3.",
     "lists": [{"text": "What you'll do", "content": "<ul><li>Ship <b>features</b></li><li>Own services</li></ul>"}],
     "additionalPlain": "Equal opportunity.", "createdAt": 1796000000000},
]


class Reply:
    def __init__(self, url, body):
        self.url, self.status, self.body = url, 200, body
        self.received_at, self.headers = "2026-12-07T23:30:00Z", {}


class GateAgainstChecker(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        for name in ("js5/approvals", "js5/queue", "js5/runs", "persona"):
            (self.repo / name).mkdir(parents=True)
        shutil.copy(flt.FILTER_MD, self.repo / "FILTER.md")
        shutil.copy(flt.JANE, self.repo / "persona" / flt.JANE.name)
        self.answers = {"ashby": json.dumps(ASHBY).encode("utf-8"), "lever": json.dumps(LEVER).encode("utf-8")}

    def get(self, url):
        return Reply(url, self.answers["lever" if "lever" in url else "ashby"])

    def postings(self):
        found = []
        for system, board in (("ashby", "openai"), ("lever", "fixture")):
            for raw in providers.read(system, 200, self.answers[system]):
                found.append(gate.bound_posting(system, board, raw))
        return found

    def run_gate(self, outcomes=("approve", "refuse", "approve")):
        files = gate.gate_files(self.repo)
        postings = self.postings()
        proposal = gate.new_proposal(postings, filter_version=flt.load_rules(self.repo / "FILTER.md")["version"],
                                     profile_sha256=gate.sha256_file(self.repo / "persona" / flt.JANE.name),
                                     answers_from={"ashby:openai": "fixture-run", "lever:fixture": "fixture-run"},
                                     now=T0)
        folder = gate.save_proposal(proposal, self.repo / "js5" / "approvals")
        gate.review(folder, T0)
        gate.decide(folder, [{"system": p["system"], "board": p["board"], "id": p["id"], "outcome": kind,
                              "reason": f"fixture reason {n}"} for n, (p, kind) in enumerate(zip(postings, outcomes))],
                    confirmation=proposal["fingerprint"][:8], approver="aravind", now=T0 + timedelta(minutes=20))

        def fetch_boards(boards, now):
            return gate.fetch_fresh(boards, now, runs_root=self.repo / "js5" / "runs", get=self.get, files=files,
                                    rules_path=self.repo / "FILTER.md",
                                    profile_path=self.repo / "persona" / flt.JANE.name)
        said = gate.use(folder, T0 + timedelta(minutes=30), fetch_boards=fetch_boards,
                        queue_root=self.repo / "js5" / "queue")
        self.assertEqual(said["status"], "used", said)
        return folder

    def check(self, folder):
        done = subprocess.run([sys.executable, str(CHECKER), str(folder), "--repo", str(self.repo),
                               "--queue", str(self.repo / "js5" / "queue")], capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_a_run_the_gate_calls_good_passes_every_check(self):
        code, said = self.check(self.run_gate())
        self.assertEqual(code, 0, said)
        self.assertNotIn("FAIL", said)

    def test_a_queued_posting_edited_afterwards_fails(self):
        self.run_gate()
        queue = self.repo / "js5" / "queue" / "queue.v1.json"
        data = json.loads(queue.read_text(encoding="utf-8"))
        data["postings"][0]["description"] += " Edited by hand."
        queue.write_text(json.dumps(data), encoding="utf-8")
        code, said = self.check(next((self.repo / "js5" / "approvals").iterdir()))
        self.assertEqual(code, 1, said)

    def test_a_saved_fresh_answer_edited_afterwards_fails(self):
        import gzip
        folder = self.run_gate()
        saved = next((self.repo / "js5" / "runs").glob("*-gate-use/boards/lever-fixture/attempt-1.json.gz"))
        data = json.loads(gzip.decompress(saved.read_bytes()))
        data[0]["categories"]["allLocations"] = ["Toronto, ON"]
        saved.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))
        code, said = self.check(folder)
        self.assertNotEqual(code, 0, said)


if __name__ == "__main__":
    unittest.main()
