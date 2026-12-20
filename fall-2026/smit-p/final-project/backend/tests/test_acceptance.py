"""Acceptance tests for docs/CONTRACT.md.

Drafted by Claude 2026-12-07, written BEFORE implementation. They must fail until
backend/waypoint/* exists. Approval status lives in docs/CONTRACT.md.
Fixtures are SYNTHETIC (fixtures/boston-lax/).
"""
import copy
import json
import unittest
from pathlib import Path

FIX = Path(__file__).resolve().parents[2] / "fixtures" / "boston-lax"


def load(name):
    return json.loads((FIX / name).read_text())


def codes(issues, level=None):
    return sorted(i["code"] for i in issues if level is None or i["level"] == level)


class Base(unittest.TestCase):
    def setUp(self):
        self.trip = load("trip.json")
        self.orig = load("plan_original.json")
        self.relaxed = load("plan_day2_relaxed.json")


# --- Professor's acceptance check: only day 2 changes; budget + fixed constraints hold ---

class EditPrecision(Base):
    def test_relaxed_edit_changes_only_day_2(self):
        from waypoint.diff import diff_plans
        d = diff_plans(self.orig, self.relaxed)
        self.assertEqual(d["changed_days"], [2])
        self.assertEqual(sorted(d["days"][2]["removed"]), ["d2-a", "d2-m"])
        self.assertEqual(d["days"][2]["added"], ["d2-a2"])

    def test_relaxed_edit_passes_check(self):
        from waypoint.edit import check_edit
        self.assertEqual(codes(check_edit(self.orig, self.relaxed, 2, self.trip), "error"), [])

    def test_edit_that_touches_day_3_is_rejected(self):
        from waypoint.edit import check_edit
        bad = copy.deepcopy(self.relaxed)
        bad["days"][2]["blocks"][0]["start"] = "10:00"
        issues = check_edit(self.orig, bad, 2, self.trip)
        hit = [i for i in issues if i["code"] == "immutable_day_changed"]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0]["where"], 3)

    def test_edit_that_removes_fixed_show_is_rejected(self):
        from waypoint.edit import check_edit
        bad = copy.deepcopy(self.relaxed)
        bad["days"][1]["blocks"] = [b for b in bad["days"][1]["blocks"] if not b["fixed"]]
        self.assertIn("fixed_block_changed", codes(check_edit(self.orig, bad, 2, self.trip)))

    def test_edit_that_moves_fixed_show_is_rejected(self):
        from waypoint.edit import check_edit
        bad = copy.deepcopy(self.relaxed)
        bad["days"][1]["blocks"][-1]["start"] = "20:00"
        self.assertIn("fixed_block_changed", codes(check_edit(self.orig, bad, 2, self.trip)))

    def test_edit_that_changes_hotel_is_rejected(self):
        from waypoint.edit import check_edit
        bad = copy.deepcopy(self.relaxed)
        bad["lodging"]["nights"] = 2
        self.assertIn("shared_constraint_changed", codes(check_edit(self.orig, bad, 2, self.trip)))


# --- Budget arithmetic, units, scope ---

class Budget(Base):
    def test_original_total_is_exact_sum(self):
        from waypoint.budget import compute
        r = compute(self.orig, self.trip)
        # 312 flight + 3 x 180 hotel + 25+40 + 0+30+69+85 + 0+25 = 1126.00
        self.assertEqual(r["total"], 1126.00)
        self.assertEqual(r["currency"], "USD")
        self.assertFalse(r["incomplete"])
        self.assertAlmostEqual(sum(l["amount"] for l in r["lines"]), r["total"], places=2)
        self.assertEqual(r["scope"], self.trip["budget"]["scope"])

    def test_relaxed_total_and_still_within_budget(self):
        from waypoint.budget import compute
        r = compute(self.relaxed, self.trip)
        self.assertEqual(r["total"], 1072.00)
        self.assertLessEqual(r["total"], self.trip["budget"]["amount"])

    def test_over_budget_is_an_error(self):
        from waypoint.validator import validate
        trip = copy.deepcopy(self.trip)
        trip["budget"]["amount"] = 1000.00
        self.assertIn("over_budget", codes(validate(self.orig, trip), "error"))

    def test_currency_mismatch_is_an_error(self):
        from waypoint.validator import validate
        p = copy.deepcopy(self.orig)
        p["facts"]["f-hotel"]["currency"] = "EUR"
        self.assertIn("currency_mismatch", codes(validate(p, self.trip), "error"))


# --- Missing data stays visible; nothing invented ---

class MissingData(Base):
    def test_unavailable_price_is_listed_not_filled(self):
        from waypoint.budget import compute
        p = copy.deepcopy(self.orig)
        p["facts"]["f-studio-price"].update({"status": "unavailable", "amount": None})
        r = compute(p, self.trip)
        self.assertTrue(r["incomplete"])
        self.assertEqual(r["unpriced"], ["f-studio-price"])
        self.assertEqual(r["total"], 1126.00 - 69.00)  # known items only, never a guess

    def test_unavailable_price_is_a_warning(self):
        from waypoint.validator import validate
        p = copy.deepcopy(self.orig)
        p["facts"]["f-studio-price"].update({"status": "unavailable", "amount": None})
        self.assertIn("price_unavailable", codes(validate(p, self.trip), "warning"))


