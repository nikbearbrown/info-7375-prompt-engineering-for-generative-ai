"""Final-project tests, written 2026-12-19 BEFORE finalagent/ existed (first run fails:
evidence/logs/02-final-tests-before-code.txt).

Each test names the line it holds the code to:
  PLAN  = packet/plan.md draft 2 + revisions (commit 3f3b68b5)
  GATES = packet/gates.md Q1-Q5 (commit 3f3b68b5)
Names are SYNTHETIC (tests/fixtures/sponsor-synthetic.csv) or development names. No holdout name (H1-H5) and no D-case
name appears here: those are kept for the evaluation runs only. No network.

GATES Q5 lines 1-3 (clearance refused, no pay deferred, F-1/CPT/sponsorship escalated) are already held by the JS5 tests
tests/test_gate.py::test_clearance_is_refused, ::test_no_pay_is_deferred, ::test_sponsorship_language_is_escalated_to_ogs.
"""
import copy
import inspect
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from jsagent4 import collect
from jsagent5 import gate

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures" / "sponsor-synthetic.csv"
NOW = datetime(2026, 12, 19, 18, 0, tzinfo=timezone.utc)
PAY = "Pay: $120,000 - $150,000."


def tool(**kw):
    from finalagent import sponsor_tool
    return sponsor_tool.SponsorTool(csv_path=FIX, alias_path=None, **kw)


# ── permission policy (PLAN 1: "the tool only reads"; brief: permission policy enforced in code) ─────────────────

class Policy(unittest.TestCase):
    def test_check_sponsor_may_read_its_dataset(self):
        from finalagent import policy
        policy.require("check_sponsor", "read", policy.SPONSOR_CSV)

    def test_check_sponsor_may_not_read_other_files(self):
        from finalagent import policy
        with self.assertRaises(policy.PermissionDenied):
            policy.require("check_sponsor", "read", Path("approvals/approvals.jsonl"))

    def test_check_sponsor_may_not_write_or_send(self):
        from finalagent import policy
        for action in ("write", "send"):
            with self.assertRaises(policy.PermissionDenied):
                policy.require("check_sponsor", action, policy.SPONSOR_CSV)

    def test_unknown_tool_is_denied(self):
        from finalagent import policy
        with self.assertRaises(policy.PermissionDenied):
            policy.require("apply_to_job", "send", "https://example.com")

    def test_no_tool_may_send(self):
        from finalagent import policy
        self.assertFalse([t for t, p in policy.TOOLS.items() if p["send"]])

    def test_tool_refuses_a_dataset_path_outside_policy(self):
        from finalagent import policy, sponsor_tool
        with self.assertRaises(policy.PermissionDenied):
            sponsor_tool.SponsorTool(csv_path=Path("approvals/approvals.jsonl"), alias_path=None, enforce=True)


class RequestBudget(unittest.TestCase):  # PLAN 3: 3 board requests, a fourth is refused
    def test_fourth_board_request_is_refused(self):
        b = collect.Budget(len(collect.BOARDS))
        for i in range(3):
            b.spend(f"board {i}")
        with self.assertRaises(collect.BudgetExceeded):
            b.spend("board 4")


# ── check_sponsor results (PLAN 1, 5, 6; GATES Q4, Q5 line 5) ─────────────────────────────────────────────────────

class Results(unittest.TestCase):
    def test_exact_single_row_is_record_found_with_entity_and_line(self):
        r = tool().check("Zephyrline Software")
        self.assertEqual(r["result"], "record found")
        self.assertEqual(r["legal_entity"], "ZEPHYRLINE SOFTWARE INC")
        self.assertEqual(r["csv_line"], 2)

    def test_first_word_candidates_need_a_person(self):
        r = tool().check("QuickPay")
        self.assertEqual(r["result"], "needs a person")
        self.assertIsNone(r["legal_entity"])
        self.assertEqual({c["company_name"] for c in r["candidates"]}, {"QUICKPAY HOLDINGS LLC", "QUICKPAY SERVICES INC"})

    def test_no_row_is_unknown_never_does_not_sponsor(self):
        r = tool().check("Halcyon Robotics")
        self.assertEqual(r["result"], "unknown")
        self.assertIn("not evidence", r["note"].lower())

    def test_row_without_approvals_is_unknown_with_its_line(self):
        r = tool().check("Emberly Labs")
        self.assertEqual(r["result"], "unknown")
        self.assertEqual(r["csv_line"], 5)

    def test_results_are_only_the_three_words(self):
        t = tool()
        for name in ("Zephyrline Software", "QuickPay", "Halcyon Robotics", "Emberly Labs"):
            self.assertIn(t.check(name)["result"], ("record found", "unknown", "needs a person"))

    def test_empty_employer_is_not_looked_up(self):
        from finalagent import sponsor_tool
        with self.assertRaises(sponsor_tool.NoEmployer):
            tool().check("  ")


