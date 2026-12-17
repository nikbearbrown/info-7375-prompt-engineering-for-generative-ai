"""Recall at k for search_docs (step 8): does the passage Ethan named for each question appear in the top k?
Written before datasentry/recall.py. Uses a small made-up corpus, so it says nothing about the real score.
"""
import json
import tempfile
import unittest
from pathlib import Path

from datasentry import recall, tools

CORPUS = [
    {"id": "a", "source": "s", "text": "passenger_count The number of passengers in the vehicle."},
    {"id": "b", "source": "s", "text": "trip_distance The elapsed trip distance in miles reported by the taximeter."},
    {"id": "c", "source": "s", "text": "fare_amount The time-and-distance fare calculated by the meter."},
]


def questions(qs, unanswerable=()):
    return {"corpus": "x", "questions": [{"id": f"q{i}", "question": q, "answer": a} for i, (q, a) in enumerate(qs)],
            "unanswerable": [{"id": "u", "question": q, "answer": None} for q in unanswerable]}


class TestRank(unittest.TestCase):
    def test_search_docs_and_recall_use_the_same_ranking(self):
        with tempfile.TemporaryDirectory() as d:
            idx = Path(d) / "chunks.json"
            idx.write_text(json.dumps(CORPUS))
            t = tools.Tools({"role": "writer", "run_dir": d, "docs_index": str(idx), "trace": str(Path(d) / "trace.jsonl")})
            got = [r["id"] for r in t.call("search_docs", {"query": "miles taximeter"})["result"]]
        self.assertEqual(got, [r["id"] for r in tools.rank(CORPUS, "miles taximeter", 5)])
        self.assertEqual(got[0], "b")

    def test_a_query_with_no_shared_word_returns_nothing(self):
        self.assertEqual(tools.rank(CORPUS, "zebra", 5), [])


class TestRecall(unittest.TestCase):
    def test_counts_a_hit_when_the_answer_is_in_the_top_k_and_records_its_rank(self):
        r = recall.measure(CORPUS, questions([("How many passengers were in the vehicle?", "a"),
                                              ("distance in miles", "b")]), k=5)
        self.assertEqual((r["found"], r["asked"]), (2, 2))
        self.assertEqual([q["rank"] for q in r["per_question"]], [1, 1])

    def test_a_miss_has_no_rank_and_lowers_the_score(self):
        r = recall.measure(CORPUS, questions([("distance in miles", "b"), ("zebra", "c")]), k=5)
        self.assertEqual((r["found"], r["asked"]), (1, 2))
        self.assertIsNone(r["per_question"][1]["rank"])
        self.assertEqual(r["recall"], 0.5)

    def test_k_limits_what_counts_as_found(self):
        q = "passengers elapsed distance miles"  # b shares three words, a shares one: a comes second
        self.assertEqual([x["id"] for x in tools.rank(CORPUS, q, 5)][:2], ["b", "a"])
        qs = questions([(q, "a")])
        self.assertEqual(recall.measure(CORPUS, qs, k=2)["found"], 1)
        self.assertEqual(recall.measure(CORPUS, qs, k=1)["found"], 0)

    def test_unanswerable_questions_are_reported_but_not_scored(self):
        r = recall.measure(CORPUS, questions([("distance in miles", "b")], ["Can the fare be negative?"]), k=5)
        self.assertEqual(r["asked"], 1)
        self.assertEqual(len(r["unanswerable"]), 1)
        self.assertIn("top", r["unanswerable"][0])

    def test_refuses_an_answer_id_that_is_not_in_the_corpus(self):
        with self.assertRaises(ValueError):
            recall.measure(CORPUS, questions([("anything", "zz")]), k=5)

    def test_the_real_questions_file_names_only_real_passages(self):
        root = Path(__file__).resolve().parent.parent
        qs = json.loads((root / "eval" / "retrieval_questions.json").read_text())
        ids = {c["id"] for c in json.loads((root / qs["corpus"]).read_text())}
        self.assertTrue(all(q["answer"] in ids for q in qs["questions"]))
        self.assertTrue(10 <= len(qs["questions"]) <= 15)


if __name__ == "__main__":
    unittest.main()
