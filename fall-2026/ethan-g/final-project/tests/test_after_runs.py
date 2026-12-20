"""Fixes made after the runs (2026-12-18). Written before the code. None of them touches a scorer file
(score.py, score_checks.py, exam.py, loop.py) or the contract, so the recorded runs and Ethan's approval stand as they
were; every run in runs/ was made before these fixes.

1. Gate warnings (issues R3, R5, D9): the gate warns about date windows in the checks (final-2 pinned dates to
   September 2026, so October flagged every good row) and about upper limits with no headroom over the largest value in
   the development clean copy (final-2's 6 / 100.26 / 500 were exactly the development maximums).
2. The path guard (D6): a real column name is not refused just because it contains a word such as "planted" or "exam".
3. The trace keeps every argument in full (C4); it used to cut them at 300 characters.
4. pandera's FutureWarnings are silenced in the run, gate and tool processes (C5), never in the scorer files.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import gate, tools  # noqa: E402
from test_gate import Env  # noqa: E402
from test_tools import make_run, trace  # noqa: E402


def dev():
    """Like the September development copy: one month of pickups, maximums 6, 100.26 and 500."""
    t = pd.date_range("2026-09-01 00:27", "2026-09-30 23:53", periods=50)
    return pd.DataFrame({"tpep_pickup_datetime": t, "tpep_dropoff_datetime": t + pd.Timedelta(minutes=12),
                         "passenger_count": [0.0, 6.0] * 25, "trip_distance": [0.0, 100.26] * 25,
                         "fare_amount": [0.0, 500.0] * 25})


def checks(pickup, passengers, distance, fare):
    return f'''import pandas as pd
import pandera.pandas as pa
schema = pa.DataFrameSchema({{
    # pickup window
    "tpep_pickup_datetime": pa.Column("datetime64[us]", checks=[{pickup}]),
    # passengers
    "passenger_count": pa.Column(float, checks=[{passengers}]),
    # distance
    "trip_distance": pa.Column(float, checks=[{distance}]),
    # fare
    "fare_amount": pa.Column(float, checks=[{fare}]),
}})
'''


FINAL_2 = checks('pa.Check.in_range(pd.Timestamp("2026-09-01 00:00:00"), pd.Timestamp("2026-10-01 00:00:00"))',
                 "pa.Check.in_range(0, 6)", "pa.Check.in_range(0.0, 100.26)", "pa.Check.in_range(0.0, 500.0)")
RERUN = checks('pa.Check.notnull()', "pa.Check.le(9)", "pa.Check.le(500.0)", "pa.Check.le(2500.0)")
GREEN = checks('pa.Check.in_range(pd.Timestamp("2026-01-01"), pd.Timestamp("2027-01-01"))',
               "pa.Check.in_range(0, 9)", "pa.Check.ge(0.0)", "pa.Check.less_than_or_equal_to(max_value=2500.0)")


class TestGateWarnings(unittest.TestCase):
    def kinds(self, code):
        return [(w["kind"], w["column"]) for w in gate.fit_warnings(code, dev())]

    def test_final_2_dates_pinned_to_the_development_month_and_limits_equal_to_its_maximums(self):
        w = gate.fit_warnings(FINAL_2, dev())
        dates = [x for x in w if x["kind"] == "date window"]
        self.assertEqual([x["column"] for x in dates], ["tpep_pickup_datetime"])
        self.assertTrue(dates[0]["fitted"])
        self.assertIn("2026-10-01", dates[0]["text"])
        self.assertEqual(sorted(x["column"] for x in w if x["kind"] == "no headroom"),
                         ["fare_amount", "passenger_count", "trip_distance"])

    def test_the_approved_reruns_limits_have_headroom_and_no_dates(self):
        self.assertEqual(self.kinds(RERUN), [])

    def test_a_wide_date_window_is_still_shown_but_not_called_fitted(self):
        w = gate.fit_warnings(GREEN, dev())
        dates = [x for x in w if x["kind"] == "date window"]
        self.assertEqual(len(dates), 1)
        self.assertFalse(dates[0]["fitted"])
        self.assertIn("2027-01-01", dates[0]["text"])

    def test_a_ceiling_in_keyword_form_and_a_ceiling_just_above_the_maximum_are_found(self):
        self.assertIn(("no headroom", "passenger_count"), self.kinds(GREEN.replace("in_range(0, 9)", "le(6.2)")))
        self.assertNotIn(("no headroom", "passenger_count"), self.kinds(GREEN.replace("in_range(0, 9)", "le(7)")))
        self.assertIn(("no headroom", "fare_amount"),
                      self.kinds(GREEN.replace("max_value=2500.0", "max_value=500.0")))

    def test_floors_and_unreadable_code_give_no_warning(self):
        self.assertEqual(self.kinds(checks("pa.Check.notnull()", "pa.Check.ge(0)", "pa.Check.ge(0.0)",
                                           "pa.Check.ge(0.0)")), [])
        self.assertEqual(gate.fit_warnings("this is not python (", dev()), [])

    def test_the_view_shows_the_warnings_section(self):
        e = Env()
        text = gate.view(e.run, **{k: v for k, v in e.kw().items() if k != "manifest"})
        self.assertIn("Date windows and limits with no headroom", text)


def with_columns(d, role, *names):
    t = make_run(d, role)
    df = pd.read_parquet(t.cfg["dev_clean"])
    for n in names:
        df[n] = 1.0
    df.to_parquet(t.cfg["dev_clean"], index=False)
    return t


class TestPathGuard(unittest.TestCase):
    def test_a_real_column_with_a_guarded_word_in_its_name_is_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            t = with_columns(d, "writer", "planted_area", "exam")
            self.assertTrue(t.call("profile_column", {"name": "planted_area"})["ok"])
            self.assertTrue(t.call("profile_column", {"name": "exam"})["ok"])
            self.assertTrue(t.call("search_docs", {"query": "planted_area units"})["ok"])

    def test_the_guarded_words_and_paths_are_still_refused_around_a_column_name(self):
        for bad in ["planted_area held-out", "../planted/planted_area.parquet", "exam/plan.json", "/etc/passwd",
                    "planted"]:
            with tempfile.TemporaryDirectory() as d:
                t = with_columns(d, "writer", "planted_area")
                r = t.call("search_docs", {"query": bad})
                self.assertFalse(r["ok"], bad)
                self.assertIn("forbidden", r["refused"])

    def test_a_name_that_is_not_a_column_gets_no_pass(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            r = t.call("profile_column", {"name": "planted_area"})
            self.assertIn("forbidden", r["refused"])


class TestFullTraceArguments(unittest.TestCase):
    def test_long_arguments_are_kept_whole(self):
        code = "import pandera.pandas as pa\n" + "# a long comment line\n" * 40 + \
               'schema = pa.DataFrameSchema({"fare_amount": pa.Column(float, pa.Check.ge(0))})  # fares are never negative\n'
        self.assertGreater(len(json.dumps({"code": code})), 300)
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            t.call("write_checks", {"code": code})
            self.assertEqual(json.loads(trace(d)[-1]["args"]), {"code": code})


class TestQuietOutput(unittest.TestCase):
    def test_pandera_future_warnings_are_silenced_and_other_warnings_are_not(self):
        prog = ("import warnings, datasentry.run\n"
                "warnings.warn_explicit('from pandera', FutureWarning, 'error_formatters.py', 265, "
                "module='pandera.backends.pandas.error_formatters')\n"
                "warnings.warn_explicit('from elsewhere', FutureWarning, 'other.py', 1, module='other')\n")
        p = subprocess.run([sys.executable, "-c", prog], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("from pandera", p.stderr)
        self.assertIn("from elsewhere", p.stderr)

    def test_no_scorer_file_silences_anything(self):
        for f in gate.SCORER_FILES:
            self.assertNotIn("filterwarnings", (ROOT / f).read_text(), f)


if __name__ == "__main__":
    unittest.main()
