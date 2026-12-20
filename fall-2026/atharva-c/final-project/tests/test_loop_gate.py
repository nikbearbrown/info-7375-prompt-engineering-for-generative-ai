"""Faults, the loop's exits and budget, held-out isolation, model-output parsing, and the export gate.

Written before sf/ existed. Each loop test runs in a temporary copy of the project folder,
so nothing is written into the real out/.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from sf import faults as F
from sf import gate as G
from sf import loop as L
from sf import proposers as P
from sf.db import Sandbox
from sf.policy import Policy

ROOT = Path(__file__).resolve().parent.parent

# A suite that should catch all 8 dev faults on the dev slice without firing on dev clean rows.
GOOD = [
    {"id": "fare_not_null", "type": "not_null", "column": "fare_amount"},
    {"id": "no_dup_rows", "type": "unique_rows"},
    {"id": "dropoff_after_pickup", "type": "expression", "expr": "tpep_dropoff_datetime >= tpep_pickup_datetime",
     "error_if": 5},
    {"id": "payment_type_codes", "type": "accepted_values", "column": "payment_type", "values": [0, 1, 2, 3, 4, 5, 6]},
    {"id": "pu_zone_range", "type": "range", "column": "PULocationID", "min": 1, "max": 265},
    {"id": "pickup_not_future", "type": "range", "column": "tpep_pickup_datetime", "max": "2024-02-01 00:00:00"},
    {"id": "distance_nonneg", "type": "range", "column": "trip_distance", "min": 0},
    {"id": "fare_plausible", "type": "range", "column": "fare_amount", "max": 5000},
]


def make_root() -> Path:
    tmp = Path(tempfile.mkdtemp())
    for d in ("data", "faults"):
        shutil.copytree(ROOT / d, tmp / d)
    for f in ("budget.json", "owners.json"):
        shutil.copy(ROOT / f, tmp / f)
    return tmp


class Scripted:
    """A proposer that returns fixed lists, one per iteration, and remembers what it was shown."""
    name = "scripted"

    def __init__(self, batches):
        self.batches, self.seen = list(batches), []

    def propose(self, context):
        self.seen.append(json.loads(json.dumps(context, default=str)))
        return self.batches.pop(0) if self.batches else []


def budget(**kw):
    b = json.loads((ROOT / "budget.json").read_text())
    b.update(kw)
    return b


class Faults(unittest.TestCase):
    def test_loop_never_sees_heldout_faults(self):
        dev = F.catalogue(Policy(ROOT, role="loop"))
        self.assertEqual({f["split"] for f in dev}, {"dev"})
        self.assertEqual(len(dev), 8)
        self.assertEqual(len(F.catalogue(Policy(ROOT, role="evaluate"))), 16)

    def test_apply_is_deterministic_and_changes_the_stated_rows(self):
        cat = {f["id"]: f for f in F.catalogue(Policy(ROOT, role="evaluate"))}
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, Policy(ROOT, role="evaluate"))
        n = sb.row_count("dev")
        F.apply(sb, "dev", "a", cat["D04"])
        F.apply(sb, "dev", "b", cat["D04"])
        self.assertEqual(sb.table_digest("a"), sb.table_digest("b"))
        self.assertEqual(sb.diff_rows("dev", "a"), 30)
        F.apply(sb, "dev", "dup", cat["D02"])
        self.assertEqual(sb.row_count("dup"), n + 40)
        F.apply(sb, "dev", "loss", cat["H07"])
        self.assertEqual(sb.row_count("loss"), n - int(n * 0.4))


class LoopExits(unittest.TestCase):
    def test_complete_when_every_dev_fault_is_caught(self):
        # this test is about pruning, so it fixes keep_redundant instead of reading the live budget.json
        r = L.run(make_root(), Scripted([GOOD]), budget(keep_redundant=False), run_id="t-complete")
        self.assertEqual(r["exit"], "complete", r.get("reason"))
        self.assertEqual(r["uncaught"], [])
        # D06 (future pickup) is already caught by dropoff_after_pickup, so the range test adds nothing
        self.assertEqual(len(r["suite"]), 7)
        self.assertIn(("pickup_not_future", "redundant"), [(x["id"], x["why"]) for x in r["rejected"]])

    def test_empty_proposals_end_in_plateau_not_complete(self):
        # the proposer "says it is done" by proposing nothing; dev faults are still uncaught
        r = L.run(make_root(), Scripted([]), budget(plateau_iterations=2), run_id="t-plateau")
        self.assertEqual(r["exit"], "plateau")
        self.assertEqual(r["iterations"], 2)
        self.assertEqual(len(r["uncaught"]), 8)

    def test_budget_stops_the_loop(self):
        batches = [[{"id": f"rc{i}", "type": "row_count", "min": 1}] for i in range(20)]
        r = L.run(make_root(), Scripted(batches), budget(max_iterations=3, plateau_iterations=99,
                                                         keep_redundant=True), run_id="t-budget")
        self.assertEqual(r["exit"], "budget-exhausted")
        self.assertEqual(r["iterations"], 3)

    def test_noisy_test_is_rejected_and_logged(self):
        noisy = {"id": "fare_positive", "type": "range", "column": "fare_amount", "min": 0}   # real negative fares exist
        r = L.run(make_root(), Scripted([GOOD + [noisy]]), budget(), run_id="t-noisy")
        self.assertNotIn("fare_positive", [t["id"] for t in r["suite"]])
        self.assertIn("fare_positive", [x["id"] for x in r["rejected"] if x["why"] == "noisy"])

    def test_invalid_specs_are_rejected_and_too_many_end_in_error(self):
        bad = [{"id": f"x{i}", "type": "expression", "expr": "1=1; drop table t"} for i in range(12)]
        r = L.run(make_root(), Scripted([bad]), budget(max_invalid=10), run_id="t-invalid")
        self.assertEqual(r["exit"], "error")
        self.assertEqual(r["suite"], [])

    def test_pause_file_stops_before_any_iteration(self):
        root = make_root()
        (root / "PAUSE").write_text("")
        r = L.run(root, Scripted([GOOD]), budget(), run_id="t-pause")
        self.assertEqual(r["exit"], "paused")
        self.assertEqual(r["iterations"], 0)

    def test_proposer_context_never_contains_heldout(self):
        s = Scripted([GOOD[:3], []])
        L.run(make_root(), s, budget(plateau_iterations=1), run_id="t-iso")
        blob = json.dumps(s.seen)
        for fid in ("H01", "H02", "H03", "H04", "H05", "H06", "H07", "H08", "heldout"):
            self.assertNotIn(fid, blob)

    def test_run_writes_trace_state_and_proposal_inputs(self):
        root = make_root()
        L.run(root, Scripted([GOOD]), budget(), run_id="t-files")
        run = root / "out" / "t-files"
        for f in ("trace.jsonl", "state.json", "report.json"):
            self.assertTrue((run / f).exists(), f)
        events = [json.loads(l)["event"] for l in (run / "trace.jsonl").read_text().splitlines()]
        for e in ("start", "observe", "decide", "act", "record", "exit"):
            self.assertIn(e, events)


class ModelOutput(unittest.TestCase):
    def test_parses_fenced_json(self):
        t = P.parse_model_output('Here you go:\n```json\n{"tests": [{"id": "a", "type": "unique_rows"}]}\n```')
        self.assertEqual(t, [{"id": "a", "type": "unique_rows"}])

    def test_garbage_raises(self):
        for bad in ("no json here", '{"tests": "not a list"}', "```json\n{broken\n```"):
            with self.assertRaises(P.ModelOutputError):
                P.parse_model_output(bad)


class ExportGate(unittest.TestCase):
    def setUp(self):
        self.prop = {"run_id": "r1", "created_at": "2026-12-13T10:00:00Z", "data_sha": "d" * 64,
                     "catalogue_dev_sha": "c" * 64, "suite": GOOD[:2],
                     "scorecard": {"fare_not_null": {"clean": 0, "D01": 50}, "no_dup_rows": {"clean": 0, "D02": 40}}}
        self.fp = G.fingerprint(self.prop)
        self.appr = {"fingerprint": self.fp, "approver": "atharva", "decision": "approve", "simulated": False,
                     "reviewed": ["fare_not_null", "no_dup_rows"], "at": "2026-12-13T11:00:00Z"}
        self.owners = {"approvers": ["atharva"]}

    def codes(self, approvals=None, prop=None, now="2026-12-13T12:00:00Z", rescored=None, paused=False):
        prop = prop or self.prop
        res = G.export_checks(prop, self.fp, [self.appr] if approvals is None else approvals, self.owners, now,
                              rescored if rescored is not None else prop["scorecard"], paused)
        return {p["code"] for p in res}

    def test_fingerprint_is_canonical(self):
        shuffled = json.loads(json.dumps(self.prop))
        shuffled["scorecard"] = dict(reversed(list(shuffled["scorecard"].items())))
        self.assertEqual(G.fingerprint(shuffled), self.fp)
        changed = json.loads(json.dumps(self.prop))
        changed["suite"][0]["error_if"] = 3
        self.assertNotEqual(G.fingerprint(changed), self.fp)

    def test_good_approval_passes(self):
        self.assertEqual(self.codes(), set())

    def test_each_check_fails_on_its_own(self):
        self.assertIn("E1", self.codes(approvals=[]))
        self.assertIn("E1", self.codes(approvals=[dict(self.appr, simulated=True)]))
        self.assertIn("E1", self.codes(approvals=[dict(self.appr, approver="mallory")]))
        self.assertIn("E1", self.codes(approvals=[dict(self.appr, decision="defer")]))
        edited = json.loads(json.dumps(self.prop))
        edited["suite"][0]["error_if"] = 99                     # edited after approval
        self.assertIn("E2", self.codes(prop=edited))
        self.assertIn("E3", self.codes(rescored={"fare_not_null": {"clean": 0, "D01": 49},
                                                 "no_dup_rows": {"clean": 0, "D02": 40}}))
        self.assertIn("E4", self.codes(approvals=[dict(self.appr, reviewed=["fare_not_null"])]))
        self.assertIn("E5", self.codes(now="2026-12-21T11:00:00Z"))
        self.assertIn("E6", self.codes(paused=True))


if __name__ == "__main__":
    unittest.main()
