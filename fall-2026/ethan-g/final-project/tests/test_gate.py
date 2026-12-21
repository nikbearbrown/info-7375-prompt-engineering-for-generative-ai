"""The human gate (CONTRACT.md section 14, and the gate items of section 15). Written before datasentry/gate.py.

What Ethan sees, what he can answer, what the decision is bound to, when an approval stops counting, and that only a
person in his own terminal can decide.
"""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import exam, gate, replay, run  # noqa: E402
from test_exam import TestScorer, full_plan, table  # noqa: E402
from test_replay import make_recorded  # noqa: E402

NO_FARE_RULE = TestScorer.CHECKS.replace('"fare_amount": pa.Column(float, pa.Check.ge(0), nullable=False)',
                                         '"fare_amount": pa.Column(float, nullable=False)')


def na_fare_plan():
    """The premortem's reading: negative fares are 'not applicable'."""
    p = full_plan()
    p["plantings"] = [x for x in p["plantings"] if not (x["op"] == "negative_value" and x["columns"] == ["fare_amount"])]
    p["not_applicable"] = [{"op": "negative_value", "columns": ["fare_amount"], "reason": "refunds are real fares"}]
    return p


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Env:
    """A finished run that met the pass line, with its own held-out set, contract copy and approved/ folder."""

    def __init__(self, plan=None, checks=TestScorer.CHECKS, version=None, no_categories=False):
        self.d = Path(tempfile.mkdtemp())
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        self.clean = self.d / "clean.parquet"
        df.to_parquet(self.clean, index=False)
        self.held = self.d / "heldout"
        self.held.mkdir()
        df.to_parquet(self.held / "clean.parquet", index=False)
        exam.plant(df, full_plan(), 1026, self.held / "planted")
        self.manifest = {str(f.relative_to(self.held)): sha(f) for f in sorted(self.held.rglob("*")) if f.is_file()}
        rec = make_recorded(self.d / "recorded", plan or full_plan(), checks)
        recorded = {"dev_clean_sha256": sha(self.clean), "docs_index": None, "max_writer_rounds": 3, "ablation": False}
        if version:                                       # a recording without a version is a version 1 run
            recorded["version"] = version
        if no_categories:
            recorded["no_categories"] = True
        (rec / "state.json").write_text(json.dumps(recorded))
        self.state = replay.replay(rec, dev_clean=self.clean, runs_dir=self.d / "runs", heldout_dir=self.held)
        self.run = self.d / "runs" / self.state["run_id"]
        self.contract = self.d / "CONTRACT.md"
        shutil.copyfile(ROOT / "CONTRACT.md", self.contract)
        self.approved = self.d / "approved"

    def kw(self, **over):
        k = dict(dev_clean=self.clean, heldout_dir=self.held, manifest=self.manifest, contract=self.contract,
                 approved_dir=self.approved)
        k.update(over)
        return k

    def answers(self, *a):
        it = iter(a)
        return lambda prompt="": next(it)

    def decide(self, *answers, **over):
        return gate.open_gate(self.run, ask=self.answers(*answers), is_tty=True, env={}, out=lambda *a, **k: None,
                              **self.kw(**over))

    def log(self):
        f = self.approved / "gate-log.jsonl"
        return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


class TestOnlyAPersonInTheirOwnTerminal(unittest.TestCase):
    def test_no_terminal_means_no_gate_and_no_record(self):
        e = Env()
        with self.assertRaises(gate.GateRefused) as r:
            gate.open_gate(e.run, ask=e.answers("approve"), is_tty=False, env={}, out=lambda *a, **k: None, **e.kw())
        self.assertIn("your own terminal", str(r.exception))
        self.assertEqual(e.log(), [])

    def test_a_claude_code_session_cannot_open_the_gate(self):
        e = Env()
        with self.assertRaises(gate.GateRefused):
            gate.open_gate(e.run, ask=e.answers("approve"), is_tty=True, env={"CLAUDECODE": "1"},
                           out=lambda *a, **k: None, **e.kw())
        self.assertEqual(e.log(), [])

    def test_the_command_line_refuses_when_not_run_in_a_terminal(self):
        import subprocess
        e = Env()
        p = subprocess.run([sys.executable, "-m", "datasentry.gate", str(e.run)], cwd=ROOT, capture_output=True,
                           text=True, input="approve\n")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("refused", p.stdout + p.stderr)


