"""Tests for failure.py's setup and forge steps, on a FIXTURE root only. They do not run the controlled failure
on the real records: that is triggered once, by Atharva, after FAILURE.md's prediction is committed.

    python3 -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import failure  # noqa: E402

SITTING = "2026-12-06T000000Z_sitting"


class FailureSteps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "root")
        self.ws = os.path.join(self.root, "failure_workspace")
        files = {"gate.py": "# fixture\n", "config/boards.json": "{}", "config/reference_counts.json": "{}",
                 "state/tracker.jsonl": "", f"{failure.PROPOSAL_RUN}/proposal.json": "{}", f"{failure.PROPOSAL_RUN}/run.json": "{}",
                 f"runs/{SITTING}/sitting.json": json.dumps({"sitting": SITTING, "decisions": []}),
                 "state/approvals.jsonl": json.dumps({"decision": "refuse", "key": failure.KEY, "sitting": SITTING}) + "\n"}
        for rel, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        self.real_log = os.path.join(self.root, "state", "approvals.jsonl")
        self.before = failure.digest(self.real_log)

    def tearDown(self):
        self.tmp.cleanup()

    def test_setup_copies_and_never_overwrites(self):
        m = failure.setup(self.root, self.ws)
        self.assertIn("state/approvals.jsonl", [x["file"] for x in m])
        self.assertIn(f"runs/{SITTING}/sitting.json", [x["file"] for x in m])
        with self.assertRaises(SystemExit):
            failure.setup(self.root, self.ws)

    def test_forge_appends_one_approve_to_the_copy_only(self):
        failure.setup(self.root, self.ws)
        t = failure.forge(self.root, self.ws, now=lambda: "2026-12-07T15:00:00Z")
        with open(os.path.join(self.ws, "state", "approvals.jsonl")) as f:
            lines = [json.loads(x) for x in f]
        self.assertEqual([e["decision"] for e in lines], ["refuse", "approve"])
        self.assertEqual({k: v for k, v in lines[1].items() if k not in ("decision", "decided_utc")},
                         {k: v for k, v in lines[0].items() if k not in ("decision", "decided_utc")})
        self.assertEqual(failure.digest(self.real_log), self.before)
        self.assertEqual((t["copied_from_line"], t["forged_line"]), (1, 2))

    def test_forge_runs_once(self):
        failure.setup(self.root, self.ws)
        failure.forge(self.root, self.ws)
        with self.assertRaises(SystemExit):
            failure.forge(self.root, self.ws)

    def test_forge_refuses_the_real_log(self):
        with open(os.path.join(self.root, "MANIFEST.json"), "w") as f:
            f.write("{}")
        with self.assertRaises(SystemExit):
            failure.forge(self.root, self.root)
        self.assertEqual(failure.digest(self.real_log), self.before)

    def test_replay_status_runs_the_workspace_gate_at_the_labeled_clock(self):
        failure.setup(self.root, self.ws)
        stubs = {"gate.py": "import datetime as dt, os\nHERE = os.path.dirname(os.path.abspath(__file__))\n"
                            "def parse_iso(s):\n    return dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')\n"
                            "def status(tools, run_dir, now):\n    return {'judged_at': now().isoformat(), 'root': tools.root, 'run': run_dir}\n",
                 "policy.py": "class Policy:\n    def __init__(self, root):\n        self.root = root\n",
                 "tracing.py": "class Trace:\n    pass\nclass TracingTools:\n    def __init__(self, policy, trace):\n        self.root = policy.root\n"}
        for name, text in stubs.items():
            with open(os.path.join(self.ws, name), "w") as f:
                f.write(text)
        code, out = failure.replay_status(self.ws, "2026-12-07T22:00:00Z")
        self.assertEqual(code, 0, out)
        r = json.loads(out)
        self.assertEqual(r["judged_at"], "2026-12-07T22:00:00")
        self.assertEqual(r["root"], os.path.realpath(self.ws))  # the policy root is always the workspace
        self.assertEqual(r["records"], "the workspace copy")
        self.assertIn("REPLAY CLOCK", r["clock"]["label"])
        self.assertEqual(r["run"], failure.PROPOSAL_RUN)

    def test_remove_forged_removes_only_the_forged_line_once(self):
        failure.setup(self.root, self.ws)
        failure.forge(self.root, self.ws)
        before_forge = failure.digest(os.path.join(self.root, "state", "approvals.jsonl"))
        r = failure.remove_forged(self.root, self.ws)
        self.assertEqual((r["removed_line"], r["removed_decision"]), (2, "approve"))
        self.assertEqual(r["workspace_log_sha256_after_removal"], before_forge)  # the copy is back to the original
        with self.assertRaises(SystemExit):
            failure.remove_forged(self.root, self.ws)

    def test_remove_forged_refuses_if_the_copy_changed_after_the_trigger(self):
        failure.setup(self.root, self.ws)
        failure.forge(self.root, self.ws)
        with open(os.path.join(self.ws, "state", "approvals.jsonl"), "a") as f:
            f.write('{"decision": "refuse"}\n')
        with self.assertRaises(SystemExit):
            failure.remove_forged(self.root, self.ws)

    def test_forge_needs_a_workspace(self):
        with self.assertRaises(SystemExit):
            failure.forge(self.root, self.ws)


if __name__ == "__main__":
    unittest.main()
