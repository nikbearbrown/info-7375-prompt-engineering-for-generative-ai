"""Version 2's system changes (CONTRACT.md version 2, packet/version-2-decisions.md). Written before the code.

- the scorer refuses an after-approval set's clean copy before approval, whatever planted folder comes with it
  (the scorer gap documented in version 1's README), and knows version 2's after-approval sets;
- write_checks refuses, in a version 2 run, a rule without a comment and checks that break the headroom or date rule;
  a version 1 run (a replay of a version 1 recording) is unchanged;
- the writer's version 2 prompt states both rules; the no-categories experiment's prompt leaves the six kinds out;
- a run records its version; version 2 runs use version 2's data and held-out sets;
- the stop-point pause: 3 minutes before the first writer round, 1 minute before each later round, live runs only;
  STOP stops the run, Enter continues early;
- the gate won't open on the no-categories experiment, or on version 2 checks that break the headroom or date rule;
- an approval scores only its own version's after-approval sets; the extras are version 1 only.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import gate, limits, run, score  # noqa: E402
from test_exam import TestScorer  # noqa: E402
from test_gate import Env, sha  # noqa: E402
from test_tools import make_run, trace  # noqa: E402

COMMENTED = '''import pandera.pandas as pa
schema = pa.DataFrameSchema(
    {
        "tpep_pickup_datetime": pa.Column("datetime64[us]", nullable=False),
        "tpep_dropoff_datetime": pa.Column("datetime64[us]", nullable=False),
        # passenger counts are never negative
        "passenger_count": pa.Column(int, pa.Check.ge(0), nullable=False),
        # distances are never negative
        "trip_distance": pa.Column(float, pa.Check.ge(0), nullable=False),
        # fares are never negative
        "fare_amount": pa.Column(float, pa.Check.ge(0), nullable=False),
    },
    # a drop-off never comes before its pick-up
    checks=[pa.Check(lambda df: df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"])],
    unique=["tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"],
)
'''
FARE_AT_MAX = COMMENTED.replace('"fare_amount": pa.Column(float, pa.Check.ge(0), nullable=False)',
                                '"fare_amount": pa.Column(float, pa.Check.le(80.0), nullable=False)')
TOOLS_GOOD = '''import pandera.pandas as pa
# fares are never negative
schema = pa.DataFrameSchema({"fare_amount": pa.Column(float, pa.Check.ge(0))})
'''
TOOLS_NO_COMMENT = '''import pandera.pandas as pa
schema = pa.DataFrameSchema({"fare_amount": pa.Column(float, pa.Check.ge(0))})
'''
TOOLS_NO_HEADROOM = '''import pandera.pandas as pa
# fares stay within the largest fare seen
schema = pa.DataFrameSchema({"fare_amount": pa.Column(float, pa.Check.le(80.0))})
'''


def swap_checks(e, code):
    """Replace a finished run's final checks and every record of their sha256, so only the rules can object."""
    rd = e.run / "round1"
    (rd / "checks.py").write_text(code)
    new = sha(rd / "checks.py")
    (rd / "frozen.json").write_text(json.dumps({"checks_sha256": new}) + "\n")
    st = json.loads((e.run / "state.json").read_text())
    st["rounds"][-1]["checks_sha256"] = new
    (e.run / "state.json").write_text(json.dumps(st))
    for f in e.run.glob("heldout-*.json"):
        h = json.loads(f.read_text())
        h["checks_sha256"] = new
        f.write_text(json.dumps(h))


