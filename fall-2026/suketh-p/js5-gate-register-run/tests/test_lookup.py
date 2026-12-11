"""Tests for jobwatch/lookup.py: reading one Greenhouse posting at its own address (JS5).

The rule under test is the student's rule change, approved 2026-12-10 (request R2): GET
only, https://boards-api.greenhouse.io/v1/boards/{anthropic|databricks}/jobs/{numeric id};
one request per second; five seconds each; one attempt each; no redirects followed; at most
the approved number of requests; Linear left out.

Everything here is CONSTRUCTED. The memory facts, captures and responses are fixtures, no
request leaves the machine, and every LookupApproval passed in is a SIMULATED approval
fixture, not a decision by a person. The expected picks were worked out before the code
existed, by ranking SHA-256("20261210:<board>:<key>") by hand in a one-off script:
anthropic missing 104..110 ranks 106, 107, 104, 105, 110, 108, 109; anthropic listed
today 101..103 ranks 103, 101, 102; databricks missing 302..306 ranks 305, 303, 304, 306, 302.
"""

import gzip
import hashlib
import json
import unittest

from jobwatch import lookup
from jobwatch.errors import PolicyDenied
from tests.fakes import Fail, FakeClock, FakeTransport, Project, Reply, greenhouse, gh_job

SEED = 20261210
NOV_08 = "2026-11-08T11:17:26Z"
NOV_24 = "2026-11-24T19:00:00Z"
A = "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/"
D = "https://boards-api.greenhouse.io/v1/boards/databricks/jobs/"


def listed(board, key, at):
    return {"board": board, "posting_key": str(key), "fact_type": "listed",
            "value": "Listed as of the capture time", "captured_at": at}


def memory_fixture():
    facts = [listed("greenhouse/anthropic", k, NOV_24) for k in range(101, 111)]
    facts += [listed("greenhouse/anthropic", 201, NOV_08)]          # listed on Nov 8 only
    facts += [listed("greenhouse/databricks", k, NOV_24) for k in range(301, 307)]
    facts += [listed("ashby/linear", "https://jobs.ashbyhq.com/linear/x1", NOV_24)]
    facts += [{"board": "greenhouse/anthropic", "posting_key": "104", "fact_type": "first seen",
               "value": "First seen as of the capture time", "captured_at": NOV_24}]
    return {"schema": "jobwatch-state/3", "revision": 2, "facts": facts}


TODAY = {"greenhouse/anthropic": {"101", "102", "103"},
         "greenhouse/databricks": {"301"},
         "ashby/linear": set()}


class LookupUrlTest(unittest.TestCase):
    def test_the_two_boards_numeric_ids_are_allowed(self):
        self.assertEqual(lookup.check_lookup_url(A + "5456619008"), ("greenhouse/anthropic", "5456619008"))
        self.assertEqual(lookup.check_lookup_url(D + "7001"), ("greenhouse/databricks", "7001"))

    def test_everything_else_is_refused_by_the_lookup_rule(self):
        refused = [
            "https://boards-api.greenhouse.io/v1/boards/linear/jobs/1",           # another board
            "https://boards-api.greenhouse.io/v1/boards/openai/jobs/1",
            A + "12a",                                                            # not numeric
            A + "",                                                               # no id
            A + "1?content=true",                                                 # a query string
            A + "1/",                                                             # trailing slash
            A + "1/../2",                                                         # traversal
            "http://boards-api.greenhouse.io/v1/boards/anthropic/jobs/1",         # not https
            "https://boards-api.greenhouse.io:443/v1/boards/anthropic/jobs/1",    # a port
            "https://example.com/v1/boards/anthropic/jobs/1",                     # another host
            "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",  # the list
            "https://api.ashbyhq.com/posting-api/job-board/linear",
        ]
        for url in refused:
            with self.subTest(url=url), self.assertRaises(PolicyDenied) as caught:
                lookup.check_lookup_url(url)
            self.assertEqual(caught.exception.rule, "lookup-pattern")


