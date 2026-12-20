"""Search version 2 (step 8): a general change to how search_docs splits words, not tuned to version 1's misses.
Written before the code, after Ethan's second set of questions was committed (51555acc).

  version 1   lowercase words of letters and digits (what every run so far used)
  version 2   the same, plus: a joined form of hyphenated or underscored words (drop-off, drop_off -> dropoff), and the
              standard Snowball English stemmer on every word (reports, reported -> report)

Version 1 stays, unchanged. Each run records which version its agents searched with, and the citation check rebuilds
what the writer saw with that same version. Recall is measured for both versions on both sets of questions.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import cite, recall, replay, run, tools  # noqa: E402
from datasentry.tools import Tools  # noqa: E402
from test_gate import Env  # noqa: E402

CORPUS = [{"id": "a", "source": "s", "text": "tpep_dropoff_datetime The date and time when the meter was disengaged."},
          {"id": "b", "source": "s", "text": "Records include driver-reported passenger counts."},
          {"id": "c", "source": "s", "text": "total_amount The total amount charged to passengers."}]


class TestTheWords(unittest.TestCase):
    def test_version_1_is_unchanged(self):
        self.assertEqual(tools.tokens("tpep_dropoff_datetime, drop-off Reports", 1),
                         ["tpep", "dropoff", "datetime", "drop", "off", "reports"])

    def test_version_2_joins_hyphenated_and_underscored_words(self):
        self.assertIn("dropoff", tools.tokens("drop-off", 2))
        self.assertIn("dropoff", tools.tokens("drop_off", 2))
        self.assertIn("dropoff", tools.tokens("tpep_dropoff_datetime", 2))
        self.assertTrue({"drop", "off"} <= set(tools.tokens("drop-off", 2)))       # the parts are kept too

    def test_version_2_stems_with_the_standard_english_stemmer(self):
        self.assertEqual(tools.tokens("reports", 2), tools.tokens("reported", 2))
        self.assertEqual(tools.tokens("passengers", 2), tools.tokens("passenger", 2))

    def test_what_version_2_does_not_do(self):
        self.assertNotEqual(tools.tokens("neighbourhood", 2), tools.tokens("neighborhood", 2))   # spelling
        self.assertNotEqual(tools.tokens("minimum", 2), tools.tokens("min", 2))                  # synonyms

    def test_an_unknown_version_is_refused(self):
        with self.assertRaises(ValueError):
            tools.rank(CORPUS, "x", 5, version=3)


class TestTheRanking(unittest.TestCase):
    def test_a_hyphenated_query_finds_the_joined_word_only_in_version_2(self):
        self.assertNotIn("a", [r["id"] for r in tools.rank(CORPUS, "drop-off", 5, version=1)])
        self.assertEqual(tools.rank(CORPUS, "drop-off", 5, version=2)[0]["id"], "a")

    def test_the_default_is_version_1(self):
        self.assertEqual(tools.rank(CORPUS, "drop-off", 5), tools.rank(CORPUS, "drop-off", 5, version=1))

    def test_search_docs_uses_the_version_in_its_configuration(self):
        with tempfile.TemporaryDirectory() as d:
            idx = Path(d) / "chunks.json"
            idx.write_text(json.dumps(CORPUS))
            for v in (1, 2):
                (Path(d) / f"run{v}").mkdir()
                cfg = run.tool_config("writer", Path(d) / f"run{v}", "x", idx, 1, False, search_version=v)
                self.assertEqual(cfg["search_version"], v)
                got = Tools(cfg).call("search_docs", {"query": "drop-off", "k": 5})["result"]
                self.assertEqual(got, tools.rank(CORPUS, "drop-off", 5, version=v))


class TestEachRunRecordsItsVersion(unittest.TestCase):
    def test_a_run_records_the_version_its_agents_searched_with(self):
        from datasentry import exam
        from test_exam import TestScorer, full_plan, table
        from test_replay import make_recorded
        d = Path(tempfile.mkdtemp())
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        df.to_parquet(d / "clean.parquet", index=False)
        (d / "held").mkdir()
        df.to_parquet(d / "held" / "clean.parquet", index=False)
        exam.plant(df, full_plan(), 1026, d / "held" / "planted")
        st = run.live(dev_clean=d / "clean.parquet", runs_dir=d / "runs", heldout_dir=d / "held",
                      session_fn=replay.session_from(make_recorded(d / "rec", full_plan(), TestScorer.CHECKS)))
        self.assertEqual(st["search_version"], run.SEARCH_VERSION)
        self.assertEqual(json.loads((d / "runs" / st["run_id"] / "state.json").read_text())["search_version"],
                         run.SEARCH_VERSION)

    def test_a_recording_made_before_versions_existed_replays_with_version_1(self):
        e = Env()
        rec = json.loads((e.d / "recorded" / "state.json").read_text())
        self.assertNotIn("search_version", rec)
        self.assertEqual(json.loads((e.run / "state.json").read_text())["search_version"], 1)

    def test_the_citation_check_rebuilds_what_the_writer_saw_with_the_runs_version(self):
        searches = [{"query": "drop-off", "k": 5}]
        self.assertNotIn("a", cite.retrieved_ids(CORPUS, searches, version=1))
        self.assertIn("a", cite.retrieved_ids(CORPUS, searches, version=2))
        self.assertEqual(cite.retrieved_ids(CORPUS, searches), cite.retrieved_ids(CORPUS, searches, version=1))


class TestRecallForBothVersions(unittest.TestCase):
    def setUp(self):
        self.qs = json.loads(recall.QUESTIONS.read_text())
        self.chunks = json.loads((ROOT / self.qs["corpus"]).read_text())
        self.r = recall.compare(self.chunks, self.qs, k=5)

    def test_both_versions_on_both_sets(self):
        self.assertEqual(sorted(self.r["versions"]), ["1", "2"])
        for v in ("1", "2"):
            self.assertEqual(self.r["versions"][v]["first_set"]["asked"], 15)
            self.assertEqual(self.r["versions"][v]["second_set"]["asked"], 10)
            self.assertEqual(len(self.r["versions"][v]["second_set"]["unanswerable"]), 2)

    def test_version_1_on_the_first_set_is_still_the_committed_12_of_15(self):
        committed = json.loads((ROOT / "results" / "2026-12-17-retrieval" / "recall.json").read_text())
        self.assertEqual(self.r["versions"]["1"]["first_set"], committed)

    def test_it_says_which_set_was_written_when(self):
        self.assertIn("before version 2", self.r["second_set_written"])

    def test_the_second_sets_answers_are_real_passages(self):
        ids = {c["id"] for c in self.chunks}
        self.assertTrue(all(q["answer"] in ids for q in self.qs["second_set"]["questions"]))


class TestTheStemmerIsPinned(unittest.TestCase):
    def test_requirements_pin_it(self):
        self.assertIn("snowballstemmer==3.0.1", (ROOT / "requirements.txt").read_text().splitlines())


if __name__ == "__main__":
    unittest.main()
