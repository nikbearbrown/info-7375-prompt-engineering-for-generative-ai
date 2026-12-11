"""checks/lookup_check.py: an independent recomputation of one lookup run. It reads the plan,
the trace and the saved answers with the standard library only (never jobwatch) and flags every
recorded outcome that the planned address and the saved answer do not support. APPROVAL.md
counts "a separate parser that reads the raw responses and imports no jobwatch code" as
independent; the student's prediction (failure/PREDICTION.md) names the case it must catch: a
valid 200 for a different posting recorded as "open".

Written before the script exists. Every plan, trace and answer here is made up (SYNTHETIC)."""

import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "checks" / "lookup_check.py"
D = "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/"


def answer(key):
    return json.dumps({"id": int(key), "title": f"Engineer {key}",
                       "absolute_url": f"https://databricks.com/company/careers/open-positions/job?gh_jid={key}"}).encode()


NOT_FOUND = b'{"status":404,"error":"Job not found"}'


class LookupCheckTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.run_dir = Path(folder.name) / "runs" / "S1"
        (self.run_dir / "raw").mkdir(parents=True)
        self.plan = {"run_id": "S1", "items": [{"board": "greenhouse/databricks", "key": key, "url": D + key}
                                               for key in ("1", "2")]}
        self.items = [self.record("1", 200, "open", answer("1")), self.record("2", 404, "not found", NOT_FOUND)]

    def record(self, key, status, outcome, body, saved_as=None):
        raw = f"raw/greenhouse-databricks-{saved_as or key}.body.gz"
        (self.run_dir / raw).write_bytes(gzip.compress(body))
        return {"board": "greenhouse/databricks", "key": key, "url": D + key, "status": status, "outcome": outcome,
                "requested_at": "2026-12-11T16:27:45Z", "raw": raw, "sha256": hashlib.sha256(body).hexdigest()}

    def check(self):
        (self.run_dir / "plan.json").write_text(json.dumps(self.plan), encoding="utf-8")
        (self.run_dir / "trace.json").write_text(json.dumps({"run_id": "S1", "items": self.items}), encoding="utf-8")
        done = subprocess.run([sys.executable, "-I", str(SCRIPT), str(self.run_dir)], capture_output=True, text=True)
        return done.returncode, done.stdout.splitlines()

    def test_outcomes_that_agree_with_the_plan_and_the_saved_answers_pass(self):
        code, lines = self.check()
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines, [
            f"  greenhouse/databricks 1: planned {D}1; HTTP 200; the saved answer names posting 1; "
            "SHA-256 matches; recorded open: supported",
            f"  greenhouse/databricks 2: planned {D}2; HTTP 404; SHA-256 matches; recorded not found: supported",
            f"PASS: every recorded outcome in {self.run_dir.as_posix()} agrees with its plan and its saved answer"])

    def test_a_valid_200_for_another_posting_recorded_as_open_is_flagged(self):
        # PLANTED in this test: posting 1's own answer, with its own SHA-256, attached to posting 2.
        self.items[1] = dict(self.record("2", 200, "open", answer("1"), saved_as="2"))
        code, lines = self.check()
        self.assertEqual(code, 1, lines)
        self.assertIn("FLAG greenhouse/databricks 2: recorded open, but the saved answer names posting 1 "
                      "(its own address: https://databricks.com/company/careers/open-positions/job?gh_jid=1), "
                      "not the planned posting 2; its SHA-256 matches the trace", lines)
        self.assertEqual(lines[-1], f"FAIL: 1 recorded outcome(s) in {self.run_dir.as_posix()} "
                                    "not supported by the plan and the saved answers")

    def test_a_saved_answer_that_does_not_match_its_trace_hash_is_flagged(self):
        self.items[0]["sha256"] = "0" * 64
        code, lines = self.check()
        self.assertEqual(code, 1, lines)
        self.assertIn(f"FLAG greenhouse/databricks 1: the saved answer {self.items[0]['raw']} does not match the "
                      "SHA-256 in the trace", lines)

    def test_a_record_whose_address_differs_from_the_plan_is_flagged(self):
        self.items[0]["url"] = D + "3"
        code, lines = self.check()
        self.assertEqual(code, 1, lines)
        self.assertIn(f"FLAG greenhouse/databricks 1: the trace says it asked {D}3; the plan planned {D}1", lines)

    def test_a_trace_with_more_or_fewer_records_than_the_plan_is_flagged(self):
        self.items.pop()
        code, lines = self.check()
        self.assertEqual(code, 1, lines)
        self.assertIn("FLAG the trace has 1 record(s) for 2 planned lookup(s)", lines)

    def test_the_script_imports_no_jobwatch_code(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotRegex(source, r"(?m)^\s*(import|from)\s+jobwatch")


if __name__ == "__main__":
    unittest.main()