class PlanTest(unittest.TestCase):
    def plan(self, per_board=3):
        return lookup.make_plan(run_id="L1", memory=memory_fixture(), today_keys=TODAY,
                                per_board=per_board, seed=SEED, inputs={"memory": "fixture"})

    def test_picks_remembered_keys_missing_today_by_seeded_hash_rank(self):
        got = [(i["board"], i["key"], i["role"]) for i in self.plan()["items"]]
        self.assertEqual(got, [
            ("greenhouse/anthropic", "104", "remembered-missing"),
            ("greenhouse/anthropic", "106", "remembered-missing"),
            ("greenhouse/anthropic", "107", "remembered-missing"),
            ("greenhouse/anthropic", "103", "control"),
            ("greenhouse/databricks", "303", "remembered-missing"),
            ("greenhouse/databricks", "304", "remembered-missing"),
            ("greenhouse/databricks", "305", "remembered-missing"),
            ("greenhouse/databricks", "301", "control"),
        ])

    def test_only_the_latest_capture_counts_as_remembered(self):
        keys = {i["key"] for i in self.plan(per_board=50)["items"]}
        self.assertNotIn("201", keys)      # listed on Nov 8, not on Nov 24

    def test_fewer_missing_than_the_cap_takes_all_of_them(self):
        anthropic = [i["key"] for i in self.plan(per_board=50)["items"]
                     if i["board"] == "greenhouse/anthropic" and i["role"] == "remembered-missing"]
        self.assertEqual(anthropic, ["104", "105", "106", "107", "108", "109", "110"])

    def test_linear_is_never_planned(self):
        self.assertFalse([i for i in self.plan(per_board=50)["items"] if i["board"] == "ashby/linear"])

    def test_each_item_carries_its_own_url_and_when_memory_last_listed_it(self):
        first = self.plan()["items"][0]
        self.assertEqual(first["url"], A + "104")
        self.assertEqual(first["remembered_listed_at"], NOV_24)

    def test_plan_records_seed_cap_count_and_inputs(self):
        plan = self.plan()
        self.assertEqual((plan["seed"], plan["per_board"], plan["max_requests"]), (SEED, 3, 8))
        self.assertEqual(plan["inputs"], {"memory": "fixture"})


def literal_plan(run_id="L1", items=None):
    items = items or [
        {"board": "greenhouse/anthropic", "key": "104", "role": "remembered-missing", "url": A + "104",
         "remembered_listed_at": NOV_24},
        {"board": "greenhouse/anthropic", "key": "105", "role": "remembered-missing", "url": A + "105",
         "remembered_listed_at": NOV_24},
        {"board": "greenhouse/databricks", "key": "303", "role": "remembered-missing", "url": D + "303",
         "remembered_listed_at": NOV_24},
        {"board": "greenhouse/databricks", "key": "301", "role": "control", "url": D + "301",
         "remembered_listed_at": NOV_24},
    ]
    return {"schema": "jobwatch-lookup-plan/1", "run_id": run_id, "seed": SEED, "per_board": 15,
            "max_requests": len(items), "inputs": {}, "items": items}


OPEN_104 = json.dumps(gh_job(104, title="Software Engineer, Inference", location="San Francisco, CA")).encode()
NOT_FOUND = b'{"status":404,"error":"Job not found"}'
OPEN_301_WRONG_ID = json.dumps(gh_job(999)).encode()


