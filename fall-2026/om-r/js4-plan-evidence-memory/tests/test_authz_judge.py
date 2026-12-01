"""Check 4's reading half (js4/authz_judge.py). Offline: a FakeClient stands in
for the API. Real runs are [key] steps for Om."""
import json
import tempfile
import unittest
from pathlib import Path

from js4 import authz_judge as aj
from tests.fake_anthropic import FakeClient

P = {"board": "palantir", "id": "u1", "title": "SWE",
     "content": "Build things. Candidates must have the right to work in Singapore. We cannot sponsor visas.",
     "meta": {}}


def answer(*items):
    return json.dumps({"sentences": [{"sentence": s, "stance": st} for s, st in items]})


class Judge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_key_raises_and_makes_no_call(self):
        with self.assertRaises(aj.MissingAPIKey):
            aj.get_client(env={})

    def test_valid_answer_is_accepted(self):
        loc = aj.located(P)
        sents = [h["sentence"] for h in loc["hits"]]
        c = FakeClient([answer((sents[0], "requires_existing_authorization"), (sents[1], "does_not_sponsor"))])
        r = aj.judge(P, c, transcript_dir=self.dir)
        self.assertEqual(r["status"], "ok", r["error"])
        self.assertEqual([s["stance"] for s in r["sentences"]], ["requires_existing_authorization", "does_not_sponsor"])
        self.assertEqual(len(list(self.dir.iterdir())), 1)  # transcript saved

    def test_invented_sentence_is_rejected_not_repaired(self):
        loc = aj.located(P)
        s0 = loc["hits"][0]["sentence"]
        c = FakeClient([answer((s0, "requires_existing_authorization"), ("We sponsor H-1B visas.", "sponsors"))])
        r = aj.judge(P, c, transcript_dir=self.dir)
        self.assertEqual(r["status"], "JUDGMENT_INVALID")
        self.assertIn("not one of the located sentences", r["error"])

    def test_missing_sentence_bad_stance_extra_keys_rejected(self):
        sents = [h["sentence"] for h in aj.located(P)["hits"]]
        for bad in [answer((sents[0], "does_not_sponsor")),
                    answer((sents[0], "maybe"), (sents[1], "sponsors")),
                    json.dumps({"sentences": [], "confidence": 0.9}),
                    "```json\n{}\n```"]:
            r = aj.judge(P, FakeClient([bad]), transcript_dir=self.dir)
            self.assertEqual(r["status"], "JUDGMENT_INVALID", bad)

    def test_wrong_model_or_stop_reason_rejected(self):
        sents = [h["sentence"] for h in aj.located(P)["hits"]]
        ok = answer((sents[0], "sponsors"), (sents[1], "sponsors"))
        self.assertEqual(aj.judge(P, FakeClient([ok], model="claude-sonnet-5"), transcript_dir=self.dir)["status"],
                         "JUDGMENT_INVALID")
        self.assertEqual(aj.judge(P, FakeClient([ok], stop_reason="refusal"), transcript_dir=self.dir)["status"],
                         "JUDGMENT_INVALID")

    def test_posting_with_no_located_text_makes_no_call(self):
        c = FakeClient([])
        r = aj.judge({**P, "content": "Python and RAG."}, c, transcript_dir=self.dir)
        self.assertEqual(r["status"], "not_needed")
        self.assertEqual(c.requests, [])

    def test_posting_text_is_data_in_the_prompt(self):
        sents = [h["sentence"] for h in aj.located(P)["hits"]]
        c = FakeClient([answer((sents[0], "sponsors"), (sents[1], "sponsors"))])
        aj.judge(P, c, transcript_dir=self.dir)
        req = c.requests[0]
        self.assertEqual(req["model"], "claude-opus-5-5")
        self.assertIn("data", req["system"])
        self.assertIn("<posting_sentences>", req["messages"][0]["content"])

    def test_budget_stops_calls(self):
        sents = [h["sentence"] for h in aj.located(P)["hits"]]
        ok = answer((sents[0], "sponsors"), (sents[1], "sponsors"))
        c = FakeClient([ok] * 3)
        out = aj.judge_many([P, P, P], c, transcript_dir=self.dir, max_calls=2)
        self.assertEqual(len(c.requests), 2)
        self.assertEqual(out[2]["status"], "budget_exhausted")

    def test_anthropic_host_goes_through_check_url(self):
        self.assertEqual(aj.API_URL, "https://api.anthropic.com/v1/messages")
