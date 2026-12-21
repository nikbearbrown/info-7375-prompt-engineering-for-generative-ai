"""The planner's extras (CONTRACT.md sections 10 and 16). Written before datasentry/extras.py.

Once the writer's checks are approved, the planner proposes extra defects for each held-out table: one planner call
per table, the same tool limits, seeing only the development profile and the docs, never the held-out data. Code
plants the extras into the frozen clean sample (in a new folder, never the frozen one), with a recorded seed and the
plan's sha256, and the approved checks are scored on them. The result is labelled "chosen by Claude" and reported
separately. A refused plan is recorded, and that table is reported with no extras.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import run  # noqa: E402
from datasentry.tools import Tools  # noqa: E402
from test_gate import Env, sha  # noqa: E402
from test_must_never import dt_table, fake_set, green_table  # noqa: E402

COLS = list(dt_table().columns)
EXTRAS = {"plantings": [
    {"op": "out_of_range", "columns": ["trip_distance"], "reason": "profile p99 is far below this"},
    {"op": "negative_value", "columns": ["passenger_count"], "reason": "a count can't be negative"},
    {"op": "missing_value", "columns": ["tpep_dropoff_datetime"], "reason": "every trip ends"},
]}


def extras():
    from datasentry import extras as x
    return x


def submitting(plan):
    """A planner session that submits one plan through its own tools, as the real one would."""
    def session(run_dir, role, prompt, rnd, dev_clean, docs_index, s, ablation, state):
        session.prompt, session.dev_clean = prompt, dev_clean
        Tools(run.tool_config(role, run_dir, dev_clean, docs_index, rnd, ablation, state.get("search_version", 1),
                              plan_kind=state.get("plan_kind"))).call("submit_plan", {"plan": plan})
        return "fake-planner", False
    return session


class TestTheExtrasPlanCheck(unittest.TestCase):
    def kinds(self):
        from datasentry import exam
        return exam.column_kinds(dt_table())

    def test_an_extras_only_plan_passes_though_the_full_plan_check_would_refuse_it(self):
        from datasentry import exam
        self.assertEqual(extras().check_extras(EXTRAS, self.kinds()), [])
        self.assertTrue(exam.check_plan(EXTRAS, self.kinds()))

    def test_it_still_refuses_what_is_mechanically_wrong(self):
        k = self.kinds()
        for bad in ({"plantings": []},
                    {"plantings": [{"op": "invalid_category", "columns": ["fare_amount"], "reason": "x"}]},
                    {"plantings": [{"op": "negative_value", "columns": ["payment_type"], "reason": "x"}]},
                    {"plantings": [{"op": "negative_value", "columns": ["tpep_pickup_datetime"], "reason": "x"}]},
                    {"plantings": [{"op": "negative_value", "columns": ["fare_amount"], "reason": ""}]},
                    {"plantings": [{"op": "missing_value", "columns": ["fare_amount"], "reason": "x"}] * 2},
                    {"plantings": [{"op": "missing_value", "columns": [c], "reason": "x"} for c in COLS] * 5},
                    "not a plan"):
            self.assertTrue(extras().check_extras(bad, k), bad)

    def test_submit_plan_uses_the_extras_check_for_an_extras_session(self):
        e = Env()
        d = e.d / "x"
        d.mkdir()
        cfg = run.tool_config("planner", d, e.clean, "none.json", 0, plan_kind="extras")
        self.assertEqual(cfg["plan_kind"], "extras")
        r = Tools(cfg).call("submit_plan", {"plan": EXTRAS})
        self.assertEqual(r["result"], {"accepted": True, "reasons": []})


class TestProposingExtras(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.root = self.e.d / "data-heldout"
        self.manifests = {"yellow-2026-10": fake_set(self.root, "yellow-2026-10", dt_table(seed=5)),
                          "yellow-2025-02": fake_set(self.root, "yellow-2025-02", dt_table(seed=3)),
                          "green-2026-10": fake_set(self.root, "green-2026-10", green_table())}
        self.e.decide("approve", "ok", sha(self.e.run / "round1" / "checks.py")[:8])
        self.a = self.e.approved / self.e.state["run_id"] / "approval.json"

    def propose(self, name, plan=EXTRAS, approval=None):
        self.session = submitting(plan)
        return extras().propose(approval or self.a, name, session_fn=self.session, heldout_root=self.root,
                                manifests=self.manifests, runs_dir=self.e.d / "runs-extras", out=lambda *a, **k: None,
                                **self.e.kw())

    def test_extras_are_planted_into_the_frozen_clean_sample_in_a_new_folder_and_scored_with_the_approved_checks(self):
        before = {f: sha(f) for f in (self.root / "yellow-2025-02").rglob("*") if f.is_file()}
        res = self.propose("yellow-2025-02")
        self.assertEqual(res["label"], "chosen by Claude")
        self.assertEqual(res["total"], 3)
        self.assertEqual(res["checks_sha256"], sha(self.a.parent / "checks.py"))
        key = json.loads((Path(res["planted"]) / "answer_key.json").read_text())
        self.assertEqual(key["seed"], extras().SEED)
        self.assertEqual(key["plan_sha256"], res["plan_sha256"])
        self.assertNotIn(str(self.root), res["planted"])                     # not inside the frozen folder
        self.assertEqual(before, {f: sha(f) for f in (self.root / "yellow-2025-02").rglob("*") if f.is_file()})
        saved = json.loads((self.a.parent / "extras-yellow-2025-02.json").read_text())
        self.assertEqual(saved["caught"], res["caught"])

    def test_the_planner_sees_only_the_development_sample_never_the_held_out_one(self):
        self.propose("yellow-2026-10")
        self.assertEqual(Path(self.session.dev_clean).resolve(), self.e.clean.resolve())
        for leak in (str(self.root), "answer_key", "heldout", "held-out sample's", "checks.py"):
            self.assertNotIn(leak, self.session.prompt)
        self.assertIn("out_of_range", self.session.prompt)

    def test_one_planner_call_per_table(self):
        self.propose("yellow-2026-10")
        with self.assertRaises(extras().Refused) as r:
            self.propose("yellow-2026-10")
        self.assertIn("once", str(r.exception))

    def test_a_refused_plan_is_recorded_and_the_table_has_no_extras(self):
        res = self.propose("yellow-2026-10", plan={"plantings": [{"op": "invalid_category", "columns": ["x"],
                                                                  "reason": "x"}]})
        self.assertEqual(res["extras"], "none: the plan check refused the plan")
        self.assertTrue(res["reasons"])
        self.assertNotIn("planted", res)
        self.assertTrue((self.a.parent / "extras-yellow-2026-10.json").exists())

    def test_only_with_an_approval_that_still_counts(self):
        rec = self.e.decide("refuse", "no", "n")
        f = self.e.d / "refusal.json"
        f.write_text(json.dumps(rec))
        with self.assertRaises(extras().Refused):
            self.propose("yellow-2026-10", approval=f)
        c = self.a.parent / "checks.py"
        c.write_text(c.read_text() + " ")
        with self.assertRaises(extras().Refused):
            self.propose("yellow-2026-10")

    def test_checks_approved_for_another_table_get_no_extras(self):
        with self.assertRaises(extras().Refused) as r:
            self.propose("green-2026-10")
        self.assertIn("another table", str(r.exception))

    def test_a_changed_frozen_set_gets_no_extras(self):
        k = self.root / "yellow-2026-10" / "planted" / "answer_key.json"
        k.write_text(k.read_text() + " ")
        with self.assertRaises(extras().Refused):
            self.propose("yellow-2026-10")

    def test_a_tool_error_in_the_planners_session_is_a_harness_error_and_nothing_is_planted(self):
        def broken(run_dir, role, prompt, rnd, dev_clean, docs_index, s, ablation, state):
            Tools(run.tool_config(role, run_dir, self.e.d / "missing.parquet", docs_index, rnd)).call(
                "profile_column", {"name": "fare_amount"})
            return "x", False
        res = extras().propose(self.a, "yellow-2026-10", session_fn=broken, heldout_root=self.root,
                               manifests=self.manifests, runs_dir=self.e.d / "runs-extras", out=lambda *a, **k: None,
                               **self.e.kw())
        self.assertTrue(res["extras"].startswith("none: a harness error"), res["extras"])
        self.assertNotIn("planted", res)


if __name__ == "__main__":
    unittest.main()