# --- Grounding and dated sources ---

class Grounding(Base):
    def test_original_plan_is_clean(self):
        from waypoint.validator import validate
        self.assertEqual(codes(validate(self.orig, self.trip), "error"), [])

    def test_cost_pointing_at_missing_fact_is_ungrounded(self):
        from waypoint.validator import validate
        p = copy.deepcopy(self.orig)
        p["days"][0]["blocks"][0]["cost_fact"] = "f-made-up"
        self.assertIn("ungrounded", codes(validate(p, self.trip), "error"))

    def test_fact_without_date_is_rejected(self):
        from waypoint.validator import validate
        p = copy.deepcopy(self.orig)
        del p["facts"]["f-show-hours"]["retrieved_on"]
        self.assertIn("undated_source", codes(validate(p, self.trip), "error"))


# --- Feasibility ---

class Feasibility(Base):
    def test_block_before_opening_is_rejected(self):
        from waypoint.validator import validate
        p = copy.deepcopy(self.orig)
        p["days"][0]["blocks"][0]["start"] = "08:00"  # museum opens 10:00
        self.assertIn("closed_at_time", codes(validate(p, self.trip), "error"))

    def test_overlapping_blocks_are_rejected(self):
        from waypoint.validator import validate
        p = copy.deepcopy(self.orig)
        p["days"][1]["blocks"][1]["start"] = "11:00"  # lunch overlaps hike ending 11:30
        self.assertIn("overlap", codes(validate(p, self.trip), "error"))


# --- Tool permission policy ---

class Policy(unittest.TestCase):
    def test_read_tools_allowed(self):
        from waypoint.policy import authorize
        for t in ["search_flights", "route_drive", "search_places", "place_hours",
                  "weather_forecast", "search_events", "search_guides"]:
            authorize(t)

    def test_book_pay_send_denied(self):
        from waypoint.policy import authorize, PermissionDenied
        for t in ["book_flight", "pay_hotel", "send_email", "delete_trip", ""]:
            with self.assertRaises(PermissionDenied):
                authorize(t)


# --- Human gate bound to what was seen ---

class Gate(Base):
    def proposal(self):
        from waypoint.diff import diff_plans
        return {"diff": diff_plans(self.orig, self.relaxed), "plan": self.relaxed}

    def test_approve_with_matching_hash(self):
        from waypoint.gate import open_gate, decide
        g = open_gate(self.proposal())
        self.assertEqual(len(g["sha256"]), 64)
        r = decide(g, "approve", g["sha256"], by="Smit Patel")
        self.assertEqual(r["status"], "approved")
        self.assertEqual(r["by"], "Smit Patel")

    def test_stale_view_is_not_approved(self):
        from waypoint.gate import open_gate, decide
        g = open_gate(self.proposal())
        self.assertEqual(decide(g, "approve", "0" * 64, by="Smit Patel")["status"], "stale_view")

    def test_hash_changes_when_proposal_changes(self):
        from waypoint.gate import open_gate
        p = self.proposal()
        a = open_gate(p)["sha256"]
        p["plan"]["days"][1]["blocks"][0]["start"] = "12:15"
        self.assertNotEqual(a, open_gate(p)["sha256"])

    def test_refuse_and_defer_and_bad_word(self):
        from waypoint.gate import open_gate, decide
        g = open_gate(self.proposal())
        self.assertEqual(decide(g, "refuse", g["sha256"], by="Smit Patel")["status"], "refused")
        self.assertEqual(decide(g, "defer", g["sha256"], by="Smit Patel")["status"], "deferred")
        with self.assertRaises(ValueError):
            decide(g, "looks good", g["sha256"], by="Smit Patel")


# --- Loop: budget and a stop condition that is not "the model said done" ---

class Loop(unittest.TestCase):
    def test_stops_on_step_budget(self):
        from waypoint.loop import run_loop
        r = run_loop(decide=lambda s: {"action": "tool", "tool": "search_places"},
                     act=lambda s, a: {"ok": True},
                     check=lambda s: [], max_steps=3)
        self.assertEqual(r["status"], "budget_exhausted")
        self.assertEqual(r["steps"], 3)

    def test_finish_with_errors_is_not_done(self):
        from waypoint.loop import run_loop
        r = run_loop(decide=lambda s: {"action": "finish"},
                     act=lambda s, a: None,
                     check=lambda s: [{"code": "over_budget", "level": "error", "where": None}],
                     max_steps=4)
        self.assertNotEqual(r["status"], "done")
        self.assertIn("rejected_finish", [t["status"] for t in r["trace"]])

    def test_finish_when_clean_is_done(self):
        from waypoint.loop import run_loop
        r = run_loop(decide=lambda s: {"action": "finish"},
                     act=lambda s, a: None, check=lambda s: [], max_steps=4)
        self.assertEqual(r["status"], "done")
        self.assertEqual(r["steps"], 1)


if __name__ == "__main__":
    unittest.main()
