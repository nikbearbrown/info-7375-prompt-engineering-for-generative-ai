"""heldout.capture: raw board lists only (heldout/RULES.md "Captures"). Written before the code.

No real request is sent: every test passes a fake GET. The temp root holds copies of the real
config/budgets.json, PLAN.md, heldout/rules.json, memory and notes.
"""
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GH = "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/{}"


def capture_mod():
    import importlib
    return importlib.import_module("heldout.capture")


def gh_body(*jobs):
    return json.dumps({"jobs": [{"id": i, "title": t, "content": c, "location": {"name": "Remote, US"}}
                                for i, t, c in jobs]}).encode("utf-8")


def ashby_body(*jobs):
    return json.dumps({"jobs": [{"id": i, "title": t, "descriptionPlain": c, "location": "SF"}
                                for i, t, c in jobs]}).encode("utf-8")


class FakeGet:
    """Serves queued (status, body) or exceptions per URL; records every call."""

    def __init__(self, plan):
        self.plan = {url: list(items) for url, items in plan.items()}
        self.calls = []

    def __call__(self, url, timeout):
        self.calls.append(url)
        item = self.plan[url].pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        self.t += 0.01
        return self.t


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="final-capture-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        for rel in ("config/budgets.json", "PLAN.md", "heldout/rules.json", "memory/memory.json", "notes/notes.jsonl"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, self.root / rel)
        self.c = capture_mod()

    def ok_c1(self):
        return {GH.format("faire"): [(200, gh_body((1, "Data Analyst", "<p>x</p>")))],
                GH.format("instacart"): [(200, gh_body((2, "Engineer", "y")))],
                ASHBY.format("poshmark"): [(200, ashby_body(("a-1", "Analyst", "z")))]}

    def run_capture(self, name, plan, run_id="2099-01-01-heldout"):
        get = FakeGet(plan)
        result = self.c.capture(self.root, name, run_id, get=get, clock=Clock())
        return result, get, self.root / "runs" / run_id