class TestWhatCanBeDecided(unittest.TestCase):
    def test_a_run_that_did_not_meet_the_pass_line_has_nothing_to_approve(self):
        e = Env()
        st = json.loads((e.run / "state.json").read_text())
        st["stop_reason"] = "budget: 3 writer rounds used, pass line not met"
        (e.run / "state.json").write_text(json.dumps(st))
        with self.assertRaises(gate.GateRefused) as r:
            e.decide("approve")
        self.assertIn("pass line", str(r.exception))

    def test_approve_binds_everything_and_copies_the_exact_checks(self):
        e = Env()
        cs = sha(e.run / "round1" / "checks.py")
        rec = e.decide("approve", "all five caught on October; rules read sensibly", cs[:8])
        self.assertEqual(rec["decision"], "approve")
        b = rec["bound_to"]
        self.assertEqual(b["checks_sha256"], cs)
        self.assertEqual(b["plan_sha256"], exam.plan_sha256(full_plan()))
        self.assertEqual(b["run_id"], e.state["run_id"])
        self.assertEqual(b["models"], run.MODEL)
        self.assertEqual(b["contract_sha256"], sha(e.contract))
        self.assertEqual(len(b["scorer_commit"]), 40)
        self.assertEqual(b["data"]["dev_clean"], sha(e.clean))
        self.assertIn("answer_key.json", " ".join(b["data"]["dev_planted_25"]))
        self.assertEqual(b["data"]["yellow_october"], e.manifest)
        self.assertEqual(sha(e.approved / e.state["run_id"] / "checks.py"), cs)
        self.assertEqual(e.log()[-1]["decision"], "approve")

    def test_the_decision_is_bound_to_the_view_that_was_shown(self):
        e = Env()
        rec = e.decide("defer", "want to read the October misses again", "n")
        view = ROOT / rec["view_file"] if not Path(rec["view_file"]).is_absolute() else Path(rec["view_file"])
        self.assertEqual(sha(view), rec["view_sha256"])

    def test_refuse_records_whether_october_influenced_it_and_copies_nothing(self):
        e = Env()
        rec = e.decide("refuse", "negative fares were waved through", "y")
        self.assertEqual(rec["decision"], "refuse")
        self.assertTrue(rec["yellow_october_influenced"])
        self.assertFalse((e.approved / e.state["run_id"]).exists())

    def test_an_empty_reason_is_asked_again_and_three_empty_answers_record_nothing(self):
        e = Env()
        with self.assertRaises(gate.GateRefused):
            e.decide("approve", "", " ", "")
        self.assertEqual(e.log(), [])

    def test_a_wrong_hash_confirmation_records_no_approval(self):
        e = Env()
        with self.assertRaises(gate.GateRefused):
            e.decide("approve", "fine", "00000000")
        self.assertEqual(e.log(), [])

    def test_an_unknown_decision_word_records_nothing(self):
        e = Env()
        with self.assertRaises(gate.GateRefused):
            e.decide("ship it", "x", "y")
        self.assertEqual(e.log(), [])


class TestTheGateRefusesToOpenOnChangedInputs(unittest.TestCase):
    def test_a_changed_frozen_october_file(self):
        e = Env()
        m = dict(e.manifest, **{"clean.parquet": "0" * 64})
        with self.assertRaises(gate.GateRefused) as r:
            e.decide("approve", **{"manifest": m})
        self.assertIn("yellow October", str(r.exception))

    def test_a_contract_changed_since_the_run(self):
        e = Env()
        e.contract.write_text(e.contract.read_text() + "\none more line\n")
        with self.assertRaises(gate.GateRefused) as r:
            e.decide("approve")
        self.assertIn("contract", str(r.exception))

    def test_checks_edited_after_the_round_was_frozen(self):
        e = Env()
        f = e.run / "round1" / "checks.py"
        f.write_text(f.read_text() + "\n")
        with self.assertRaises(gate.GateRefused) as r:
            e.decide("approve")
        self.assertIn("checks", str(r.exception))


