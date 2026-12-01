"""Claude-scorer contract tests (written before any live call). Replies are constructed strings, not Claude output."""
import json
import pathlib
import unittest

import score_claude as sc

HERE = pathlib.Path(__file__).resolve().parents[1]
P = {"id": "greenhouse/stripe:1", "title": "Product Manager, Billing", "location_name": "New York",
     "us_office": True, "text": "You will own the billing roadmap. Stripe helps businesses accept payments."}


def reply(**o):
    d = {"posting_id": P["id"], "verdict": "Y", "evidence": ["You will own the billing roadmap."], "reason": "PM role, US."}
    d.update(o)
    return json.dumps(d)


class Contract(unittest.TestCase):
    def v(self, text, mode="title_location_text"):
        return sc.validate(text, P, sc.context(P, mode))

    def test_valid(self):
        self.assertEqual(self.v(reply())["status"], "valid")

    def test_quote_not_in_context_rejected(self):
        self.assertEqual(self.v(reply(evidence=["requires 2 years of experience"]))["status"], "invalid")

    def test_quote_from_text_rejected_when_context_is_title_only(self):
        self.assertEqual(self.v(reply(), mode="title_location")["status"], "invalid")

    def test_bad_verdict_and_prose_rejected(self):
        self.assertEqual(self.v(reply(verdict="yes"))["status"], "invalid")
        self.assertEqual(self.v("Sure! " + reply())["status"], "invalid")

    def test_typographic_apostrophes_and_dashes_fold(self):
        """Added after the TA-style review: the context had a curly apostrophe, Claude quoted a straight one."""
        p = dict(P, text="We\u2019re hiring \u2014 you will own billing.")
        ctx = sc.context(p, "title_location_text")
        ok = sc.validate(json.dumps({"posting_id": P["id"], "verdict": "Y", "evidence": ["We're hiring - you will own billing."],
                                     "reason": "r"}), p, ctx)
        self.assertEqual(ok["status"], "valid", ok.get("errors"))

    def test_runner_failure_is_invalid_not_verdict(self):
        def boom(prompt, model):
            raise RuntimeError("auth expired")
        out = sc.judge(P, HERE / "prompts" / "judge_p1.txt", runner=boom)
        self.assertEqual(out["status"], "invalid")
        self.assertNotIn("verdict", out)

    def test_prompt_rendering_and_one_change_between_prompts(self):
        p1 = (HERE / "prompts" / "judge_p1.txt").read_text()
        p2 = (HERE / "prompts" / "judge_p2.txt").read_text()
        self.assertIn("greenhouse/stripe:1", sc.render(p1, P, "title_location_text"))
        self.assertTrue(p2.startswith(p1.split("Is this posting worth")[0]))   # same up to the inserted rules
        self.assertTrue(p2.endswith(p1.split("POSTING:\n{{CONTEXT}}\n\n")[1].split("Is this posting worth")[1]))


if __name__ == "__main__":
    unittest.main()
