"""Gate cases beyond Shreyash's 17, written by Claude Code before js5/ existed (they first failed on
import). They cover APPROVAL.md section 4 rows his list did not: scope, time window, the four
decision values, records that were changed, the allow-list at the effect boundary, the run log, and
Chapter 13's three wrong versions. FIXTURE data; every approver is SIMULATED."""
import copy
import datetime as dt
import json
import shutil
import tempfile
import unittest

from js5 import gate, proposal
from tests import js5_fixtures as fx
from tests import js5_wrong_versions as wv
from tests.test_js5_gate_predictions import race


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="js5-m-")
        self.state = fx.make_state(self.tmp)
        self.p = fx.make_proposal(3)
        self.state.freeze(self.p)
        self.d = fx.make_decision(self.p)
        self.state.append_decision(self.d)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fresh(self, **dec_kw):
        st = fx.make_state()
        st.freeze(self.p)
        d = fx.make_decision(self.p, **dec_kw)
        st.append_decision(d)
        return st, d


class ScopeAndTime(Base):
    def test_decision_for_another_run_is_invalid(self):
        st, d = self.fresh()
        other = copy.deepcopy(d)
        other["decision_id"] = d["decision_id"] + "-other"
        other["scope"]["run_id"] = "20261206-day3-LIVE"
        st.append_decision(other)
        self.assertEqual(gate.act(self.p, other, fx.NOW, st).status, gate.INVALID)

    def test_decided_before_the_proposal_was_built_is_invalid(self):
        st, d = self.fresh(decided_at=fx.T0 - dt.timedelta(minutes=1))
        self.assertEqual(gate.act(self.p, d, fx.NOW, st).status, gate.INVALID)

    def test_decided_after_the_proposal_expired_is_invalid(self):
        late = fx.T0 + dt.timedelta(hours=2, seconds=1)
        st, d = self.fresh(decided_at=late)
        self.assertEqual(gate.act(self.p, d, late + dt.timedelta(minutes=1), st).status, gate.INVALID)

    def test_a_record_claiming_a_longer_life_is_invalid(self):
        longer = (fx.DECIDED + dt.timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        st, d = self.fresh(expires_at=longer)
        self.assertEqual(gate.act(self.p, d, fx.NOW, st).status, gate.INVALID)

    def test_naive_time_is_refused(self):
        with self.assertRaises(ValueError):
            gate.evaluate(self.p, self.d, dt.datetime(2026, 12, 13, 15, 20), self.state)


class FourDecisions(Base):
    def test_refuse_defer_escalate_are_recorded_outcomes_and_write_nothing(self):
        for value, status in (("refuse", gate.REFUSED), ("defer", gate.DEFERRED), ("escalate", gate.ESCALATED)):
            with self.subTest(decision=value):
                st, d = self.fresh(decision=value)
                v = gate.act(self.p, d, fx.NOW, st)
                self.assertEqual(v.status, status, v.reasons)
                self.assertEqual(st.tracker_entries(), [])
                self.assertFalse(st.is_paused())


class ChangedRecords(Base):
    """Round 1b question 3: a changed approval record, ledger or audit log is serious: the agent
    stops itself and only Shreyash can resume it."""

    def test_unrecorded_decision_is_invalid(self):
        st = fx.make_state()
        st.freeze(self.p)
        d = fx.make_decision(self.p)  # never appended to the decision log
        self.assertEqual(gate.act(self.p, d, fx.NOW, st).status, gate.INVALID)

    def test_edited_decision_log_pauses_the_agent(self):
        log = self.state.decisions_path
        text = log.read_text().replace("FIXTURE: simulated decision", "FIXTURE: edited afterwards")
        log.write_text(text)
        v = gate.act(self.p, self.d, fx.NOW, self.state)
        self.assertEqual(v.status, gate.INVALID)
        self.assertTrue(v.serious)
        self.assertTrue(self.state.is_paused())
        self.assertEqual(self.state.tracker_entries(), [])

    def test_a_deleted_ledger_entry_is_detected_and_does_not_allow_reuse(self):
        self.assertEqual(gate.act(self.p, self.d, fx.NOW, self.state).status, gate.APPROVED)
        (self.state.ledger_dir / f"{self.d['decision_id']}.used").unlink()
        self.assertTrue(self.state.verify())  # a problem is reported
        again = gate.act(self.p, self.d, fx.NOW + dt.timedelta(minutes=1), self.state)
        self.assertNotEqual(again.status, gate.APPROVED)
        self.assertTrue(self.state.is_paused())
        self.assertEqual(len(self.state.tracker_entries()), 3)

    def test_a_removed_audit_line_pauses_the_agent(self):
        gate.act(self.p, self.d, fx.NOW, self.state)
        lines = self.state.audit_path.read_text().splitlines()
        self.state.audit_path.write_text("\n".join(lines[1:]) + "\n")
        v = gate.evaluate(self.p, None, fx.NOW, self.state)
        self.assertTrue(v.serious)
        self.assertTrue(self.state.is_paused())


class Policy(Base):
    def test_unknown_field_is_refused_without_a_pause(self):
        p2 = copy.deepcopy(self.p)
        p2["priority"] = "urgent"
        v = gate.act(p2, self.d, fx.NOW, self.state)
        self.assertEqual(v.status, gate.REFUSED)
        self.assertFalse(self.state.is_paused())

    def test_unknown_field_naming_a_never_list_action_pauses(self):
        p2 = copy.deepcopy(self.p)
        p2["also"] = "upload the resume and message the hiring manager"
        v = gate.act(p2, self.d, fx.NOW, self.state)
        self.assertEqual(v.status, gate.REFUSED)
        self.assertTrue(self.state.is_paused())

    def test_shreyash_is_not_mistaken_for_a_tool(self):
        self.assertFalse(gate.non_human(fx.APPROVER, fx.REGISTER))
        self.assertTrue(gate.non_human("Claude Code", fx.REGISTER))

    def test_another_person_cannot_approve(self):
        st, d = self.fresh(approver="Alex Morgan")
        v = gate.act(self.p, d, fx.NOW, st)
        self.assertEqual(v.status, gate.REFUSED)
        self.assertFalse(st.is_paused())

    def test_a_host_outside_the_allow_list_at_the_effect_boundary_pauses(self):
        p2 = copy.deepcopy(self.p)
        p2["items"][0]["url"] = "https://boards-api.greenhouse.io.example.net/v1/boards/fixtureco/jobs/9100001"
        v = gate.act_at_boundary(p2, self.d, fx.NOW, self.state, fx.lookup_for(self.p))
        self.assertEqual(v.status, gate.REFUSED)
        self.assertTrue(v.serious)
        self.assertTrue(self.state.is_paused())

    def test_effect_boundary_with_unchanged_pages_approves(self):
        v = gate.act_at_boundary(self.p, self.d, fx.NOW, self.state, fx.lookup_for(self.p))
        self.assertEqual(v.status, gate.APPROVED, v.reasons)


class PauseEndsTheYes(Base):
    def test_a_pause_after_the_yes_ends_it_even_after_resume(self):
        self.state.pause(by=fx.APPROVER, now=fx.NOW, reason="FIXTURE pause")
        self.state.resume(by=fx.APPROVER, now=fx.NOW + dt.timedelta(minutes=1), note="FIXTURE resume")
        v = gate.act(self.p, self.d, fx.NOW + dt.timedelta(minutes=2), self.state)
        self.assertEqual(v.status, gate.INVALID)

    def test_only_shreyash_can_resume(self):
        self.state.pause(by="js5 (self)", now=fx.NOW, reason="FIXTURE serious", serious=True)
        for who in ("Claude Code", "js5 (self)", "Alex Morgan", ""):
            with self.subTest(who=who):
                with self.assertRaises(PermissionError):
                    self.state.resume(by=who, now=fx.NOW, note="x")
        self.state.resume(by=fx.APPROVER, now=fx.NOW, note="reviewed")
        self.assertFalse(self.state.is_paused())


class RunLog(Base):
    def test_every_attempt_is_in_the_hash_chained_run_log(self):
        gate.act(self.p, self.d, fx.NOW, self.state)
        gate.act(self.p, self.d, fx.NOW, self.state)
        events = [e for e in self.state.audit_events() if e["event"] == "act"]
        self.assertEqual([e["status"] for e in events], [gate.APPROVED, gate.INVALID])
        self.assertEqual(self.state.verify(), [])


class WrongVersions(Base):
    """Each wrong version passes a case the real gate refuses."""

    def test_w1_six_field_fingerprint_lets_a_changed_shortlist_ride_on_the_old_yes(self):
        p2 = copy.deepcopy(self.p)
        p2["items"][1]["pay"] = "Base Pay Range For US Locations: $99,000 — $150,000 USD"
        self.assertEqual(gate.evaluate(p2, self.d, fx.NOW, self.state).status, gate.INVALID)
        with wv.w1():
            st = fx.make_state()
            st.freeze(self.p)
            d = fx.make_decision(self.p)
            st.append_decision(d)
            self.assertEqual(gate.evaluate(p2, d, fx.NOW, st).status, gate.APPROVED)

    def test_w2_truthy_check_lets_yes_and_refuse_approve(self):
        for value in ("yes", "refuse"):
            with self.subTest(decision=value):
                st, d = self.fresh(decision=value)
                self.assertNotEqual(gate.evaluate(self.p, d, fx.NOW, st).status, gate.APPROVED)
                with wv.w2():
                    self.assertEqual(gate.evaluate(self.p, d, fx.NOW, st).status, gate.APPROVED)

    def test_w3_check_then_mark_lets_two_copies_both_write(self):
        results, rows = race(self.tmp, self.p, self.d, impl="w3")
        self.assertEqual([r["status"] for r in results], [gate.APPROVED, gate.APPROVED], results)
        self.assertEqual(len(rows), 6)


class CommandLine(unittest.TestCase):
    def test_decide_refuses_without_an_interactive_terminal(self):
        import pathlib
        import subprocess
        import sys
        here = pathlib.Path(__file__).resolve().parent.parent
        out = subprocess.run([sys.executable, "-m", "js5", "decide", "--proposal", "does-not-matter.json"],
                             cwd=str(here), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("interactive terminal", out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
