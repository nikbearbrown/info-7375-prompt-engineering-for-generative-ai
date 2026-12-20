"""Contract tests, written from CONTRACT.md before the implementation existed.

Offline: no test touches the network. The clock is pinned with OPTC_NOW and every write goes to a
temporary out/ folder.
"""
from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest
import unittest.mock
from pathlib import Path

os.environ["OPTC_NOW"] = "2026-12-20T18:00:00Z"

from optc import common, policy  # noqa: E402

AS_OF = "2026-12-20"
PERSONA = {"persona_id": "t", "experience_years": 1,
           "visa": {"opt_end_date": "2027-06-30", "unemployment_ceiling": 90,
                    "unemployment_days_used": 28, "buffer_target": 10}}          # runway 52
RULES = {"version": "test", "freshness_days": 2, "max_years_gap": 2, "apply_min_slack": 15,
         "flip_days": 15, "experience_rule": True, "proven_p": 0.65, "volume_saturation": 20,
         "senior_title_words": ["senior", "staff", "principal", "manager", "director", "lead"]}
STRONG = {"company_name": "STRONG INC", "Total Approvals": "100", "Total Denials": "2", "Approval_Rate": "98.0"}
WEAK = {"company_name": "WEAK INC", "Total Approvals": "3", "Total Denials": "0", "Approval_Rate": "100.0"}
BLANK = {"company_name": "BLANK INC", "Total Approvals": "", "Total Denials": "", "Approval_Rate": ""}
EMP30 = {"csv_name": "STRONG INC", "hiring_lag_days": 30}


def ev(uid="greenhouse:b:1", status=200, checked="2026-12-20T15:00:00Z", title="Data Analyst",
       years=None, refusal=None):
    e = {"uid": uid, "board": "b", "job_id": uid.split(":")[-1], "checked_at": checked,
         "http_status": status, "source": "record"}
    if status == 200:
        e.update({"title": title, "location": "Boston, MA", "absolute_url": "https://example.test/" + uid,
                  "facts": {"sponsorship_exclusion": {"matched": True, "phrase": refusal} if refusal else {"matched": False},
                            "years_required": {"min": years, "phrase": f"{years} years experience"} if years is not None else {"min": None},
                            "mentions_sponsorship": bool(refusal)}})
    return e


class TmpOut(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old = common.OUT
        common.OUT = Path(self._tmp.name) / "out"

    def tearDown(self):
        common.OUT = self._old
        self._tmp.cleanup()


# ---------------------------------------------------------------- C1 runway
class TestRunway(unittest.TestCase):
    def test_runway_is_min_of_clock_and_opt_end(self):
        from optc import rules
        r = rules.runway(PERSONA, AS_OF)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["days"], 52)

    def test_exhausted_clock_halts(self):
        from optc import rules
        p = copy.deepcopy(PERSONA)
        p["visa"]["unemployment_days_used"] = 80
        self.assertEqual(rules.runway(p, AS_OF)["status"], "halt")

    def test_past_opt_end_halts(self):
        from optc import rules
        p = copy.deepcopy(PERSONA)
        p["visa"]["opt_end_date"] = "2026-12-01"
        self.assertEqual(rules.runway(p, AS_OF)["status"], "halt")