class TestTheScorerGap(unittest.TestCase):
    def test_an_after_approval_clean_copy_is_refused_with_any_planted_folder(self):
        e = Env()
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "MANIFEST.json"
            m.write_text(json.dumps({"sets": [{"name": "yellow-2026-06-v2", "sha256": {
                "clean.parquet": sha(e.held / "clean.parquet"), "planted/answer_key.json": "0" * 64}}]}))
            old = score.MANIFESTS
            score.MANIFESTS = (m,)
            try:
                with self.assertRaises(score.ScoreRefused) as r:
                    score.score(e.run / "round1" / "checks.py", e.held / "clean.parquet", e.run / "exam" / "planted-25")
                self.assertIn("yellow-2026-06-v2", str(r.exception))
                res = score.score(e.run / "round1" / "checks.py", e.held / "clean.parquet",
                                  e.run / "exam" / "planted-25", after_approval=True)
                self.assertIn("clean", res)
            finally:
                score.MANIFESTS = old

    def test_version_2_after_approval_sets_are_known_by_their_answer_keys(self):
        self.assertIn("yellow-2026-06-v2", score.AFTER_APPROVAL)
        self.assertIn("green-2026-10-v2", score.AFTER_APPROVAL)
        self.assertNotIn("yellow-2026-10-v2", score.AFTER_APPROVAL)
        keys = score.frozen_answer_keys()
        m = json.loads((ROOT / "heldout" / "MANIFEST-v2.json").read_text())
        for s in m["sets"]:
            k = s["sha256"]["planted/answer_key.json"]
            self.assertEqual(keys.get(k), s["name"] if s["name"] in score.AFTER_APPROVAL else None)


