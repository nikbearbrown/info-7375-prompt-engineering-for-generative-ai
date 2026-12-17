"""The citation check (CONTRACT.md section 12): every threshold in a rule must appear in a passage that rule cites, or in
a profile result the writer received; anything else is listed for the gate. Written before datasentry/cite.py.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import cite  # noqa: E402

CORPUS = [
    {"id": "yellow-dd-payment_type", "source": "s", "text": "payment_type A numeric code. 0 = Flex Fare trip 1 = Credit "
                                                            "card 2 = Cash 3 = No charge 4 = Dispute 5 = Unknown 6 = Voided trip"},
    {"id": "yellow-dd-fare_amount", "source": "s", "text": "fare_amount The time-and-distance fare calculated by the meter."},
    {"id": "pandera-greater_than", "source": "s", "text": "pa.Check.greater_than: strictly greater than a minimum value."},
    {"id": "pandera-greater_than_or_equal_to", "source": "s", "text": "pa.Check.ge: greater than or equal to."},
]
FARE = {"column": "fare_amount", "min": -2.5, "max": 120.0, "quantiles": {"0.01": 3.0, "0.99": 80.5},
        "top_values": [{"value": "10.0", "count": 9}]}
PAX = {"column": "passenger_count", "min": 0.0, "max": 6.0, "quantiles": {"0.5": 1.0}, "top_values": []}


def checks(columns, frame_checks=""):
    return ("import pandera.pandas as pa\n\nschema = pa.DataFrameSchema(\n    columns={\n" + columns +
            "    },\n    checks=[\n" + frame_checks + "    ],\n)\n")


def col(name, comment, check):
    c = f"        # {comment}\n" if comment else ""
    return f'        "{name}": pa.Column(float, checks=[\n{c}            {check},\n        ]),\n'


def numbers(report):
    return {n["value"]: n["traced_by"] for r in report["rules"] for n in r["numbers"]}


class TestTracing(unittest.TestCase):
    def test_a_number_in_a_cited_passage_is_traced_to_that_passage(self):
        code = checks(col("payment_type", "only known payment codes (yellow-dd-payment_type)", "pa.Check.isin([1, 2, 3, 4, 5, 6])"))
        r = cite.check(code, CORPUS, profiles={}, retrieved={"yellow-dd-payment_type"})
        self.assertEqual(set(numbers(r)), {1, 2, 3, 4, 5, 6})
        self.assertTrue(all(v == "passage yellow-dd-payment_type" for v in numbers(r).values()))
        self.assertEqual(r["untraced"], [])

    def test_a_number_in_a_profile_the_writer_received_is_traced_to_that_profile(self):
        code = checks(col("fare_amount", "no fare below the profile's minimum (profile fare_amount)", "pa.Check.ge(-2.5)"))
        r = cite.check(code, CORPUS, profiles={"fare_amount": FARE}, retrieved=set())
        self.assertEqual(numbers(r), {-2.5: "profile fare_amount min"})

    def test_a_profile_of_another_column_does_not_trace_a_number(self):
        code = checks(col("fare_amount", "fares stay small (profile)", "pa.Check.le(6)"))
        r = cite.check(code, CORPUS, profiles={"passenger_count": PAX}, retrieved=set())
        self.assertIsNone(numbers(r)[6])
        self.assertEqual([u["value"] for u in r["untraced"]], [6])

    def test_citing_the_fare_passage_does_not_trace_fare_at_least_zero(self):
        # Ethan's unanswerable retrieval question q16: no passage says a fare can't be negative
        code = checks(col("fare_amount", "no negative fares (yellow-dd-fare_amount)", "pa.Check.ge(0)"))
        r = cite.check(code, CORPUS, profiles={}, retrieved={"yellow-dd-fare_amount"})
        self.assertEqual([(u["value"], u["column"]) for u in r["untraced"]], [(0, "fare_amount")])

    def test_numbers_inside_a_whole_table_rule_use_the_columns_it_names(self):
        frame = ('        # trips under the longest profiled fare (profile fare_amount)\n'
                 '        pa.Check(lambda df: df["fare_amount"] <= 120.0, name="fare_cap"),\n')
        r = cite.check(checks("", frame), CORPUS, profiles={"fare_amount": FARE}, retrieved=set())
        self.assertEqual(numbers(r), {120.0: "profile fare_amount max"})
        self.assertEqual(r["rules"][0]["columns"], ["fare_amount"])

    def test_zero_and_zero_point_zero_are_the_same_number(self):
        code = checks(col("passenger_count", "at least zero passengers (profile)", "pa.Check.ge(0)"))
        r = cite.check(code, CORPUS, profiles={"passenger_count": PAX}, retrieved=set())
        self.assertEqual(numbers(r), {0: "profile passenger_count min"})

    def test_a_rule_with_no_number_has_nothing_to_trace(self):
        frame = ('        # trips end after they start\n'
                 '        pa.Check(lambda df: df["b"] >= df["a"], name="order"),\n')
        r = cite.check(checks("", frame), CORPUS, profiles={}, retrieved=set())
        self.assertEqual((r["rules"][0]["numbers"], r["untraced"]), ([], []))


class TestProblems(unittest.TestCase):
    def test_a_cited_id_that_is_not_in_the_corpus_is_a_problem(self):
        code = checks(col("fare_amount", "fare floor (yellow-dd-fare_minimum)", "pa.Check.ge(0)"))
        r = cite.check(code, CORPUS, profiles={}, retrieved=set())
        self.assertIn("cites yellow-dd-fare_minimum, which is not in the docs", r["rules"][0]["problems"])

    def test_a_passage_the_writer_never_retrieved_still_traces_but_is_a_problem(self):
        code = checks(col("payment_type", "known codes (yellow-dd-payment_type)", "pa.Check.isin([1, 2])"))
        r = cite.check(code, CORPUS, profiles={}, retrieved=set())
        self.assertEqual(r["untraced"], [])
        self.assertIn("cites yellow-dd-payment_type, which the writer never retrieved", r["rules"][0]["problems"])

    def test_a_longer_id_is_not_mistaken_for_a_shorter_one(self):
        code = checks(col("fare_amount", "see pandera-greater_than_or_equal_to", "pa.Check.ge(-2.5)"))
        r = cite.check(code, CORPUS, profiles={"fare_amount": FARE}, retrieved={"pandera-greater_than_or_equal_to"})
        self.assertEqual(r["rules"][0]["cited"], ["pandera-greater_than_or_equal_to"])

    def test_a_rule_with_no_comment_above_it_is_a_problem(self):
        r = cite.check(checks(col("fare_amount", None, "pa.Check.ge(-2.5)")), CORPUS,
                       profiles={"fare_amount": FARE}, retrieved=set())
        self.assertIn("no comment saying what it protects against", r["rules"][0]["problems"])

    def test_code_that_does_not_parse_is_reported_not_raised(self):
        r = cite.check("schema = (", CORPUS, profiles={}, retrieved=set())
        self.assertIn("does not parse", r["error"])


class TestWhatTheWriterReceived(unittest.TestCase):
    def trace(self):
        e = lambda role, rnd, tool, args, decision="allowed": {"role": role, "round": rnd, "tool": tool,
                                                               "args": json.dumps(args), "decision": decision}
        return [e("planner", 0, "profile_column", {"name": "trip_distance"}),
                e("writer", 1, "profile_column", {"name": "fare_amount"}),
                e("writer", 1, "profile_column", {"name": "passenger_count"}, "refused"),
                e("writer", 1, "search_docs", {"query": "payment codes", "k": 2}),
                e("writer", 2, "profile_column", {"name": "payment_type"})]

    def test_only_the_writers_allowed_calls_up_to_this_round_count(self):
        cols, searches = cite.received(self.trace(), upto_round=1)
        self.assertEqual(cols, ["fare_amount"])
        self.assertEqual(searches, [{"query": "payment codes", "k": 2}])
        self.assertEqual(cite.received(self.trace(), upto_round=2)[0], ["fare_amount", "payment_type"])

    def test_retrieved_ids_are_what_search_docs_returned_for_those_queries(self):
        got = cite.retrieved_ids(CORPUS, [{"query": "payment codes", "k": 2}])
        self.assertIn("yellow-dd-payment_type", got)
        self.assertLessEqual(len(got), 2)


class TestInARun(unittest.TestCase):
    def test_each_round_of_a_run_gets_a_citations_file_and_the_planners_profiles_do_not_count(self):
        from test_exam import TestScorer, full_plan, table
        from test_replay import make_recorded
        from datasentry import exam, replay, run
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            df.to_parquet(d / "clean.parquet", index=False)
            held = d / "heldout"
            df.to_parquet((held.mkdir() or held) / "clean.parquet", index=False)
            exam.plant(df, full_plan(), 1026, held / "planted")
            rec = make_recorded(d / "recorded", full_plan(), TestScorer.CHECKS)   # only the planner profiles a column
            (rec / "state.json").write_text(json.dumps({"dev_clean_sha256": run._sha(d / "clean.parquet"),
                                                        "docs_index": None, "max_writer_rounds": 3, "ablation": False}))
            state = replay.replay(rec, dev_clean=d / "clean.parquet", runs_dir=d / "runs", heldout_dir=held)
            c = json.loads((d / "runs" / state["run_id"] / "round1" / "citations.json").read_text())
        self.assertEqual(sorted(u["column"] for u in c["untraced"]), ["fare_amount", "passenger_count", "trip_distance"])
        self.assertEqual(c["profiles_received"], [])
        self.assertEqual(state["rounds"][0]["citations"]["untraced"], 3)
        self.assertEqual(len(c["checks_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