class RunTest(unittest.TestCase):
    def setUp(self):
        self.project = Project()
        self.root = self.project.root
        self.clock = FakeClock()
        self.slept = []

    def tearDown(self):
        self.project._tmp.cleanup()

    def write_plan(self, plan):
        folder = self.root / "runs" / plan["run_id"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.clock.advance(seconds)

    def transport(self, script=None):
        return FakeTransport(self.clock, script or {
            A + "104": Reply(200, OPEN_104),
            A + "105": Reply(404, NOT_FOUND),
            D + "303": Reply(302, b"", location="https://example.com/elsewhere"),
            D + "301": Fail(),
        })

    def run_lookup(self, approval, transport):
        return lookup.run(root=self.root, run_id="L1", approval=approval, fetch=transport,
                          clock=self.clock, sleep=self.sleep, wall=lambda: "2026-12-11T03:00:00Z")

    def test_refuses_an_approval_for_another_run(self):
        self.write_plan(literal_plan())
        transport = self.transport()
        result = self.run_lookup(lookup.LookupApproval("OTHER", 32), transport)
        self.assertEqual(result["status"], "refused")
        self.assertEqual(transport.calls, [])

    def test_refuses_when_the_plan_is_longer_than_the_approved_count(self):
        self.write_plan(literal_plan())
        transport = self.transport()
        result = self.run_lookup(lookup.LookupApproval("L1", 3), transport)
        self.assertEqual(result["status"], "refused")
        self.assertEqual(transport.calls, [])

    def test_refuses_a_plan_url_outside_the_lookup_rule(self):
        plan = literal_plan()
        plan["items"][2]["url"] = "https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true"
        self.write_plan(plan)
        transport = self.transport()
        result = self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        self.assertEqual(result["status"], "refused")
        self.assertIn("lookup-pattern", result["reason"])
        self.assertEqual(transport.calls, [])

    def test_refuses_a_plan_url_that_does_not_match_its_board_and_key(self):
        plan = literal_plan()
        plan["items"][0]["url"] = A + "999"            # the key says 104
        self.write_plan(plan)
        transport = self.transport()
        result = self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        self.assertEqual(result["status"], "refused")
        self.assertEqual(transport.calls, [])

    def test_each_url_is_requested_once_and_every_answer_is_recorded(self):
        self.write_plan(literal_plan())
        transport = self.transport()
        result = self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        self.assertEqual(transport.urls(), [A + "104", A + "105", D + "303", D + "301"])
        outcomes = {(i["board"], i["key"]): i["outcome"] for i in result["items"]}
        self.assertEqual(outcomes, {
            ("greenhouse/anthropic", "104"): "open",
            ("greenhouse/anthropic", "105"): "not found",
            ("greenhouse/databricks", "303"): "redirect not followed",
            ("greenhouse/databricks", "301"): "no response",
        })
        self.assertEqual(result["status"], "incomplete")    # one request had no answer
        open_item = result["items"][0]
        self.assertEqual((open_item["status"], open_item["title"], open_item["location"]),
                         (200, "Software Engineer, Inference", "San Francisco, CA"))

    def test_saved_bodies_match_their_recorded_sha256(self):
        self.write_plan(literal_plan())
        result = self.run_lookup(lookup.LookupApproval("L1", 32), self.transport())
        saved = [i for i in result["items"] if i.get("raw")]
        self.assertEqual(len(saved), 3)                    # 200, 404 and the redirect; none for no answer
        expected = {"104": hashlib.sha256(OPEN_104).hexdigest(),
                    "105": hashlib.sha256(NOT_FOUND).hexdigest(),
                    "303": hashlib.sha256(b"").hexdigest()}
        for item in saved:
            body = gzip.decompress((self.root / "runs" / "L1" / item["raw"]).read_bytes())
            self.assertEqual(hashlib.sha256(body).hexdigest(), item["sha256"])
            self.assertEqual(item["sha256"], expected[item["key"]])

    def test_requests_start_at_least_one_second_apart(self):
        self.write_plan(literal_plan())
        transport = self.transport()
        self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        starts = [c["started"] for c in transport.calls]
        self.assertTrue(all(b - a >= 1.0 for a, b in zip(starts, starts[1:])), starts)

    def test_each_request_gets_five_seconds(self):
        self.write_plan(literal_plan())
        transport = self.transport()
        self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        self.assertTrue(all(c["deadline"] - c["started"] == 5.0 for c in transport.calls))

    def test_a_200_whose_id_differs_from_the_key_is_unverified(self):
        self.write_plan(literal_plan())
        transport = self.transport({A + "104": Reply(200, OPEN_301_WRONG_ID), A + "105": Reply(404, NOT_FOUND),
                                    D + "303": Reply(404, NOT_FOUND), D + "301": Reply(404, NOT_FOUND)})
        result = self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        self.assertTrue(result["items"][0]["outcome"].startswith("unverified"))

    def test_a_second_run_with_the_same_id_is_refused(self):
        self.write_plan(literal_plan())
        self.run_lookup(lookup.LookupApproval("L1", 32), self.transport())
        transport = self.transport()
        result = self.run_lookup(lookup.LookupApproval("L1", 32), transport)
        self.assertEqual(result["status"], "refused")
        self.assertEqual(transport.calls, [])

    def test_trace_and_results_are_written(self):
        self.write_plan(literal_plan())
        self.run_lookup(lookup.LookupApproval("L1", 32), self.transport())
        trace = json.loads((self.root / "runs" / "L1" / "trace.json").read_text(encoding="utf-8"))
        self.assertEqual(trace["used"]["requests"], 4)
        self.assertEqual(trace["approval"], "L1:32")
        self.assertTrue((self.root / "runs" / "L1" / "results.md").is_file())


class ApprovalTest(unittest.TestCase):
    def test_parses_run_and_count(self):
        approval = lookup.LookupApproval.parse("2026-12-10-lookups-1:32")
        self.assertEqual((approval.run_id, approval.max_requests), ("2026-12-10-lookups-1", 32))

    def test_rejects_a_missing_or_non_positive_count(self):
        for text in ("L1", "L1:", "L1:zero", "L1:0", ":32"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                lookup.LookupApproval.parse(text)


class PlanCommandTest(unittest.TestCase):
    """The plan command end to end: a constructed capture and memory in a disposable project."""

    def test_plan_command_reads_the_capture_and_memory_and_writes_plan_json(self):
        project = Project()
        try:
            root = project.root
            capture = root / "runs" / "C1"
            (capture / "raw").mkdir(parents=True)
            events = []
            for board, body in (("greenhouse/anthropic", greenhouse(gh_job(101), gh_job(102), gh_job(103))),
                                ("greenhouse/databricks", greenhouse(gh_job(301)))):
                raw = f"raw/{board.replace('/', '-')}.body.gz"
                (capture / raw).write_bytes(gzip.compress(body))
                events.append({"event": "request", "board": board, "outcome": "usable", "raw": raw,
                               "sha256": hashlib.sha256(body).hexdigest(), "at": "2026-12-11T02:40:00Z"})
            (capture / "trace.json").write_text(json.dumps({"events": events}), encoding="utf-8")
            (root / "replay" / "state").mkdir(parents=True)
            (root / "replay" / "state" / "state.json").write_text(json.dumps(memory_fixture()), encoding="utf-8")
            code = lookup.main(["plan", "--run-id", "L1", "--capture", "runs/C1", "--memory",
                                "replay/state/state.json", "--per-board", "3", "--seed", str(SEED)], root=root)
            self.assertEqual(code, 0)
            plan = json.loads((root / "runs" / "L1" / "plan.json").read_text(encoding="utf-8"))
            self.assertEqual([i["key"] for i in plan["items"]], ["104", "106", "107", "103", "303", "304", "305", "301"])
            self.assertEqual(plan["inputs"]["memory"]["revision"], 2)
        finally:
            project._tmp.cleanup()



class SafetyTest(unittest.TestCase):
    """Refusals added test-first after the first GREEN commit (cycle 2)."""

    def setUp(self):
        self.project = Project()
        self.root = self.project.root
        self.clock = FakeClock()

    def tearDown(self):
        self.project._tmp.cleanup()

    def capture(self, databricks_usable=True):
        capture = self.root / "runs" / "C1"
        (capture / "raw").mkdir(parents=True)
        events = []
        body = greenhouse(gh_job(101), gh_job(102), gh_job(103))
        (capture / "raw" / "greenhouse-anthropic.body.gz").write_bytes(gzip.compress(body))
        events.append({"event": "request", "board": "greenhouse/anthropic", "outcome": "usable",
                       "raw": "raw/greenhouse-anthropic.body.gz", "sha256": hashlib.sha256(body).hexdigest(),
                       "at": "2026-12-11T02:40:00Z"})
        if databricks_usable:
            body = greenhouse(gh_job(301))
            (capture / "raw" / "greenhouse-databricks.body.gz").write_bytes(gzip.compress(body))
            events.append({"event": "request", "board": "greenhouse/databricks", "outcome": "usable",
                           "raw": "raw/greenhouse-databricks.body.gz", "sha256": hashlib.sha256(body).hexdigest(),
                           "at": "2026-12-11T02:40:01Z"})
        else:
            events.append({"event": "request", "board": "greenhouse/databricks", "outcome": "unverified",
                           "reason": "HTTP 503"})
        (capture / "trace.json").write_text(json.dumps({"events": events}), encoding="utf-8")
        (self.root / "replay" / "state").mkdir(parents=True)
        (self.root / "replay" / "state" / "state.json").write_text(json.dumps(memory_fixture()), encoding="utf-8")

    def plan_args(self, capture="runs/C1", memory="replay/state/state.json"):
        return ["plan", "--run-id", "L1", "--capture", capture, "--memory", memory,
                "--per-board", "3", "--seed", str(SEED)]

    def test_plan_refuses_a_capture_whose_board_list_was_not_usable(self):
        # Without today's Databricks list, every remembered Databricks posting would look missing.
        self.capture(databricks_usable=False)
        code = lookup.main(self.plan_args(), root=self.root)
        self.assertEqual(code, 1)
        self.assertFalse((self.root / "runs" / "L1" / "plan.json").exists())

    def test_plan_never_overwrites_an_existing_plan(self):
        self.capture()
        (self.root / "runs" / "L1").mkdir(parents=True)
        (self.root / "runs" / "L1" / "plan.json").write_text("{}", encoding="utf-8")
        code = lookup.main(self.plan_args(), root=self.root)
        self.assertEqual(code, 1)
        self.assertEqual((self.root / "runs" / "L1" / "plan.json").read_text(encoding="utf-8"), "{}")

    def test_plan_refuses_paths_outside_the_project(self):
        self.capture()
        for capture, memory in (("../C1", "replay/state/state.json"), ("runs/C1", "/etc/hosts"),
                                ("runs/C1", "replay/../../outside.json")):
            with self.subTest(capture=capture, memory=memory):
                self.assertEqual(lookup.main(self.plan_args(capture, memory), root=self.root), 1)
        self.assertFalse((self.root / "runs" / "L1").exists())

    def test_run_refuses_a_plan_that_names_one_address_twice(self):
        plan = literal_plan()
        plan["items"].append(dict(plan["items"][0]))
        plan["max_requests"] = len(plan["items"])
        (self.root / "runs" / "L1").mkdir(parents=True)
        (self.root / "runs" / "L1" / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        transport = FakeTransport(self.clock, {})
        result = lookup.run(root=self.root, run_id="L1", approval=lookup.LookupApproval("L1", 32),
                            fetch=transport, clock=self.clock, sleep=self.clock.advance, wall=lambda: "T")
        self.assertEqual(result["status"], "refused")
        self.assertEqual(transport.calls, [])

    def test_run_stops_at_the_first_too_many_requests_answer(self):
        (self.root / "runs" / "L1").mkdir(parents=True)
        (self.root / "runs" / "L1" / "plan.json").write_text(json.dumps(literal_plan()), encoding="utf-8")
        transport = FakeTransport(self.clock, {A + "104": Reply(200, OPEN_104), A + "105": Reply(429, b"slow down")})
        result = lookup.run(root=self.root, run_id="L1", approval=lookup.LookupApproval("L1", 32),
                            fetch=transport, clock=self.clock, sleep=self.clock.advance, wall=lambda: "T")
        self.assertEqual(transport.urls(), [A + "104", A + "105"])     # nothing after the 429
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual([i["outcome"] for i in result["items"]],
                         ["open", "HTTP 429", "not requested: stopped after HTTP 429",
                          "not requested: stopped after HTTP 429"])


if __name__ == "__main__":
    unittest.main()