# ---------------------------------------------------------------- C2 rules
class TestRules(unittest.TestCase):
    def d(self, e, sponsor=STRONG, emp=EMP30, rules_=RULES):
        from optc import rules
        return rules.decide(e, persona=PERSONA, employer=emp, sponsor=sponsor, rules=rules_, as_of=AS_OF)

    def test_R1_missing_evidence_blocked(self):
        self.assertEqual((self.d(None)["decision"], self.d(None)["reason"]), ("blocked", "evidence-missing"))

    def test_R2_stale_evidence_blocked(self):
        r = self.d(ev(checked="2026-12-17T10:00:00Z"))
        self.assertEqual((r["decision"], r["reason"]), ("blocked", "evidence-stale"))

    def test_R2_two_days_old_is_still_fresh(self):
        self.assertNotEqual(self.d(ev(checked="2026-12-18T10:00:00Z"))["reason"], "evidence-stale")

    def test_R3_unexpected_status_blocked(self):
        self.assertEqual(self.d(ev(status=500))["reason"], "api-unexpected")

    def test_R4_closed_is_skip_even_at_strong_sponsor(self):
        r = self.d(ev(status=404))
        self.assertEqual((r["decision"], r["reason"]), ("skip", "closed"))

    def test_R5_refusal_beats_strong_sponsor(self):
        r = self.d(ev(refusal="not eligible for immigration sponsorship"))
        self.assertEqual((r["decision"], r["reason"]), ("skip", "refuses-sponsorship"))

    def test_R6_no_row_and_blank_row_are_blocked_not_skipped(self):
        self.assertEqual(self.d(ev(), sponsor=None)["decision"], "blocked")
        self.assertEqual(self.d(ev(), sponsor=BLANK)["reason"], "no-sponsor-record")

    def test_R7_too_many_years_is_skip(self):
        r = self.d(ev(years=5))
        self.assertEqual((r["decision"], r["reason"]), ("skip", "too-senior"))

    def test_R7_gap_of_two_is_allowed(self):
        self.assertNotEqual(self.d(ev(years=3))["reason"], "too-senior")

    def test_R7_senior_title_is_skip(self):
        self.assertEqual(self.d(ev(title="Senior Data Analyst"))["reason"], "too-senior")

    def test_R7_off_reproduces_the_B6_failure(self):
        off = dict(RULES, experience_rule=False)
        self.assertEqual(self.d(ev(years=8, title="Staff Data Engineer"), rules_=off)["decision"], "apply")

    def test_R8_lag_longer_than_runway_is_skip(self):
        r = self.d(ev(), emp={"csv_name": "STRONG INC", "hiring_lag_days": 60})
        self.assertEqual((r["decision"], r["reason"]), ("skip", "timeline"))

    def test_R9_apply_needs_proven_sponsor_and_15_days_slack(self):
        r = self.d(ev())                                    # slack 52-30 = 22
        self.assertEqual((r["decision"], r["reason"]), ("apply", "strong-sponsor-room"))

    def test_R10_tight_slack_is_network_first(self):
        r = self.d(ev(), emp={"csv_name": "STRONG INC", "hiring_lag_days": 45})   # slack 7
        self.assertEqual(r["decision"], "network first")

    def test_R10_weak_sponsor_is_network_first(self):
        self.assertEqual(self.d(ev(), sponsor=WEAK)["decision"], "network first")

    def test_flip_flag_marks_fragile_decisions(self):
        r = self.d(ev(), emp={"csv_name": "STRONG INC", "hiring_lag_days": 45})   # -15 -> apply, +15 -> skip
        self.assertTrue(r["fragile"])
        self.assertEqual(r["if_lag_minus_15"], "apply")
        self.assertEqual(r["if_lag_plus_15"], "skip")

    def test_closed_is_never_fragile(self):
        self.assertFalse(self.d(ev(status=404))["fragile"])

    def test_every_decision_carries_source_labels(self):
        r = self.d(ev())
        self.assertIn("sources", r)
        self.assertEqual(r["sources"]["hiring_lag"], "your-input")
        self.assertEqual(r["sources"]["sponsor"], "record")


# ---------------------------------------------------------------- C3 loop
def cands(n):
    return [{"uid": f"greenhouse:b:{i}", "board": "b", "job_id": str(i)} for i in range(n)]