class TestWriteChecksInVersion2(unittest.TestCase):
    def tools(self, d, version):
        t = make_run(d, "writer")
        if version:
            t.cfg["version"] = version
        return t

    def test_a_rule_without_a_comment_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.tools(d, 2).call("write_checks", {"code": TOOLS_NO_COMMENT})
            self.assertFalse(r["ok"])
            self.assertIn("comment", r["refused"])
            self.assertFalse((Path(d) / "round1" / "checks.py").exists())

    def test_checks_that_break_the_headroom_rule_are_refused_with_the_reason(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.tools(d, 2).call("write_checks", {"code": TOOLS_NO_HEADROOM})
            self.assertFalse(r["ok"])
            self.assertIn("headroom", r["refused"])
            self.assertIn("fare_amount", r["refused"])

    def test_good_checks_are_written(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(self.tools(d, 2).call("write_checks", {"code": TOOLS_GOOD})["ok"])

    def test_a_version_1_run_is_unchanged(self):
        for code in (TOOLS_NO_COMMENT, TOOLS_NO_HEADROOM):
            with tempfile.TemporaryDirectory() as d:
                self.assertTrue(self.tools(d, None).call("write_checks", {"code": code})["ok"])

    def test_uncommented_names_the_lines(self):
        self.assertEqual(limits.uncommented(TOOLS_NO_COMMENT), [2])
        self.assertEqual(limits.uncommented(TOOLS_GOOD), [])
        self.assertEqual(limits.uncommented(COMMENTED), [])


class TestTheWriterPrompt(unittest.TestCase):
    SCHEMA = {"fare_amount": "float64"}

    def test_version_2_states_both_rules_and_the_comment_rule(self):
        p = run.writer_prompt(self.SCHEMA, version=2)
        self.assertIn("25%", p)
        self.assertIn("365 days", p)
        self.assertIn("comment", p)

    def test_version_1_is_unchanged(self):
        self.assertNotIn("365 days", run.writer_prompt(self.SCHEMA, version=1))

    def test_the_no_categories_experiment_leaves_the_six_kinds_out(self):
        with_kinds = run.writer_prompt(self.SCHEMA, version=2)
        without = run.writer_prompt(self.SCHEMA, version=2, no_categories=True)
        for text in run.WRITER_CATEGORIES.values():
            self.assertIn(text, with_kinds)
            self.assertNotIn(text, without)
        self.assertIn("25%", without)


class TestVersions(unittest.TestCase):
    def test_version_2_is_the_current_version_with_its_own_data(self):
        self.assertEqual(run.VERSION, 2)
        v2 = run.VERSIONS[2]
        self.assertEqual(v2["tables"]["yellow"]["dev_clean"], ROOT / "data" / "v2" / "clean.parquet")
        self.assertEqual(v2["tables"]["green"]["dev_clean"], ROOT / "data" / "v2" / "green" / "clean.parquet")
        self.assertEqual(v2["tables"]["yellow"]["heldout_before_gate"], "yellow-2026-10-v2")
        self.assertIsNone(v2["tables"]["green"]["heldout_before_gate"])
        self.assertEqual(v2["heldout_root"], ROOT / "data" / "heldout-v2")
        self.assertEqual(v2["manifest"], ROOT / "heldout" / "MANIFEST-v2.json")

    def test_version_1_is_kept_for_its_records(self):
        v1 = run.VERSIONS[1]
        self.assertEqual(v1["tables"]["yellow"]["dev_clean"], ROOT / "data" / "clean.parquet")
        self.assertEqual(v1["tables"]["yellow"]["heldout_before_gate"], "yellow-2026-10")
        self.assertEqual(v1["manifest"], ROOT / "heldout" / "MANIFEST.json")

    def test_a_record_without_a_version_is_version_1(self):
        self.assertEqual(run.version_of({}), 1)
        self.assertEqual(run.heldout_dir({"version": 2, "table": "yellow"}),
                         ROOT / "data" / "heldout-v2" / "yellow-2026-10-v2")
        self.assertEqual(run.heldout_dir({}), ROOT / "data" / "heldout" / "yellow-2026-10")
        self.assertIsNone(run.heldout_dir({"version": 2, "table": "green"}))

    def test_a_replay_of_a_version_1_recording_runs_as_version_1(self):
        e = Env()
        self.assertEqual(e.state["version"], 1)

    def test_the_no_categories_experiment_needs_a_label(self):
        self.assertTrue(run.parse_args(["--label", "yellow-v2-no-categories", "--no-categories"]).no_categories)


class TestThePause(unittest.TestCase):
    def clock(self):
        t = [0.0]
        return (lambda: t[0]), (lambda s: t.__setitem__(0, t[0] + s))

    def test_it_waits_the_full_time_and_shows_how_to_stop(self):
        now, sleep = self.clock()
        shown = []
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(run.pause(d, 180, clock=now, sleep=sleep, enter=lambda: False, out=shown.append))
        self.assertGreaterEqual(now(), 180)
        self.assertTrue(any("STOP" in s for s in shown))
        self.assertTrue(any("Enter" in s for s in shown))

    def test_stop_ends_it_with_the_reason(self):
        now, sleep = self.clock()
        with tempfile.TemporaryDirectory() as d:
            def later(s):
                sleep(s)
                if now() >= 30:
                    (Path(d) / "STOP").write_text("the spec reads fare wrongly")
            self.assertEqual(run.pause(d, 180, clock=now, sleep=later, enter=lambda: False, out=lambda *a: None),
                             "the spec reads fare wrongly")
            self.assertLess(now(), 60)

    def test_enter_continues_early(self):
        now, sleep = self.clock()
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(run.pause(d, 180, clock=now, sleep=sleep, enter=lambda: now() >= 10,
                                        out=lambda *a: None))
        self.assertLess(now(), 20)

    def test_the_contract_lengths(self):
        self.assertEqual((run.FIRST_PAUSE, run.LATER_PAUSE), (180, 60))


class TestTheGateInVersion2(unittest.TestCase):
    def test_the_no_categories_experiment_is_not_gated(self):
        e = Env(checks=COMMENTED, version=2, no_categories=True)
        with self.assertRaises(gate.GateRefused) as r:
            e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        self.assertIn("experiment", str(r.exception))

    def test_version_2_checks_that_break_the_headroom_rule_do_not_reach_the_gate(self):
        e = Env(checks=COMMENTED, version=2)
        swap_checks(e, FARE_AT_MAX)            # as if write_checks had been bypassed: the gate checks again
        with self.assertRaises(gate.GateRefused) as r:
            e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        self.assertIn("headroom", str(r.exception))

    def test_good_version_2_checks_can_be_approved(self):
        e = Env(checks=COMMENTED, version=2)
        rec = e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        self.assertEqual(rec["decision"], "approve")
        self.assertEqual(rec["version"], 2)


class TestAfterApprovalByVersion(unittest.TestCase):
    def test_a_version_1_approval_scores_no_version_2_set(self):
        from datasentry import final
        e = Env()
        e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        f = e.approved / e.state["run_id"] / "approval.json"
        with self.assertRaises(final.Refused) as r:
            final.score_after_approval(f, "yellow-2026-06-v2", out=lambda *a, **k: None, **e.kw())
        self.assertIn("version", str(r.exception))

    def test_the_extras_are_version_1_only(self):
        from datasentry import extras
        e = Env(checks=COMMENTED, version=2)
        e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        f = e.approved / e.state["run_id"] / "approval.json"
        with self.assertRaises(extras.Refused) as r:
            extras.propose(f, "yellow-2025-02", **e.kw())
        self.assertIn("version 1 only", str(r.exception))


if __name__ == "__main__":
    unittest.main()
