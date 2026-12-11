"""jobwatch/lookup.py plan-batch: one planned request per Greenhouse posting in one batch of the
queue (jobwatch/propose.py), for R5 and R6. Written before the code. Everything here is made up
(SYNTHETIC); no request leaves the machine, and the approval passed in is a SIMULATED fixture."""

import contextlib
import hashlib
import io
import json
import unittest

from jobwatch import lookup
from tests.fakes import FakeClock, FakeTransport, Project, Reply

A = "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/"
D = "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/"
LINEAR = "https://jobs.ashbyhq.com/linear/x1"


def entry(board, key, rank):
    return {"rank": rank, "board": board, "key": key, "title": f"Engineer {rank}", "verdict": "escalate",
            "reasons": ["sponsorship wording is hedged"]}


QUEUE = {"schema": "js5-queue/1", "batch_size": 2, "items": [
    entry("greenhouse/anthropic", "104", 1), entry("ashby/linear", LINEAR, 2),
    entry("greenhouse/databricks", "301", 3), entry("greenhouse/anthropic", "105", 4)]}


class PlanBatchTest(unittest.TestCase):
    def setUp(self):
        self.project = Project()
        self.addCleanup(self.project.cleanup)
        self.root = self.project.root
        (self.root / "proposals").mkdir()
        self.queue = self.root / "proposals" / "queue.json"
        self.queue.write_text(json.dumps(QUEUE), encoding="utf-8")

    def main(self, *argv, **options):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = lookup.main(list(argv), root=self.root, **options)
        return code, printed.getvalue()

    def plan(self, run_id):
        return json.loads((self.root / "runs" / run_id / "plan.json").read_text(encoding="utf-8"))

    def test_each_greenhouse_posting_of_the_batch_is_planned_in_queue_order(self):
        code, out = self.main("plan-batch", "--run-id", "S2", "--queue", "proposals/queue.json", "--batch", "2")
        self.assertEqual(code, 0, out)
        plan = self.plan("S2")
        self.assertEqual(plan["items"], [
            {"board": "greenhouse/databricks", "key": "301", "role": "shortlisted", "url": D + "301",
             "remembered_listed_at": None},
            {"board": "greenhouse/anthropic", "key": "105", "role": "shortlisted", "url": A + "105",
             "remembered_listed_at": None}])
        self.assertEqual((plan["schema"], plan["run_id"], plan["rule"], plan["max_requests"]),
                         (lookup.PLAN_SCHEMA, "S2", lookup.RULE, 2))
        self.assertEqual(plan["inputs"], {"queue": {"path": "proposals/queue.json",
                                                    "sha256": hashlib.sha256(self.queue.read_bytes()).hexdigest()},
                                          "batch": 2})
        self.assertEqual(out.splitlines(), ["plan S2: 2 lookups planned (batch 2 of proposals/queue.json)",
                                            "  left out (no single-posting address): 0",
                                            "  written: runs/S2/plan.json"])

    def test_a_linear_posting_in_the_batch_is_left_out(self):
        code, out = self.main("plan-batch", "--run-id", "S1", "--queue", "proposals/queue.json", "--batch", "1")
        self.assertEqual(code, 0, out)
        self.assertEqual([(i["board"], i["key"]) for i in self.plan("S1")["items"]], [("greenhouse/anthropic", "104")])
        self.assertIn("  left out (no single-posting address): 1", out.splitlines())

    def test_a_missing_batch_or_an_existing_plan_is_refused(self):
        code, out = self.main("plan-batch", "--run-id", "S3", "--queue", "proposals/queue.json", "--batch", "3")
        self.assertEqual((code, out), (1, "refused: the queue has no batch 3\n"))
        self.assertFalse((self.root / "runs" / "S3").exists())
        (self.root / "runs" / "S4").mkdir(parents=True)
        (self.root / "runs" / "S4" / "plan.json").write_text("{}", encoding="utf-8")
        code, _ = self.main("plan-batch", "--run-id", "S4", "--queue", "proposals/queue.json", "--batch", "1")
        self.assertEqual(code, 1)
        self.assertEqual((self.root / "runs" / "S4" / "plan.json").read_text(encoding="utf-8"), "{}")

    def test_the_run_command_makes_the_batch_lookups_under_the_approval(self):
        self.main("plan-batch", "--run-id", "S2", "--queue", "proposals/queue.json", "--batch", "2")
        clock = FakeClock()
        transport = FakeTransport(clock, {
            D + "301": Reply(404, b'{"status":404,"error":"Job not found"}'),
            A + "105": Reply(200, json.dumps({"id": 105, "title": "Engineer 4",
                                              "location": {"name": "Boston, MA"}}).encode("utf-8"))})
        code, out = self.main("run", "--run-id", "S2", "--approve", "S2:10", fetch=transport, clock=clock,
                              sleep=clock.advance, wall=lambda: "2026-12-11T17:00:00Z")
        self.assertEqual(code, 0, out)
        trace = json.loads((self.root / "runs" / "S2" / "trace.json").read_text(encoding="utf-8"))
        self.assertEqual([(i["key"], i["role"], i["outcome"]) for i in trace["items"]],
                         [("301", "shortlisted", "not found"), ("105", "shortlisted", "open")])
        self.assertEqual(len(transport.calls), 2)


if __name__ == "__main__":
    unittest.main()
