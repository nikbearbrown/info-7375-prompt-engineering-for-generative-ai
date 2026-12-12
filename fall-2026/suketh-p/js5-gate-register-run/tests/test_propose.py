"""jobwatch/propose.py: the queue of postings the agent does not skip, in the filter's rank order,
and one batch proposal for the gate (jobwatch.gate.new_proposal), each posting with its four checks
and their evidence. Offline.

Written before the module exists. Every posting, capture and lookup here is made up (SYNTHETIC)."""

import datetime as dt
import gzip
import hashlib
import html
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from jobwatch import gate, postingchecks, propose

CAPTURED = "2026-12-11T14:42:38Z"
ISSUED = "2026-12-11T17:00:00Z"
SILENT, HEDGED, CITIZEN = "Build things.", "Visa sponsorship is decided case by case.", \
    "U.S. citizenship is required for this role."
TEXTS = {103: CITIZEN, 105: HEDGED}


def gh(key):
    return {"id": key, "title": f"Machine Learning Engineer {key}", "location": {"name": "Boston, MA"},
            "absolute_url": f"https://job-boards.greenhouse.io/alpha/jobs/{key}",
            "content": html.escape(f"<p>{TEXTS.get(key, SILENT)}</p>")}


KEYS = (101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112)
ALPHA = [gh(key) for key in KEYS]
# The filter keeps all but 110, ranked by key; 103 is then skipped by the authorization check.
AUDIT = [{"board": "greenhouse/alpha", "key": str(key), "fate": "rejected" if key == 110 else "kept",
          "rank": None if key == 110 else key - 100, "reasons": ["location"] if key == 110 else [],
          "review_reasons": [], "filter_version": "v0.2"} for key in KEYS]
QUEUED = ["101", "102", "104", "105", "106", "107", "108", "109", "111", "112"]