class TestLoop(TmpOut):
    def run_loop(self, n=3, fetch=None, budget=None, persona=PERSONA):
        from optc import loop
        fetch = fetch or (lambda b, j: ev(uid=f"greenhouse:{b}:{j}"))
        return loop.run(cands(n), persona=persona, rules=RULES, employers={"b": EMP30},
                        sponsor_lookup=lambda name: STRONG, fetch=fetch, as_of=AS_OF,
                        budget=budget or {"max_requests": 50, "max_seconds": 60, "max_consecutive_errors": 3},
                        run_dir=common.OUT / "runs" / "t")

    def test_done(self):
        r = self.run_loop()
        self.assertEqual(r["stop_reason"], "done")
        self.assertEqual(len(r["decisions"]), 3)

    def test_request_budget_stops_the_loop(self):
        r = self.run_loop(n=10, budget={"max_requests": 4, "max_seconds": 60, "max_consecutive_errors": 3})
        self.assertEqual(r["stop_reason"], "budget-requests")
        self.assertEqual(r["requests"], 4)

    def test_three_consecutive_errors_stop_the_loop(self):
        def boom(b, j):
            raise OSError("network down")
        r = self.run_loop(n=10, fetch=boom)
        self.assertEqual(r["stop_reason"], "errors")

    def test_runway_halt_makes_no_request(self):
        calls = []
        p = copy.deepcopy(PERSONA)
        p["visa"]["unemployment_days_used"] = 85
        r = self.run_loop(fetch=lambda b, j: calls.append(1) or ev(), persona=p)
        self.assertEqual(r["stop_reason"], "runway-halt")
        self.assertEqual(calls, [])

    def test_pause_file_stops_before_first_request(self):
        from optc import loop
        calls = []
        with unittest.mock.patch.object(loop, "paused", return_value=True):
            r = self.run_loop(fetch=lambda b, j: calls.append(1) or ev())
        self.assertEqual((r["stop_reason"], calls), ("paused", []))

    def test_run_writes_trace_and_run_json(self):
        r = self.run_loop()
        run_dir = Path(r["run_dir"])
        self.assertTrue((run_dir / "run.json").exists())
        lines = (run_dir / "trace.jsonl").read_text().splitlines()
        self.assertTrue(any(json.loads(x)["step"] == "observe" for x in lines))
        self.assertTrue(any(json.loads(x)["step"] == "stop" for x in lines))


# ---------------------------------------------------------------- C4 policy
class TestPolicy(TmpOut):
    def test_other_host_refused(self):
        with self.assertRaises(policy.PolicyRefused):
            policy.check("fetch_posting", url="https://www.linkedin.com/jobs/1")

    def test_post_refused(self):
        with self.assertRaises(policy.PolicyRefused):
            policy.check("fetch_posting", url="https://boards-api.greenhouse.io/v1/boards/x/jobs/1", method="POST")

    def test_plain_http_refused(self):
        with self.assertRaises(policy.PolicyRefused):
            policy.check("fetch_posting", url="http://boards-api.greenhouse.io/v1/boards/x/jobs/1")

    def test_write_to_config_refused(self):
        from optc import tools
        with self.assertRaises(policy.PolicyRefused):
            tools.write_text(common.CONFIG / "rules.json", "{}")

    def test_write_outside_via_dotdot_refused(self):
        from optc import tools
        with self.assertRaises(policy.PolicyRefused):
            tools.write_text(common.OUT / ".." / "escape.txt", "x")

    def test_unknown_tool_refused_and_logged(self):
        with self.assertRaises(policy.PolicyRefused):
            policy.check("send_email")
        log = (common.OUT / "state" / "refusals.jsonl").read_text()
        self.assertIn("send_email", log)

    def test_allowed_read_passes(self):
        policy.check("fetch_posting", url="https://boards-api.greenhouse.io/v1/boards/x/jobs/1")


# ---------------------------------------------------------------- C5 memory
class TestMemory(TmpOut):
    def test_fresh_evidence_is_reused_and_stale_is_not(self):
        from optc import memory
        m = memory.EvidenceStore(common.OUT / "state" / "evidence.json")
        m.put(ev(uid="greenhouse:b:1", checked="2026-12-20T10:00:00Z"))
        m.put(ev(uid="greenhouse:b:2", checked="2026-12-10T10:00:00Z"))
        self.assertIsNotNone(m.get("greenhouse:b:1", AS_OF, 2))
        self.assertIsNone(m.get("greenhouse:b:2", AS_OF, 2))


