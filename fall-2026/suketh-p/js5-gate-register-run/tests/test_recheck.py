"""jobwatch/recheck.py: the recheck receipt in APPROVAL.md. A later lookup run at each posting's own
address (R6) is compared, posting by posting, with a saved proposal: the posting the answer names,
the lookup's outcome, and the content hash of the fields the proposal rests on (title, location,
description). Offline.

Written before the module exists. Every posting, capture and lookup here is made up (SYNTHETIC)."""

import contextlib
import gzip
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jobwatch import gate, postingchecks, recheck

BOARD = "greenhouse/alpha"
CAPTURED = "2026-12-11T14:42:38Z"
ISSUED = "2026-12-11T17:00:00Z"
LATER = "2026-12-11T21:06:44Z"


def job(key, *, title=None, location="Boston, MA", content="&lt;p&gt;Build things.&lt;/p&gt;"):
    return {"id": key, "title": title or f"Machine Learning Engineer {key}", "location": {"name": location},
            "absolute_url": f"https://job-boards.greenhouse.io/alpha/jobs/{key}", "content": content}


class Project(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        capture = self.root / "runs" / "capture"
        (capture / "raw").mkdir(parents=True)
        body = json.dumps({"jobs": [job(101), job(102), job(103)]}).encode("utf-8")
        (capture / "raw/greenhouse-alpha.body.gz").write_bytes(gzip.compress(body))
        self.write(capture / "trace.json", {"run_id": "capture", "events": [
            {"event": "request", "board": BOARD, "at": CAPTURED, "status": 200, "outcome": "usable",
             "raw": "raw/greenhouse-alpha.body.gz", "sha256": hashlib.sha256(body).hexdigest()}]})
        captured = postingchecks.read_capture(capture)
        items = []
        for key in ("101", "102"):
            posting = captured[(BOARD, key)]
            items.append({"board": BOARD, "key": key, "title": posting["title"], "location": posting["location"],
                          "url": posting["url"], "content_sha256": postingchecks.content_sha256(posting)})
        self.proposal = gate.new_proposal("P-T", items=items, issued_at=ISSUED,
                                          scope={"boards": [BOARD], "capture": {"run": "runs/capture"}})
        self.run_dir = self.root / "runs" / "recheck-1"
        (self.run_dir / "raw").mkdir(parents=True)
        self.items = [self.answer("101", job(101)), self.answer("102", job(102))]

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def answer(self, key, found, *, status=200, outcome="open"):
        body = json.dumps(found if found is not None else {"status": 404, "error": "Job not found"}).encode("utf-8")
        raw = f"raw/greenhouse-alpha-{key}.body.gz"
        (self.run_dir / raw).write_bytes(gzip.compress(body))
        return {"board": BOARD, "key": key, "url": f"https://boards-api.greenhouse.io/v1/boards/alpha/jobs/{key}",
                "status": status, "outcome": outcome, "requested_at": LATER, "raw": raw,
                "sha256": hashlib.sha256(body).hexdigest()}

    def receipt(self):
        self.write(self.run_dir / "trace.json", {"run_id": "recheck-1", "items": self.items})
        return recheck.receipt(self.proposal, run_dir="runs/recheck-1", root=self.root)


class RecheckTest(Project):
    def test_postings_that_come_back_the_same_leave_the_proposal_standing(self):
        found = self.receipt()
        self.assertEqual([item["result"] for item in found["items"]], ["unchanged", "unchanged"])
        self.assertTrue(found["stands"])
        self.assertEqual(found["next"], recheck.STANDS)

    def test_the_receipt_records_the_later_lookup_and_both_content_hashes(self):
        item = self.receipt()["items"][0]
        self.assertEqual((item["checked_at"], item["status"], item["outcome"], item["names"]),
                         (LATER, 200, "open", "101"))
        self.assertEqual(item["answer"], {"path": "runs/recheck-1/raw/greenhouse-alpha-101.body.gz",
                                          "sha256": self.items[0]["sha256"]})
        proposed = self.proposal["items"][0]["content_sha256"]
        self.assertEqual(item["content_sha256"], {"proposed": proposed, "now": proposed})
        self.assertEqual(item["changed_fields"], [])

    def test_the_receipt_names_the_proposal_by_its_fingerprint_and_the_run(self):
        found = self.receipt()
        self.assertEqual(found["schema"], "js5-recheck/1")
        self.assertEqual(found["proposal"], {"id": "P-T", "fingerprint": gate.fingerprint(self.proposal)})
        self.assertEqual(found["run"], {"path": "runs/recheck-1", "run_id": "recheck-1"})

    def test_a_changed_location_sends_a_revised_proposal_back_to_the_approver(self):
        self.items[1] = self.answer("102", job(102, location="London, UK"))
        found = self.receipt()
        item = found["items"][1]
        self.assertEqual((item["result"], item["changed_fields"]), ("changed", ["location"]))
        self.assertNotEqual(item["content_sha256"]["now"], item["content_sha256"]["proposed"])
        self.assertFalse(found["stands"])
        self.assertEqual(found["next"], recheck.BACK)

    def test_each_changed_field_is_named_in_order(self):
        self.items[0] = self.answer("101", job(101, title="Staff Engineer", content="&lt;p&gt;Ten years.&lt;/p&gt;"))
        self.assertEqual(self.receipt()["items"][0]["changed_fields"], ["title", "description"])

    def test_a_posting_no_longer_served_is_not_open(self):
        self.items[1] = self.answer("102", None, status=404, outcome="not found")
        found = self.receipt()
        item = found["items"][1]
        self.assertEqual((item["result"], item["status"], item["outcome"]), ("not open", 404, "not found"))
        self.assertEqual(item["answer"]["path"], "runs/recheck-1/raw/greenhouse-alpha-102.body.gz")
        self.assertIsNone(item["content_sha256"]["now"])
        self.assertFalse(found["stands"])

    def test_a_lookup_with_no_answer_is_not_open(self):
        self.items[1] = {"board": BOARD, "key": "102", "status": None, "outcome": "no response", "requested_at": LATER}
        item = self.receipt()["items"][1]
        self.assertEqual((item["result"], item["status"], item["answer"]), ("not open", None, None))

    def test_an_answer_that_names_another_posting_is_not_this_posting(self):
        self.items[1] = self.answer("102", job(103))
        found = self.receipt()
        item = found["items"][1]
        self.assertEqual((item["result"], item["names"]), ("another posting", "103"))
        self.assertIsNone(item["content_sha256"]["now"])
        self.assertFalse(found["stands"])

    def test_a_posting_the_run_did_not_look_up_is_not_looked_up(self):
        self.items = self.items[:1]
        found = self.receipt()
        item = found["items"][1]
        self.assertEqual((item["result"], item["checked_at"], item["status"], item["answer"]),
                         ("not looked up", None, None, None))
        self.assertFalse(found["stands"])

    def test_an_answer_that_does_not_match_its_trace_is_refused(self):
        self.items[0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "does not match the SHA-256 in its trace"):
            self.receipt()

    def test_an_open_record_with_no_saved_answer_is_refused(self):
        self.items[0] = {k: v for k, v in self.items[0].items() if k not in ("raw", "sha256")}
        with self.assertRaisesRegex(ValueError, "recorded open, but no answer was saved"):
            self.receipt()

    def test_each_posting_gets_one_line_on_screen_and_on_the_page(self):
        self.proposal = gate.new_proposal("P-T", issued_at=ISSUED, scope=self.proposal["scope"], items=[
            *self.proposal["items"],
            dict(self.proposal["items"][0], key="104", content_sha256="0" * 64),
            dict(self.proposal["items"][0], key="105"),
            dict(self.proposal["items"][0], key="106")])
        self.items = [self.answer("101", job(101)), self.answer("102", job(102, location="London, UK")),
                      self.answer("104", job(103)), self.answer("105", None, status=404, outcome="not found")]
        self.write(self.run_dir / "trace.json", {"run_id": "recheck-1", "items": self.items})
        self.write(self.root / "proposals/P-T.json", self.proposal)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = recheck.main(["--proposal", "proposals/P-T.json", "--run", "runs/recheck-1", "--out",
                                 "proposals/rechecks"], root=self.root)
        self.assertEqual(code, 0)
        lines = printed.getvalue().splitlines()
        details = {"101": "unchanged (open, HTTP 200, at 2026-12-11T21:06:44Z)",
                   "102": "changed (open, HTTP 200, at 2026-12-11T21:06:44Z; changed: location)",
                   "104": "another posting (open, HTTP 200, at 2026-12-11T21:06:44Z; the answer names posting 103)",
                   "105": "not open (not found, HTTP 404, at 2026-12-11T21:06:44Z)",
                   "106": "not looked up (no lookup in this run)"}
        self.assertEqual(lines[0], "recheck recheck-1 of P-T: 1 unchanged, 1 changed, 1 not open, 1 another posting, "
                                   "1 not looked up")
        self.assertEqual(lines[1:6], [f"  {BOARD} {key}: {text}" for key, text in details.items()])
        self.assertEqual(lines[6:], [f"  next: {recheck.BACK}", "  written: proposals/rechecks/recheck-1--P-T.json, "
                                                                 "proposals/rechecks/recheck-1--P-T.md"])
        page = (self.root / "proposals/rechecks/recheck-1--P-T.md").read_text(encoding="utf-8").splitlines()
        for key, text in details.items():
            result, rest = text.split(" (", 1)
            self.assertIn(f"| {BOARD} {key} | {result} | {rest[:-1]} |", page)

    def test_a_lookup_with_no_answer_shows_no_http_status(self):
        self.items[1] = {"board": BOARD, "key": "102", "status": None, "outcome": "no response", "requested_at": LATER}
        self.write(self.run_dir / "trace.json", {"run_id": "recheck-1", "items": self.items})
        page = recheck.markdown(recheck.receipt(self.proposal, run_dir="runs/recheck-1", root=self.root))
        self.assertIn(f"| {BOARD} 102 | not open | no response, at {LATER} |", page.splitlines())

    def test_the_command_writes_the_receipt_and_its_page_once(self):
        self.write(self.run_dir / "trace.json", {"run_id": "recheck-1", "items": self.items})
        self.write(self.root / "proposals/P-T.json", self.proposal)
        args = ["--proposal", "proposals/P-T.json", "--run", "runs/recheck-1", "--out", "proposals/rechecks"]
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            first = recheck.main(args, root=self.root)
            second = recheck.main(args, root=self.root)
        self.assertEqual((first, second), (0, 1))
        saved = json.loads((self.root / "proposals/rechecks/recheck-1--P-T.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, recheck.receipt(self.proposal, run_dir="runs/recheck-1", root=self.root))
        lines = printed.getvalue().splitlines()
        self.assertEqual(lines[0], "recheck recheck-1 of P-T: 2 unchanged")
        self.assertIn(f"  next: {recheck.STANDS}", lines)
        self.assertEqual(lines[-1], "refused: proposals/rechecks/recheck-1--P-T.json exists; a receipt is written once")
        page = (self.root / "proposals/rechecks/recheck-1--P-T.md").read_text(encoding="utf-8").splitlines()
        for line in ("# Recheck receipt: recheck-1 against P-T",
                     f"- Proposal: P-T, fingerprint (SHA-256) `{gate.fingerprint(self.proposal)}`",
                     "- Later lookups: `runs/recheck-1` (run recheck-1)",
                     f"- Next: {recheck.STANDS}",
                     "| Posting | Result | Details |"):
            with self.subTest(line=line):
                self.assertIn(line, page)

    def test_the_module_runs_as_a_command(self):
        self.write(self.run_dir / "trace.json", {"run_id": "recheck-1", "items": self.items})
        self.write(self.root / "proposals/P-T.json", self.proposal)
        done = subprocess.run([sys.executable, "-B", "-m", "jobwatch.recheck", "--root", str(self.root), "--proposal",
                               "proposals/P-T.json", "--run", "runs/recheck-1", "--out", "proposals/rechecks"],
                              capture_output=True, text=True, cwd=Path(__file__).resolve().parent.parent)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.splitlines()[0], "recheck recheck-1 of P-T: 2 unchanged")


class AfterTheCodeTest(Project):
    """Written after the code, for the 2 statements statement sweep 7 found (evidence/test-runs/)."""

    def test_the_project_root_is_the_js5_folder(self):
        self.assertEqual(recheck.PROJECT_ROOT, Path(__file__).resolve().parent.parent)

    def test_the_saved_receipt_ends_with_a_newline(self):
        self.write(self.run_dir / "trace.json", {"run_id": "recheck-1", "items": self.items})
        self.write(self.root / "proposals/P-T.json", self.proposal)
        with contextlib.redirect_stdout(io.StringIO()):
            recheck.main(["--proposal", "proposals/P-T.json", "--run", "runs/recheck-1", "--out", "proposals/rechecks"],
                         root=self.root)
        self.assertTrue((self.root / "proposals/rechecks/recheck-1--P-T.json").read_text(encoding="utf-8").endswith("}\n"))


if __name__ == "__main__":
    unittest.main()