class Captures(Base):
    def test_c1_fetches_three_lists_once_each_and_saves_body_and_meta(self):
        result, get, run = self.run_capture("C1", self.ok_c1())
        self.assertEqual(get.calls, [GH.format("faire"), GH.format("instacart"), ASHBY.format("poshmark")])
        self.assertEqual(result["budget"]["requests_used"], 3)
        for n, name in ((1, "greenhouse-faire"), (2, "greenhouse-instacart"), (3, "ashby-poshmark")):
            body = run / "raw" / f"0{n}-{name}.body"
            meta = json.loads((run / "raw" / f"0{n}-{name}.meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["status"], 200)
            self.assertTrue(meta["parsed"])
            self.assertEqual(meta["sha256"], sha(body))
            self.assertEqual(meta["fetched_sha256"], meta["sha256"])     # no address: saved == fetched
            self.assertEqual(meta["emails_removed"], 0)
        self.assertTrue((run / "capture.json").exists())

    def test_c2_uses_the_transfer_policy_for_the_two_new_boards(self):
        plan = {GH.format("stitchfix"): [(200, gh_body((5, "Data Scientist", "a")))],
                GH.format("renttherunway"): [(200, gh_body((6, "Stylist", "b")))]}
        result, get, run = self.run_capture("C2", plan)
        self.assertEqual(len(get.calls), 2)
        self.assertEqual(result["purpose"], "heldout-transfer")
        self.assertEqual([b["status"] for b in result["boards"]], [200, 200])

    def test_memory_and_notes_are_not_written(self):
        before = (sha(self.root / "memory/memory.json"), sha(self.root / "notes/notes.jsonl"))
        self.run_capture("C1", self.ok_c1())
        self.assertEqual(before, (sha(self.root / "memory/memory.json"), sha(self.root / "notes/notes.jsonl")))

    def test_only_one_capture_per_run_folder(self):
        self.run_capture("C1", self.ok_c1())
        with self.assertRaises(self.c.CaptureRefused):
            self.run_capture("C1", self.ok_c1())

    def test_an_unknown_capture_name_is_refused(self):
        with self.assertRaises(self.c.CaptureRefused):
            self.run_capture("C3", {})


class Redaction(Base):
    def test_addresses_are_removed_before_saving_and_both_hashes_recorded(self):
        plan = self.ok_c1()
        plan[GH.format("faire")] = [(200, gh_body((1, "Ops", "Write to some.person@example.com or hr@example.org")))]
        _, _, run = self.run_capture("C1", plan)
        saved = (run / "raw" / "01-greenhouse-faire.body").read_text(encoding="utf-8")
        meta = json.loads((run / "raw" / "01-greenhouse-faire.meta.json").read_text(encoding="utf-8"))
        self.assertNotIn("@example", saved)
        self.assertEqual(saved.count("[email removed]"), 2)
        self.assertEqual(meta["emails_removed"], 2)
        self.assertNotEqual(meta["fetched_sha256"], meta["sha256"])
        self.assertEqual(json.loads(saved)["jobs"][0]["title"], "Ops")       # still valid JSON

    def test_an_address_hidden_by_a_json_escape_is_removed_too(self):
        plan = self.ok_c1()
        plan[GH.format("faire")] = [(200, b'{"jobs": [{"id": 1, "title": "Ops", "content": "mail a.b\\u0040example.com"}]}')]
        _, _, run = self.run_capture("C1", plan)
        jobs = json.loads((run / "raw" / "01-greenhouse-faire.body").read_bytes())["jobs"]
        self.assertNotIn("@", jobs[0]["content"])
        self.assertIn("[email removed]", jobs[0]["content"])


class FailuresAndRetries(Base):
    def test_a_5xx_on_greenhouse_is_retried_once(self):
        plan = self.ok_c1()
        plan[GH.format("faire")] = [(503, b""), (200, gh_body((1, "Data Analyst", "x")))]
        result, get, _ = self.run_capture("C1", plan)
        self.assertEqual(get.calls.count(GH.format("faire")), 2)
        self.assertEqual(result["boards"][0]["status"], 200)
        self.assertEqual(result["budget"]["requests_used"], 4)

    def test_a_second_failure_is_recorded_and_not_retried_again(self):
        plan = self.ok_c1()
        plan[GH.format("faire")] = [TimeoutError("slow"), (502, b"bad")]
        result, get, _ = self.run_capture("C1", plan)
        self.assertEqual(get.calls.count(GH.format("faire")), 2)
        self.assertFalse(result["boards"][0]["parsed"])
        self.assertEqual(result["boards"][0]["status"], 502)
        self.assertEqual(result["boards"][1]["status"], 200)              # the others still run

    def test_ashby_has_no_retry_budget(self):
        plan = self.ok_c1()
        plan[ASHBY.format("poshmark")] = [(500, b"")]
        result, get, _ = self.run_capture("C1", plan)
        self.assertEqual(get.calls.count(ASHBY.format("poshmark")), 1)
        self.assertFalse(result["boards"][2]["parsed"])

    def test_3xx_403_and_429_are_never_retried(self):
        for status in (301, 403, 429):
            with self.subTest(status=status):
                plan = self.ok_c1()
                plan[GH.format("faire")] = [(status, b"")]
                result, get, _ = self.run_capture("C1", plan, run_id=f"2099-01-01-s{status}")
                self.assertEqual(get.calls.count(GH.format("faire")), 1)
                self.assertFalse(result["boards"][0]["parsed"])

    def test_a_200_without_a_jobs_list_is_not_parsed(self):
        plan = self.ok_c1()
        plan[GH.format("instacart")] = [(200, b"<html>oops</html>")]
        result, _, run = self.run_capture("C1", plan)
        self.assertFalse(result["boards"][1]["parsed"])
        self.assertTrue((run / "raw" / "02-greenhouse-instacart.body").exists())


class Refusals(Base):
    def edit_rules(self, change):
        path = self.root / "heldout/rules.json"
        rules = json.loads(path.read_text(encoding="utf-8"))
        change(rules)
        path.write_text(json.dumps(rules), encoding="utf-8")

    def test_a_board_outside_the_policy_is_refused_before_any_request(self):
        self.edit_rules(lambda r: r["captures"]["C1"]["boards"].insert(0, ["greenhouse", "etsy"]))
        get = FakeGet({})
        with self.assertRaises(Exception) as caught:
            self.c.capture(self.root, "C1", "2099-01-01-x", get=get, clock=Clock())
        self.assertIn("refused", str(caught.exception).lower())
        self.assertEqual(get.calls, [])

    def test_the_new_boards_are_refused_without_the_transfer_purpose(self):
        self.edit_rules(lambda r: r["captures"]["C2"].update(purpose=None))
        get = FakeGet({})
        with self.assertRaises(Exception):
            self.c.capture(self.root, "C2", "2099-01-01-x", get=get, clock=Clock())
        self.assertEqual(get.calls, [])

    def test_more_boards_than_the_budget_allows_is_refused(self):
        self.edit_rules(lambda r: r["captures"]["C1"]["boards"].append(["greenhouse", "faire"]))
        get = FakeGet({})
        with self.assertRaises(self.c.CaptureRefused):
            self.c.capture(self.root, "C1", "2099-01-01-x", get=get, clock=Clock())
        self.assertEqual(get.calls, [])

    def test_a_budget_file_that_differs_from_plan_md_is_refused(self):
        path = self.root / "config/budgets.json"
        budgets = json.loads(path.read_text(encoding="utf-8"))
        budgets["requests"] = 50
        path.write_text(json.dumps(budgets), encoding="utf-8")
        get = FakeGet({})
        with self.assertRaises(Exception):
            self.c.capture(self.root, "C1", "2099-01-01-x", get=get, clock=Clock())
        self.assertEqual(get.calls, [])

    def test_the_command_line_sends_nothing_without_live(self):
        with self.assertRaises(SystemExit) as caught:
            self.c.main(["--root", str(self.root), "--capture", "C1", "--run-id", "2099-01-01-x"])
        self.assertIn("--live", str(caught.exception))
        self.assertFalse((self.root / "runs" / "2099-01-01-x").exists())

    def test_the_capture_code_imports_no_filter_or_evaluation(self):
        source = (ROOT / "heldout" / "capture.py").read_text(encoding="utf-8")
        for name in ("agent3", "agent5", "filter", "evaluate", "claude"):
            with self.subTest(name=name):
                self.assertNotIn(f"import {name}", source)
                self.assertNotIn(f"from {name}", source)


if __name__ == "__main__":
    unittest.main()
