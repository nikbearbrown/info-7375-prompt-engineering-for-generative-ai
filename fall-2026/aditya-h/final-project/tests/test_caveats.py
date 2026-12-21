"""Source caveats (added 2026-12-19 after Aditya's corpus decisions): they must reach every reader of a source."""

import unittest

from productlens import gates, policy
from productlens.corpus import source_fingerprint

from tests.helpers import DEFER, SOURCES, Env, scenario, start

CAVEAT = "General US adult population, not international students."


class Caveats(unittest.TestCase):
    def setUp(self):
        self.env = Env()
        self.srcs = [dict(SOURCES[0], caveat=CAVEAT)] + SOURCES[1:]
        self.env.add(scenario("S97", sources=self.srcs))

    def tearDown(self):
        self.env.cleanup()

    def test_agents_receive_the_caveat_with_the_source(self):
        out = policy.handle_tool_request(policy.Policy({"T-A1"}), scenario(sources=self.srcs), {"tool": "read_source", "source_id": "T-A1"})
        self.assertEqual(out["caveat"], CAVEAT)
        plain = policy.handle_tool_request(policy.Policy({"T-A2"}), scenario(sources=self.srcs), {"tool": "read_source", "source_id": "T-A2"})
        self.assertNotIn("caveat", plain)

    def test_gate1_shows_caveat_and_changing_it_voids_approval(self):
        run, _ = start(self.env, "S97", gate_answers=DEFER)
        content = run.gate1_content()
        self.assertIn("caveat: " + CAVEAT, gates.render_gate1(content))
        rec = gates.decide(1, content, "approve", "Tester", gates.gate_hash(1, content))
        self.assertNotEqual(source_fingerprint(self.srcs[0]), source_fingerprint(dict(self.srcs[0], caveat="changed")))
        changed = dict(content, sources=[dict(content["sources"][0], caveat="changed")] + content["sources"][1:])
        self.assertIsNotNone(gates.approval_problem(rec, 1, changed))

    def test_exported_brief_carries_the_caveat(self):
        run, _ = start(self.env, "S97")
        self.assertEqual(run.state["status"], "succeeded")
        self.assertIn("Caveat: " + CAVEAT, (run.store.out / "brief.md").read_text())


if __name__ == "__main__":
    unittest.main()
