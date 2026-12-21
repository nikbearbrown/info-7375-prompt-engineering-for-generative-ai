"""Source licence and attribution (added 2026-12-19 after Aditya's corpus approval, decisions 2 and 3).

Wherever an excerpt is reproduced for a person (Gate 1, brief.md, brief.html) its credit and licence go with it.
Changing either voids an approval. Neither is sent to the model, so A and C prompts are unchanged.
"""

import unittest

from productlens import gates, policy
from productlens.corpus import source_fingerprint

from tests.helpers import DEFER, SOURCES, Env, scenario, start

CREDIT = "A. Author and B. Author, Example Institute, 2023-09-26."
LICENCE = "CC BY-SA 2.5 or later; share-alike"


class Attribution(unittest.TestCase):
    def setUp(self):
        self.env = Env()
        self.srcs = [dict(s, attribution=CREDIT, license=LICENCE) for s in SOURCES]
        self.env.add(scenario("S96", sources=self.srcs))

    def tearDown(self):
        self.env.cleanup()

    def test_gate1_shows_credit_and_licence_and_changes_void_approval(self):
        run, _ = start(self.env, "S96", gate_answers=DEFER)
        content = run.gate1_content()
        page = gates.render_gate1(content)
        self.assertIn("credit: " + CREDIT, page)
        self.assertIn("licence: " + LICENCE, page)
        self.assertNotEqual(source_fingerprint(self.srcs[0]), source_fingerprint(dict(self.srcs[0], attribution="changed")))
        self.assertNotEqual(source_fingerprint(self.srcs[0]), source_fingerprint(dict(self.srcs[0], license="changed")))
        rec = gates.decide(1, content, "approve", "Tester", gates.gate_hash(1, content))
        changed = dict(content, sources=[dict(content["sources"][0], attribution="changed")] + content["sources"][1:])
        self.assertIsNotNone(gates.approval_problem(rec, 1, changed))

    def test_exports_carry_credit_and_licence(self):
        run, _ = start(self.env, "S96")
        self.assertEqual(run.state["status"], "succeeded")
        md = (run.store.out / "brief.md").read_text()
        self.assertIn("Credit: " + CREDIT, md)
        self.assertIn("Licence: " + LICENCE, md)
        html = (run.store.out / "brief.html").read_text()
        self.assertIn("<blockquote>", html)  # a supported claim reproduces its quote; the credit must sit beside it
        self.assertIn("Credit: " + CREDIT, html)
        self.assertIn("Licence: " + LICENCE, html)

    def test_model_never_receives_credit_or_licence(self):
        out = policy.handle_tool_request(policy.Policy({self.srcs[0]["id"]}), scenario(sources=self.srcs),
                                         {"tool": "read_source", "source_id": self.srcs[0]["id"]})
        self.assertNotIn("attribution", out)
        self.assertNotIn("license", out)


if __name__ == "__main__":
    unittest.main()