class TestWhenAnApprovalStopsCounting(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.rec = self.e.decide("approve", "ok", sha(self.e.run / "round1" / "checks.py")[:8])

    def verify(self, **over):
        return gate.verify(self.rec, **self.e.kw(**over))

    def test_an_unchanged_approval_still_counts(self):
        self.assertEqual(self.verify(), [])

    def test_one_edited_character_in_the_approved_checks(self):
        f = self.e.approved / self.e.state["run_id"] / "checks.py"
        f.write_text(f.read_text().replace("ge(0)", "ge(1)", 1))
        self.assertTrue(any("checks" in c for c in self.verify()))

    def test_a_changed_contract(self):
        self.e.contract.write_text("changed")
        self.assertTrue(any("contract" in c for c in self.verify()))

    def test_changed_development_data(self):
        table(seed=2).astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"}) \
            .to_parquet(self.e.clean, index=False)
        self.assertTrue(any("dev_clean" in c for c in self.verify()))

    def test_a_changed_october_file(self):
        f = self.e.held / "planted" / "answer_key.json"
        f.write_text(f.read_text() + " ")
        self.assertTrue(any("yellow_october" in c for c in self.verify()))

    def test_a_different_scorer_commit(self):
        rec = json.loads(json.dumps(self.rec))
        rec["bound_to"]["scorer_commit"] = "0" * 40
        self.assertTrue(any("scorer" in c for c in gate.verify(rec, **self.e.kw())))


class TestWhatIsShown(unittest.TestCase):
    def test_the_view_has_every_part_of_section_14_and_nothing_from_february_or_green(self):
        e = Env(plan=na_fare_plan())
        text = gate.view(e.run, **{k: v for k, v in e.kw().items() if k != "manifest"})
        for part in ("Scorecard", "yellow October", "The checks", "Sources and untraced thresholds", "The defect plan",
                     "Agreement report", "Dropped or loosened rules"):
            self.assertIn(part, text)
        self.assertLess(text.index("Not applicable"), text.index("Planted"))
        self.assertIn("refunds are real fares", text)
        self.assertNotIn("2025-02", text)
        self.assertNotIn("green", text.lower())

    def test_the_diff_is_against_the_last_approved_checks(self):
        e = Env()
        e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        e2 = Env(checks=NO_FARE_RULE)
        text = gate.view(e2.run, **{k: v for k, v in e2.kw(approved_dir=e.approved).items() if k != "manifest"})
        self.assertIn("-        \"fare_amount\": pa.Column(float, pa.Check.ge(0), nullable=False)", text)


class TestTheAgreementReport(unittest.TestCase):
    def test_both_saying_not_a_defect_plus_a_frozen_miss_on_that_column_is_a_warning(self):
        e = Env(plan=na_fare_plan(), checks=NO_FARE_RULE)
        a = gate.agreement(e.run, e.clean)
        u = [x for x in a["units"] if x["op"] == "negative_value" and x["columns"] == ["fare_amount"]][0]
        self.assertEqual((u["planner"], u["writer"], u["agree"]), ("not a defect", "allows it", True))
        self.assertIn("fare_amount", [w["column"] for w in a["warnings"]])

    def test_the_writer_catching_what_the_planner_called_not_applicable_is_a_disagreement_not_a_warning(self):
        e = Env(plan=na_fare_plan())
        a = gate.agreement(e.run, e.clean)
        u = [x for x in a["units"] if x["op"] == "negative_value" and x["columns"] == ["fare_amount"]][0]
        self.assertEqual((u["planner"], u["writer"], u["agree"]), ("not a defect", "flags it", False))
        self.assertEqual(a["warnings"], [])

    def test_planted_units_use_the_harness_score_and_probes_are_kept_apart_from_the_exam(self):
        e = Env()
        a = gate.agreement(e.run, e.clean)
        planted = [x for x in a["units"] if x["planner"] == "a defect"]
        self.assertTrue(planted and all(x["writer"] == "flags it" and x["agree"] for x in planted))
        self.assertFalse(any(p.name.startswith("probe") for p in (e.run / "exam").iterdir()))


class TestDroppedOrLoosenedRules(unittest.TestCase):
    def rounds(self, *codes, replies=()):
        d = Path(tempfile.mkdtemp())
        for i, c in enumerate(codes, 1):
            (d / f"round{i}").mkdir()
            (d / f"round{i}" / "checks.py").write_text(c)
        for i, r in replies:
            (d / f"writer-round{i}-stream.jsonl").write_text(json.dumps({"type": "result", "result": r}) + "\n")
        return d

    def code(self, fare):
        return ("import pandera.pandas as pa\nschema = pa.DataFrameSchema({\n"
                f'    "fare_amount": pa.Column(float, {fare}),\n'
                '    "passenger_count": pa.Column(int, pa.Check.le(6)),\n})\n')

    def test_a_rule_removed_in_a_later_round_is_dropped_with_the_writers_reason(self):
        d = self.rounds(self.code("pa.Check.ge(0), nullable=False"), self.code("nullable=False"),
                        replies=[(2, "Removed the fare floor because 20 good rows have negative fares.")])
        ch = gate.rule_changes(d)
        self.assertEqual([(c["round"], c["rule"], c["change"]) for c in ch], [(2, "fare_amount: ge", "dropped")])
        self.assertIn("20 good rows", ch[0]["reason"])

    def test_a_lower_floor_a_higher_ceiling_a_wider_range_and_allowing_nulls_are_loosened(self):
        for before, after in (("pa.Check.ge(0)", "pa.Check.ge(-10)"), ("pa.Check.le(100)", "pa.Check.le(500)"),
                              ("pa.Check.in_range(0, 100)", "pa.Check.in_range(-5, 100)"),
                              ("pa.Check.isin([1, 2])", "pa.Check.isin([1, 2, 3])"),
                              ("nullable=False", "nullable=True")):
            ch = gate.rule_changes(self.rounds(self.code(before), self.code(after)))
            self.assertEqual([c["change"] for c in ch], ["loosened"], (before, after))

    def test_a_tighter_rule_is_not_reported_and_an_unclear_change_is_shown_as_changed(self):
        self.assertEqual(gate.rule_changes(self.rounds(self.code("pa.Check.ge(0)"), self.code("pa.Check.ge(1)"))), [])
        ch = gate.rule_changes(self.rounds(self.code("pa.Check.str_matches('a')"), self.code("pa.Check.str_matches('b')")))
        self.assertEqual([c["change"] for c in ch], ["changed"])

    def test_one_round_has_nothing_to_compare(self):
        self.assertEqual(gate.rule_changes(self.rounds(self.code("pa.Check.ge(0)"))), [])


if __name__ == "__main__":
    unittest.main()