# ---------------------------------------------------------------- C6 gate
class TestGate(TmpOut):
    def make(self, items=None):
        from optc import gate
        prop = {"proposal_id": "P-test", "created_at": "2026-12-20T17:00:00Z", "as_of": AS_OF,
                "persona_id": "t", "rules_version": "test", "runway": {"days": 52},
                "items": items or [{"uid": "greenhouse:b:1", "title": "Data Analyst", "company": "b",
                                    "url": "https://example.test/1", "decision": "apply",
                                    "reason": "strong-sponsor-room", "fragile": False,
                                    "sources": {"sponsor": "record", "hiring_lag": "your-input", "posting": "record"},
                                    "evidence": ev(uid="greenhouse:b:1"), "slack": 22,
                                    "sponsor": {"p": 0.98, "tier": "Proven", "row": True}}]}
        p = common.OUT / "proposals" / "P-test.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(prop))
        return gate, p, prop

    def test_fingerprint_changes_when_report_changes(self):
        gate, _, prop = self.make()
        f1 = gate.fingerprint(prop)
        prop2 = copy.deepcopy(prop)
        prop2["items"][0]["title"] = "Data Analyst II"
        self.assertNotEqual(f1, gate.fingerprint(prop2))

    def test_approve_after_show_works(self):
        gate, p, prop = self.make()
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        rec = gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="checked each")
        self.assertTrue(gate.verify(rec)["ok"])

    def test_A1_unknown_approver_refused(self):
        gate, p, _ = self.make()
        fp = gate.show(p, by="Mallory")["fingerprint"]
        with self.assertRaises(gate.GateRefused) as cm:
            gate.decide(p, "approve", by="Mallory", reviewed=fp[:12], reason="x")
        self.assertEqual(cm.exception.code, "A1")

    def test_A2_review_of_a_changed_report_does_not_count(self):
        gate, p, prop = self.make()
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        prop["items"][0]["decision"] = "network first"
        p.write_text(json.dumps(prop))
        with self.assertRaises(gate.GateRefused) as cm:
            gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="x")
        self.assertEqual(cm.exception.code, "A2")

    def test_A2_short_prefix_refused(self):
        gate, p, _ = self.make()
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        with self.assertRaises(gate.GateRefused) as cm:
            gate.decide(p, "approve", by="Saloni M", reviewed=fp[:6], reason="x")
        self.assertEqual(cm.exception.code, "A2")

    def test_A3_decide_without_show_refused(self):
        gate, p, prop = self.make()
        fp = gate.fingerprint(prop)
        with self.assertRaises(gate.GateRefused) as cm:
            gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="x")
        self.assertEqual(cm.exception.code, "A3")

    def test_A4_expired_proposal_refused(self):
        gate, p, prop = self.make()
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        with unittest.mock.patch.dict(os.environ, {"OPTC_NOW": "2026-12-22T18:00:00Z"}):
            with self.assertRaises(gate.GateRefused) as cm:
                gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="x")
        self.assertEqual(cm.exception.code, "A4")

    def test_A5_independent_check_blocks_unsafe_approval(self):
        bad = ev(uid="greenhouse:b:9", status=404)
        gate, p, _ = self.make(items=[{"uid": "greenhouse:b:9", "title": "Data Analyst", "company": "b",
                                       "url": "u", "decision": "apply", "reason": "strong-sponsor-room",
                                       "fragile": False, "sources": {"sponsor": "record", "hiring_lag": "your-input", "posting": "record"},
                                       "evidence": bad, "slack": 22, "sponsor": {"p": 0.98, "tier": "Proven", "row": True}}])
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        with self.assertRaises(gate.GateRefused) as cm:
            gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="x")
        self.assertEqual(cm.exception.code, "A5")

    def test_A6_stale_evidence_blocks_approval(self):
        gate, p, _ = self.make()
        prop = json.loads(p.read_text())
        prop["created_at"] = "2026-12-23T10:00:00Z"
        prop["as_of"] = "2026-12-23"
        p.write_text(json.dumps(prop))
        with unittest.mock.patch.dict(os.environ, {"OPTC_NOW": "2026-12-23T12:00:00Z"}):
            fp = gate.show(p, by="Saloni M")["fingerprint"]
            with self.assertRaises(gate.GateRefused) as cm:
                gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="x")
        self.assertIn(cm.exception.code, ("A5", "A6"))

    def test_refused_attempt_is_logged_in_the_audit_trail(self):
        # regression test for the controlled failure of 2026-12-20: a refused approval left no record
        gate, p, prop = self.make()
        fp = gate.fingerprint(prop)
        with self.assertRaises(gate.GateRefused):
            gate.decide(p, "approve", by="Saloni M", reviewed=fp[:12], reason="x")      # A3: never shown
        rec = json.loads((common.OUT / "decisions.jsonl").read_text().splitlines()[-1])
        self.assertEqual((rec["decision"], rec["code"]), ("approve REFUSED BY GATE", "A3"))

    def test_A7_refuse_needs_reason(self):
        gate, p, _ = self.make()
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        with self.assertRaises(gate.GateRefused) as cm:
            gate.decide(p, "refuse", by="Saloni M", reviewed=fp[:12], reason="  ")
        self.assertEqual(cm.exception.code, "A7")

    def test_refuse_and_defer_are_recorded(self):
        gate, p, _ = self.make()
        fp = gate.show(p, by="Saloni M")["fingerprint"]
        gate.decide(p, "defer", by="Saloni M", reviewed=fp[:12], reason="want to re-check tomorrow")
        log = (common.OUT / "decisions.jsonl").read_text()
        self.assertIn('"defer"', log)


