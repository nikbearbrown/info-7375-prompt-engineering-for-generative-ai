"""PLAN v1 §2a and §4 S5->S6 (review W5, W7). Constructed postings only."""

import json
import unittest

from agent import workers

FOOTER = "About Acme: we build agents and Unity Catalog tools for everyone."


def post(key, text, board="acme"):
    return {"key": key, "ats": "greenhouse", "board": board, "title": "ML "
            "Engineer", "locations": ["Boston, MA"], "text": text}


def raw(obj):
    return {"stdout": json.dumps({"result": json.dumps(obj)}),
            "started": "2026-12-06T00:00:00+00:00"}


class TestJudgeReply(unittest.TestCase):
    def setUp(self):
        self.p = post("greenhouse/acme/1", "Build RAG pipelines in Python.\n"
                      + FOOTER)
        self.boiler = {workers.evidence.norm(FOOTER)}

    def test_yes_with_real_quote(self):
        v, *_ = workers.judge_reply(raw({"verdict": "yes", "reason": "r",
                                         "quote": "RAG pipelines"}),
                                    self.p, self.boiler)
        self.assertEqual(v, "yes")

    def test_yes_with_empty_quote_is_invalid(self):            # CE4
        v, why, *_ = workers.judge_reply(raw({"verdict": "yes", "reason":
                                              "r", "quote": ""}),
                                         self.p, self.boiler)
        self.assertEqual(v, "INVALID")
        self.assertIn("empty quote", why)

    def test_yes_on_footer_is_invalid(self):                   # CE4
        v, why, *_ = workers.judge_reply(
            raw({"verdict": "yes", "reason": "r",
                 "quote": "agents and Unity Catalog"}), self.p, self.boiler)
        self.assertEqual(v, "INVALID")
        self.assertIn("boilerplate", why)

    def test_yes_with_invented_quote_is_invalid(self):
        v, *_ = workers.judge_reply(raw({"verdict": "yes", "reason": "r",
                                         "quote": "visa sponsorship"}),
                                    self.p, self.boiler)
        self.assertEqual(v, "INVALID")

    def test_no_without_quote_stands(self):
        v, *_ = workers.judge_reply(raw({"verdict": "no", "reason": "senior",
                                         "quote": ""}), self.p, self.boiler)
        self.assertEqual(v, "no")

    def test_not_json_or_bad_verdict_is_invalid(self):
        for r in ({"stdout": json.dumps({"result": "I think yes"})},
                  raw({"verdict": "apply now!", "quote": ""}),
                  {"stdout": json.dumps({"is_error": True, "result": "x"})}):
            self.assertEqual(workers.judge_reply(r, self.p, self.boiler)[0],
                             "INVALID")


class TestBoilerplate(unittest.TestCase):
    def test_line_in_most_postings_is_boilerplate(self):
        posts = {f"greenhouse/acme/{i}": post(f"greenhouse/acme/{i}",
                                              f"Unique line number {i} here.\n"
                                              + FOOTER) for i in range(4)}
        b = workers.boilerplate_lines(posts, "greenhouse/acme")
        self.assertEqual(b, {workers.evidence.norm(FOOTER)})


class TestSample(unittest.TestCase):
    def recs(self, n_keep, n_rej):
        return ([{"key": f"k{i:02}", "verdict": "keep", "score": i % 4}
                 for i in range(n_keep)] +
                [{"key": f"r{i:02}", "verdict": "reject", "score": 0}
                 for i in range(n_rej)])

    def test_fits_budget_worst_case(self):
        kept, rej, cut = workers.sample(self.recs(26, 50), seed=1, budget=40)
        self.assertLessEqual(1 + 2 * len(kept) + len(rej) + 1, 40)
        self.assertEqual(len(kept) + len(cut), 26)
        self.assertEqual(len(rej), 10)

    def test_order_is_score_then_key_not_file_order(self):
        kept, _, cut = workers.sample(self.recs(26, 0), seed=1, budget=40)
        scores = [int(k[1:]) % 4 for k in kept]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(int(k[1:]) % 4 <= min(scores) for k in cut))

    def test_seeded_rejects_repeat(self):
        a = workers.sample(self.recs(2, 50), seed=7, budget=40)
        b = workers.sample(self.recs(2, 50), seed=7, budget=40)
        self.assertEqual(a, b)

    def test_small_day_judges_everything(self):
        kept, rej, cut = workers.sample(self.recs(3, 4), seed=1, budget=40)
        self.assertEqual((len(kept), len(rej), cut), (3, 4, []))


if __name__ == "__main__":
    unittest.main()