class Validation(unittest.TestCase):  # PLAN 6: record found must name one entity and a line; else it does not pass
    def test_record_found_without_line_is_rejected(self):
        from finalagent import sponsor_tool
        with self.assertRaises(sponsor_tool.SponsorResultError):
            sponsor_tool.validate({"result": "record found", "legal_entity": "X INC", "csv_line": None})

    def test_unexpected_result_word_is_rejected(self):
        from finalagent import sponsor_tool
        with self.assertRaises(sponsor_tool.SponsorResultError):
            sponsor_tool.validate({"result": "probably sponsors", "legal_entity": None, "csv_line": None})

    def test_needs_a_person_with_an_entity_is_rejected(self):
        from finalagent import sponsor_tool
        with self.assertRaises(sponsor_tool.SponsorResultError):
            sponsor_tool.validate({"result": "needs a person", "legal_entity": "QUICKPAY HOLDINGS LLC", "csv_line": 3})


class OncePerEmployerAndBudget(unittest.TestCase):  # PLAN 1 + 3: each distinct employer once; 25 per run
    def test_each_distinct_employer_is_checked_once(self):
        t = tool()
        res = t.check_all(["Zephyrline Software", "QuickPay", "Zephyrline Software", "zephyrline software"])
        self.assertEqual(t.lookups, 2)
        self.assertEqual(set(res), {"Zephyrline Software", "QuickPay"})

    def test_budget_25_marks_the_rest_not_checked(self):
        t = tool()
        names = [f"Synthetic Employer {i:02d}" for i in range(26)]
        res = t.check_all(names)
        self.assertEqual(t.lookups, 25)
        self.assertEqual(res["Synthetic Employer 25"]["result"], "not checked (budget)")
        self.assertIsNone(res["Synthetic Employer 25"]["legal_entity"])

    def test_default_budget_is_25(self):
        from finalagent import sponsor_tool
        self.assertEqual(sponsor_tool.LOOKUP_BUDGET, 25)


class SafeguardSwitch(unittest.TestCase):  # pre-mortem: a test-only switch for the November ambiguity safeguard
    def test_safeguard_off_turns_candidates_into_a_wrong_auto_match(self):
        r = tool(safeguard=False).check("QuickPay")
        self.assertEqual(r["result"], "record found")
        self.assertTrue(r["safeguard_off"])

    def test_the_cli_has_no_way_to_switch_it_off(self):
        import run
        self.assertNotIn("safeguard", inspect.getsource(run))


# ── proposal and gate (PLAN 5, 6; GATES Q2, Q3, Q4) ───────────────────────────────────────────────────────────────

def item(i, board="stripe", rank=5):
    return {"id": f"{board}:{i}", "title": "Software Engineer", "location": "New York, NY",
            "url": f"https://stripe.com/jobs/search?gh_jid={i}", "filter_reason": "kept", "rank": rank,
            "topics": ["java"], "evidence": []}


def build(items):
    return {"scope": {"boards": ["figma", "notion", "stripe"], "board_status": {}, "snapshot_date": "2026-12-11",
                      "seeded": True, "filter_version": "v1.1", "persona": "persona/x.json"},
            "items": items, "skipped": [], "counts": {"evaluated": len(items), "kept": len(items), "skipped": 0,
                                                       "skip_reasons": {}}}