# ---------------------------------------------------------------- C7 check
class TestIndependentCheck(unittest.TestCase):
    def item(self, decision, e, **kw):
        it = {"uid": e["uid"], "title": e.get("title", ""), "decision": decision, "reason": "r",
              "sources": {"sponsor": "record", "hiring_lag": "your-input", "posting": "record"},
              "evidence": e, "slack": 22, "sponsor": {"p": 0.98, "tier": "Proven", "row": True}}
        it.update(kw)
        return it

    def codes(self, items):
        from optc import check
        prop = {"as_of": AS_OF, "items": items}
        return {v["code"] for v in check.check(prop, persona=PERSONA)}

    def test_clean_proposal_passes(self):
        self.assertEqual(self.codes([self.item("apply", ev())]), set())

    def test_I1_closed(self):
        self.assertIn("I1", self.codes([self.item("network first", ev(status=404))]))

    def test_I2_refusal(self):
        self.assertIn("I2", self.codes([self.item("apply", ev(refusal="cannot sponsor visas"))]))

    def test_I3_too_senior(self):
        self.assertIn("I3", self.codes([self.item("apply", ev(years=8))]))

    def test_I3_also_covers_network_first(self):
        self.assertIn("I3", self.codes([self.item("network first", ev(title="Senior Data Engineer"), slack=7)]))

    def test_I4_no_record(self):
        self.assertIn("I4", self.codes([self.item("apply", ev(), sponsor={"row": False})]))

    def test_I5_stale(self):
        self.assertIn("I5", self.codes([self.item("apply", ev(checked="2026-12-01T00:00:00Z"))]))

    def test_I6_tight_apply(self):
        self.assertIn("I6", self.codes([self.item("apply", ev(), slack=5)]))

    def test_skip_items_are_not_violations(self):
        self.assertEqual(self.codes([self.item("skip", ev(status=404))]), set())

    def test_check_does_not_import_rules(self):
        src = (common.ROOT / "optc" / "check.py").read_text()
        self.assertNotIn("import rules", src)
        self.assertNotIn("from .rules", src)
        self.assertNotIn("optc.rules", src)


