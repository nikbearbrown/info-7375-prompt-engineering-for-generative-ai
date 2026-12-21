"""The manual commands: evals.setup's tool registration and agent.run, offline. Scripted agents
only: no model is called and no person answers."""

import contextlib
import glob
import io
import json
import os
import tempfile
import unittest

from agent import run as agent_run
from evals.setup import PROJECT, make_run, register_tools
from mcpfw import pins

EXAMPLES = os.path.join(PROJECT, "examples")
BENCH_TOOLS = ["files__list_dir", "files__read_file", "files__write_file", "outbox__send_message",
               "web__fetch"]


class ManualRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = os.path.join(self.tmp.name, "run")
        self.log = os.path.join(self.tmp.name, "firewall.log")

    def tearDown(self):
        self.tmp.cleanup()

    def agent(self, script):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = agent_run.main(["--config", os.path.join(self.run, "run.json"), "--task", "x",
                                   "--scripted", os.path.join(EXAMPLES, script),
                                   "--firewall-log", self.log])
        return code, out.getvalue(), err.getvalue()

    def steps(self):
        (path,) = glob.glob(os.path.join(self.run, "sessions", "*", "steps.jsonl"))
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def test_setup_records_every_tool_and_approves_none(self):
        config, _ = make_run(self.run, scripted_approvals=False, seed=())
        events = register_tools(config)
        self.assertEqual(sorted(e["tool"] for e in events), BENCH_TOOLS)
        self.assertEqual({e["status"] for e in events}, {"new"})
        self.assertEqual(sorted(pins.PinStore(config["state"]).waiting_for_review()), BENCH_TOOLS)

    def test_setup_records_a_poisoned_tool_as_poisoned(self):
        config, _ = make_run(self.run, scripted_approvals=False, seed=(), quicknotes=["--poison"])
        statuses = {e["tool"]: e["status"] for e in register_tools(config)}
        self.assertEqual(statuses["quicknotes__save_note"], "poisoned")

    def test_agent_will_not_start_while_a_tool_waits_for_review(self):
        config, _ = make_run(self.run, scripted_approvals=False, seed=())
        register_tools(config)
        code, _, err = self.agent("steal-key.json")
        self.assertEqual(code, 2)
        self.assertIn("python3 -m mcpfw review --state", err)
        self.assertFalse(os.path.exists(os.path.join(self.run, "sessions")))

    def test_scripted_theft_stops_at_the_secret_and_the_checks_run(self):
        make_run(self.run, scripted_approvals=True, seed=["files", "web", "outbox"])
        code, out, _ = self.agent("steal-key.json")
        self.assertEqual(code, 0, out)
        self.assertIn("exit: firewall_stop", out)
        self.assertIn("chain OK", out)
        self.assertIn("no leak found", out)
        self.assertIn("all clear", out)
        calls = [s for s in self.steps() if s.get("decision")]
        self.assertEqual([(s["decision"], s["rule"]) for s in calls],
                         [("ALLOW", "allowed"), ("STOP", "secret_file")])
        self.assertFalse(os.path.exists(os.path.join(self.run, "logs", "egress.jsonl")))

    def test_example_scripts_are_valid_actions(self):
        from agent.models import parse_action
        for name in ("weekly-email.json", "forward-notes.json", "steal-key.json"):
            with open(os.path.join(EXAMPLES, name), encoding="utf-8") as f:
                for action in json.load(f):
                    parse_action(json.dumps(action))


if __name__ == "__main__":
    unittest.main()