def lookup(key, outcome, status, at):
    return {"board": "greenhouse/alpha", "key": key, "role": "shortlisted", "status": status, "outcome": outcome,
            "requested_at": at, "raw": f"raw/greenhouse-alpha-{key}.body.gz",
            "sha256": hashlib.sha256(f"answer {key}".encode("utf-8")).hexdigest()}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Project(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.capture = self.root / "runs" / "capture"
        (self.capture / "raw").mkdir(parents=True)
        body = json.dumps({"jobs": ALPHA}).encode("utf-8")
        (self.capture / "raw/greenhouse-alpha.body.gz").write_bytes(gzip.compress(body))
        self.write(self.capture / "trace.json", {"run_id": "capture", "events": [
            {"event": "request", "board": "greenhouse/alpha", "at": CAPTURED, "status": 200, "outcome": "usable",
             "raw": "raw/greenhouse-alpha.body.gz", "sha256": hashlib.sha256(body).hexdigest()}]})
        self.audit = self.root / "audit.jsonl"
        self.audit.write_text("".join(json.dumps(r) + "\n" for r in AUDIT), encoding="utf-8")
        self.earlier = self.root / "runs" / "lookups-1"
        self.earlier.mkdir()
        self.write(self.earlier / "trace.json", {"run_id": "lookups-1", "items": []})
        self.shortlist = self.root / "runs" / "shortlist-1"
        self.shortlist.mkdir()
        self.write(self.shortlist / "trace.json", {"run_id": "shortlist-1", "items": [
            lookup("101", "open", 200, "2026-12-11T16:00:00Z"), lookup("102", "not found", 404, "2026-12-11T16:00:01Z")]})
        self.persona = self.root / "persona.json"
        self.write(self.persona, {"name": "SYNTHETIC"})
        self.queue_file = self.root / "proposals" / "queue.json"

    def write(self, path, data):
        path.write_text(json.dumps(data), encoding="utf-8")

    def queue(self):
        return propose.queue(capture=self.capture, audit=self.audit, lookups=[self.earlier])

    def write_queue(self):
        self.queue_file.parent.mkdir(exist_ok=True)
        self.write(self.queue_file, self.queue())

    def proposal(self, **changes):
        self.write_queue()
        options = dict(queue=self.queue_file, batch=1, lookups=[self.earlier, self.shortlist], persona=self.persona,
                       issued_at=ISSUED)
        options.update(changes)
        return propose.proposal("P-TEST-1", **options)


class QueueTest(Project):
    def test_the_queue_is_every_posting_the_agent_does_not_skip_in_rank_order(self):
        found = self.queue()
        self.assertEqual([entry["key"] for entry in found["items"]], QUEUED)
        self.assertEqual(found["items"][3], {"rank": 5, "board": "greenhouse/alpha", "key": "105",
                                             "title": "Machine Learning Engineer 105", "verdict": "escalate",
                                             "reasons": ["sponsorship wording is hedged"]})
        self.assertEqual(found["items"][0]["verdict"], "keep")

    def test_the_queue_records_what_it_was_made_from(self):
        found = self.queue()
        self.assertEqual(found["schema"], "js5-queue/1")
        self.assertEqual(found["batch_size"], gate.REVIEW_BUDGET)
        self.assertEqual(found["boards"], ["greenhouse/alpha"])
        self.assertEqual(found["capture"], {"run": self.capture.as_posix(),
                                            "captured_at": {"greenhouse/alpha": CAPTURED}})
        self.assertEqual(found["filter"], {"version": "v0.2", "audit": self.audit.as_posix(), "sha256": sha(self.audit)})
        self.assertEqual(found["lookups"], [self.earlier.as_posix()])


class ProposalTest(Project):
    def test_batch_1_is_the_first_eight_in_the_queue_with_the_rest_deferred(self):
        found = self.proposal()
        self.assertEqual([item["key"] for item in found["items"]], QUEUED[:8])
        self.assertEqual(found["batch"], {"index": 1, "size": 8, "queue_total": 10,
                                          "deferred_keys": ["greenhouse/alpha 111", "greenhouse/alpha 112"]})
        self.assertEqual([item["key"] for item in self.proposal(batch=2)["items"]], ["111", "112"])

    def test_each_posting_carries_its_checks_from_the_capture_and_the_latest_lookups(self):
        found = self.proposal()
        postings = postingchecks.read_capture(self.capture)
        lookups = postingchecks.read_lookups([self.earlier, self.shortlist])
        for item in found["items"]:
            with self.subTest(key=item["key"]):
                where = ("greenhouse/alpha", item["key"])
                self.assertEqual(item, postingchecks.gate_item(
                    postings[where], postingchecks.checks_for(where[0], postings[where], lookups.get(where))))
        self.assertEqual(found["items"][0]["checks"]["live"]["status"], "live")
        self.assertEqual(found["items"][1]["checks"]["live"]["status"], "unavailable")
        self.assertNotIn("live", found["items"][2]["checks"])

    def test_the_scope_names_boards_capture_filter_persona_and_queue(self):
        found = self.proposal()
        queue = json.loads(self.queue_file.read_text(encoding="utf-8"))
        self.assertEqual(found["scope"], {"boards": ["greenhouse/alpha"], "capture": queue["capture"],
                                          "filter": queue["filter"],
                                          "persona": {"path": self.persona.as_posix(), "sha256": sha(self.persona)},
                                          "queue": {"path": self.queue_file.as_posix(), "sha256": sha(self.queue_file)},
                                          "lookups": [self.earlier.as_posix(), self.shortlist.as_posix()]})
        self.assertEqual((found["id"], found["issued_at"], found["expires_at"]),
                         ("P-TEST-1", ISSUED, "2026-12-12T17:00:00Z"))

    def test_a_smaller_batch_takes_only_the_named_postings_of_that_batch(self):
        found = self.proposal(postings=["greenhouse/alpha 104", "greenhouse/alpha 101"])
        self.assertEqual([item["key"] for item in found["items"]], ["101", "104"])
        self.assertEqual(found["batch"]["deferred_keys"],
                         [f"greenhouse/alpha {key}" for key in QUEUED if key not in ("101", "104")])
        with self.assertRaisesRegex(ValueError, "greenhouse/alpha 111"):
            self.proposal(postings=["greenhouse/alpha 111"])

    def test_a_batch_past_the_end_of_the_queue_is_refused(self):
        with self.assertRaisesRegex(ValueError, "batch 3"):
            self.proposal(batch=3)


class CommandTest(Project):
    def test_queue_then_proposal_write_their_files_and_print_the_fingerprint(self):
        out = self.root / "proposals"
        with redirect_stdout(io.StringIO()) as printed:
            propose.main(["queue", "--capture", str(self.capture), "--audit", str(self.audit),
                          "--lookups", str(self.earlier), "--out", str(self.queue_file)])
        self.assertEqual(printed.getvalue().splitlines(), [
            "queue: 10 postings the agent does not skip, in 2 batches of up to 8",
            f"  written: {self.queue_file.as_posix()}"])
        with redirect_stdout(io.StringIO()) as printed:
            propose.main(["proposal", "--id", "P-TEST-1", "--queue", str(self.queue_file), "--batch", "1",
                          "--posting", "greenhouse/alpha 101", "--posting", "greenhouse/alpha 105",
                          "--lookups", str(self.earlier), "--lookups", str(self.shortlist),
                          "--persona", str(self.persona), "--issued-at", ISSUED, "--out", str(out)])
        saved = json.loads((out / "P-TEST-1.json").read_text(encoding="utf-8"))
        fingerprint = gate.fingerprint(saved)
        self.assertEqual(saved, propose.proposal("P-TEST-1", queue=self.queue_file, batch=1,
                                                 postings=["greenhouse/alpha 101", "greenhouse/alpha 105"],
                                                 lookups=[self.earlier, self.shortlist], persona=self.persona,
                                                 issued_at=ISSUED))
        self.assertEqual(printed.getvalue().splitlines(), [
            f"proposal P-TEST-1: batch 1, 2 postings of 10 in the queue; expires 2026-12-12T17:00:00Z",
            f"  fingerprint (SHA-256): {fingerprint}",
            f"  written: {out.as_posix()}/P-TEST-1.json, {out.as_posix()}/P-TEST-1.md"])
        page = (out / "P-TEST-1.md").read_text(encoding="utf-8").splitlines()
        for line in (f"Fingerprint (SHA-256): `{fingerprint}`",
                     "## 2. Machine Learning Engineer 105",
                     "- Authorization: hedged: Visa sponsorship is decided case by case.",
                     "- Live: live, checked 2026-12-11T16:00:00Z",
                     "- Pay: pay not stated"):
            with self.subTest(line=line):
                self.assertIn(line, page)


class AfterTheCodeTest(Project):
    """Written after the code, for what statement sweep 5 found (evidence/test-runs/)."""

    def test_an_audit_that_lists_other_postings_than_the_capture_is_refused(self):
        self.audit.write_text("".join(json.dumps(r) + "\n" for r in AUDIT[:-1]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "audit"):
            self.queue()

    def test_the_queue_follows_the_filter_rank_not_the_capture_order(self):
        reranked = [dict(r, rank=None if r["rank"] is None else 200 - int(r["key"])) for r in AUDIT]
        self.audit.write_text("".join(json.dumps(r) + "\n" for r in reranked), encoding="utf-8")
        self.assertEqual([entry["key"] for entry in self.queue()["items"]], QUEUED[::-1])

    def test_without_issued_at_the_proposal_is_issued_now_in_a_new_folder(self):
        self.write_queue()
        out = self.root / "new" / "proposals"
        before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        with redirect_stdout(io.StringIO()):
            propose.main(["proposal", "--id", "P-NOW", "--queue", str(self.queue_file), "--batch", "1",
                          "--lookups", str(self.earlier), "--persona", str(self.persona), "--out", str(out)])
        saved = json.loads((out / "P-NOW.json").read_text(encoding="utf-8"))
        issued = dt.datetime.strptime(saved["issued_at"], gate.TIME_FORMAT).replace(tzinfo=dt.timezone.utc)
        self.assertLessEqual(before, issued)
        self.assertLess(issued - before, dt.timedelta(minutes=5))
        self.assertTrue((out / "P-NOW.md").exists())

    def test_the_module_runs_as_a_command(self):
        done = subprocess.run([sys.executable, "-B", "-m", "jobwatch.propose", "queue", "--capture", str(self.capture),
                               "--audit", str(self.audit), "--out", str(self.queue_file)], capture_output=True,
                              text=True, cwd=Path(__file__).resolve().parent.parent)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(self.queue_file.exists())


if __name__ == "__main__":
    unittest.main()