class Attach(unittest.TestCase):
    def test_needs_a_person_postings_are_held_not_approvable(self):
        from finalagent import agent
        b = build([item(1), item(2)])
        out = agent.attach_sponsor(b, tool(), employer_of={"stripe:1": "Zephyrline Software", "stripe:2": "QuickPay"})
        self.assertEqual([i["id"] for i in out["items"]], ["stripe:1"])
        self.assertEqual([i["id"] for i in out["held_needs_person"]], ["stripe:2"])
        self.assertEqual(out["items"][0]["sponsor"]["result"], "record found")

    def test_posting_without_employer_is_skipped_with_reason(self):
        from finalagent import agent
        b = build([item(1), item(2)])
        out = agent.attach_sponsor(b, tool(), employer_of={"stripe:1": "Zephyrline Software", "stripe:2": ""})
        self.assertEqual([i["id"] for i in out["items"]], ["stripe:1"])
        self.assertIn({"id": "stripe:2", "reason": "no employer"},
                      [{"id": s["id"], "reason": s["reason"]} for s in out["skipped"]])

    def test_board_employer_names(self):
        from finalagent import agent
        self.assertEqual(agent.employer_for("stripe:123"), "Stripe")
        self.assertEqual(agent.employer_for("notion:abc"), "Notion")


def proposal_with_sponsor(result="record found", entity="ZEPHYRLINE SOFTWARE INC", line=2):
    from finalagent import agent
    it = dict(item(1), sponsor={"employer": "Zephyrline Software", "result": result, "legal_entity": entity,
                                "csv_line": line})
    texts = {"stripe:1": "Build Java services. " + PAY}
    return agent.make_proposal(build([it]), texts, NOW, held=[], sponsor_summary={})


class Fingerprint(unittest.TestCase):  # GATES Q2: everything shown, sponsor result included
    def test_sponsor_result_is_inside_the_fingerprint(self):
        a = proposal_with_sponsor()
        b = proposal_with_sponsor(line=3)
        self.assertNotEqual(a["fingerprint"], b["fingerprint"])
        self.assertEqual(a["fingerprint"], gate.fingerprint(a))


class ActRechecksSponsor(unittest.TestCase):  # GATES Q3: a changed sponsor result cancels the approval
    def setUp(self):
        self.log = Path(tempfile.mkdtemp()) / "approvals.jsonl"
        self.p = proposal_with_sponsor()
        fp = self.p["fingerprint"]
        gate.record_decision(self.p, "approve", gate.OWNER, fp[:8], NOW, self.log)
        self.live_calls = []

    def live(self, pid):
        self.live_calls.append(pid)
        return {"posting": pid, "check": "C-LIVE", "verdict": "pass", "detail": "fake 200",
                "text": "Build Java services. " + PAY}

    def test_unchanged_sponsor_result_is_allowed(self):
        from finalagent import agent
        r = agent.authorize(self.p, self.log, NOW, self.live, recheck=lambda e: {"result": "record found",
                            "legal_entity": "ZEPHYRLINE SOFTWARE INC", "csv_line": 2})
        self.assertEqual(r["status"], "allowed", r["reasons"])

    def test_changed_sponsor_result_blocks_before_any_live_check(self):
        from finalagent import agent
        r = agent.authorize(self.p, self.log, NOW, self.live, recheck=lambda e: {"result": "needs a person",
                            "legal_entity": None, "csv_line": None})
        self.assertEqual(r["status"], "blocked")
        self.assertTrue(any(x.startswith("G8") for x in r["reasons"]))
        self.assertEqual(self.live_calls, [])


class RelatedRecord(unittest.TestCase):  # packet/pre-mortem.md §4, my recovery rule (written after the D1 FAIL, 31db7cab)
    def test_exact_match_next_to_a_related_looking_record_needs_a_person(self):
        r = tool().check("Orvale Technologies")
        self.assertEqual(r["result"], "needs a person")
        self.assertIsNone(r["legal_entity"])
        self.assertEqual({c["company_name"] for c in r["candidates"]},
                         {"ORVALE TECHNOLOGIES INC", "ORVALE TECHNOLOGY GROUP INC"})

    def test_exact_match_with_no_related_record_is_still_record_found(self):
        self.assertEqual(tool().check("Zephyrline Software")["result"], "record found")

    def test_related_record_check_stays_on_when_the_november_safeguard_is_off(self):
        self.assertEqual(tool(safeguard=False).check("Orvale Technologies")["result"], "needs a person")

    def test_the_matched_row_is_marked_among_the_candidates(self):
        r = tool().check("Orvale Technologies")
        found_by = {c["company_name"]: c["found_by"] for c in r["candidates"]}
        self.assertEqual(found_by["ORVALE TECHNOLOGIES INC"], "exact name")
        self.assertIn("same first word", found_by["ORVALE TECHNOLOGY GROUP INC"])


if __name__ == "__main__":
    unittest.main()