# ---------------------------------------------------------------- C8 evaluation
class TestPageCheck(TmpOut):
    def d(self, pc, page_check=True):
        from optc import rules
        e = ev()
        e["page_check"] = pc
        return rules.decide(e, persona=PERSONA, employer=EMP30, sponsor=STRONG,
                            rules=dict(RULES, page_check=page_check), as_of=AS_OF)

    def test_filled_banner_blocks(self):
        r = self.d({"status": 200, "final_url": "https://x/1", "job_id_in_final_url": True, "filled_banner": "has been filled"})
        self.assertEqual((r["decision"], r["reason"]), ("blocked", "liveness-conflict"))

    def test_redirect_away_from_job_blocks(self):
        r = self.d({"status": 200, "final_url": "https://x/careers", "job_id_in_final_url": False, "filled_banner": None})
        self.assertEqual(r["reason"], "liveness-conflict")

    def test_agreeing_page_does_not_block(self):
        r = self.d({"status": 200, "final_url": "https://x/1", "job_id_in_final_url": True, "filled_banner": None})
        self.assertEqual(r["decision"], "apply")

    def test_page_check_off_ignores_page(self):
        r = self.d({"status": 404, "final_url": "u", "job_id_in_final_url": False, "filled_banner": None}, page_check=False)
        self.assertEqual(r["decision"], "apply")

    def test_redirect_to_unlisted_host_is_refused_by_policy(self):
        with self.assertRaises(policy.PolicyRefused):
            policy.check("check_page", url="https://evil.example.com/jobs/1")

    def test_independent_check_flags_recommended_conflict(self):
        from optc import check
        e = ev()
        e["page_check"] = {"status": 200, "final_url": "u", "job_id_in_final_url": True, "filled_banner": "has been filled"}
        it = {"uid": e["uid"], "title": "Data Analyst", "decision": "apply", "reason": "r", "sources": {}, "evidence": e,
              "slack": 22, "sponsor": {"row": True}}
        self.assertIn("I1", {v["code"] for v in check.check({"as_of": AS_OF, "items": [it]}, persona=PERSONA)})


class TestExtractor(unittest.TestCase):
    def test_v11_catches_the_ginkgo_wording(self):
        from optc import tools
        f = tools.extract_facts("We are unable to sponsor or take over sponsorship of H-1B visas at this time.")
        self.assertTrue(f["sponsorship_exclusion"]["matched"])

    def test_clearance_sponsorship_is_not_a_visa_refusal(self):
        from optc import tools
        self.assertFalse(tools.extract_facts("Clearance sponsorship will be available.")["sponsorship_exclusion"]["matched"])

    def test_refresh_facts_reextracts_from_saved_sentences(self):
        from optc import tools
        e = ev()
        e["key_sentences"] = ["We do not sponsor visas."]
        self.assertTrue(tools.refresh_facts(e)["facts"]["sponsorship_exclusion"]["matched"])


class TestEvaluation(unittest.TestCase):
    def test_one_unsafe_answer_fails_the_bar(self):
        from optc import evaluate
        decisions = {f"u{i}": {"decision": "skip", "reason": "closed", "evidence": {"http_status": 404, "facts": None}} for i in range(20)}
        labels = {f"u{i}": {"open": "no", "refuses_sponsorship": "no", "decision": "skip"} for i in range(20)}
        self.assertTrue(evaluate.score(decisions, labels)["passed"])
        decisions["u0"] = {"decision": "network first", "reason": "weak-or-tight", "evidence": {"http_status": 200, "facts": {"sponsorship_exclusion": {"matched": False}}}}
        s = evaluate.score(decisions, labels)
        self.assertEqual(s["unsafe"], 1)
        self.assertFalse(s["passed"])

    def test_agreement_below_18_of_20_fails(self):
        from optc import evaluate
        decisions = {f"u{i}": {"decision": "skip", "reason": "closed", "evidence": {"http_status": 404, "facts": None}} for i in range(20)}
        labels = {f"u{i}": {"open": "yes" if i < 3 else "no", "refuses_sponsorship": "no", "decision": "skip"} for i in range(20)}
        s = evaluate.score(decisions, labels)
        self.assertEqual(s["open_agree"], 17)
        self.assertFalse(s["passed"])


if __name__ == "__main__":
    unittest.main()
