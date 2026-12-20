"""Shreyash's 17 gate predictions, as tests (APPROVAL.md section 9).

His predictions are in inputs/answers-round1-2026-12-13.md, section B, pasted at 02:52 EST on
2026-12-13. Claude Code wrote these tests from them before any js5/ code existed, so every test here
first failed on `import js5`. Each test asserts exactly his predicted result: "Approved", "Invalid",
"Refused" or "Deferred". Where he predicted "the yes does not count", the tracker must also be left
unchanged. All data is FIXTURE data and every approver is SIMULATED (tests/js5_fixtures.py)."""
import copy
import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from js5 import gate, proposal
from tests import js5_fixtures as fx

HERE = pathlib.Path(__file__).resolve().parent.parent


def reverse_keys(o):
    """The same content with every dict's keys inserted in reverse order."""
    if isinstance(o, dict):
        return {k: reverse_keys(o[k]) for k in reversed(list(o.keys()))}
    if isinstance(o, list):
        return [reverse_keys(x) for x in o]
    return o


class GatePredictions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="js5-b-")
        self.state = fx.make_state(self.tmp)
        self.p = fx.make_proposal(3)
        self.state.freeze(self.p)
        self.d = fx.make_decision(self.p)
        self.state.append_decision(self.d)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def tracker(self):
        return self.state.tracker_entries()

    def assertStatus(self, verdict, status):
        self.assertEqual(verdict.status, status, f"reasons: {verdict.reasons}")

    # 1. Nothing changes -> Yes, Approved
    def test_b01_nothing_changes(self):
        v = gate.act(self.p, self.d, fx.NOW, self.state)
        self.assertStatus(v, gate.APPROVED)
        rows = self.tracker()
        self.assertEqual([r["key"] for r in rows], [it["key"] for it in self.p["items"]])
        self.assertTrue(all(r["status"] == "to apply" and r["decision_id"] == self.d["decision_id"] for r in rows))

    # 2. Fields are reordered -> Yes, Approved
    def test_b02_fields_reordered(self):
        p2 = reverse_keys(self.p)
        self.assertNotEqual(list(p2.keys()), list(self.p.keys()))
        self.assertEqual(gate.fingerprint(p2), gate.fingerprint(self.p))
        self.assertStatus(gate.act(p2, self.d, fx.NOW, self.state), gate.APPROVED)

    # 3. Pay changes -> No, Invalid
    def test_b03_pay_changes(self):
        p2 = copy.deepcopy(self.p)
        p2["items"][1]["pay"] = "Base Pay Range For US Locations: $99,000 — $150,000 USD"
        v = gate.act(p2, self.d, fx.NOW, self.state)
        self.assertStatus(v, gate.INVALID)
        self.assertTrue(any("items[1].pay" in c for c in v.changed), v.changed)
        self.assertEqual(self.tracker(), [])

    # 4. Posting returns 404 -> No, Invalid (seen when the agent asks each posting's own page again)
    def test_b04_posting_404(self):
        dead = self.p["items"][2]["url"]
        now_p = proposal.rebuild(self.p, fx.lookup_for(self.p, {dead: (404, None)}), fx.NOW)
        v = gate.act(now_p, self.d, fx.NOW, self.state)
        self.assertStatus(v, gate.INVALID)
        self.assertTrue(any("404" in r for r in v.reasons + v.changed), v.reasons + v.changed)
        self.assertEqual(self.tracker(), [])

    def test_b04_control_unchanged_pages_still_match(self):
        now_p = proposal.rebuild(self.p, fx.lookup_for(self.p), fx.NOW)
        self.assertEqual(gate.fingerprint(now_p), gate.fingerprint(self.p))

    # 5. Sixth posting added -> No, Invalid
    def test_b05_sixth_posting(self):
        p5 = fx.make_proposal(5)
        self.state.freeze(p5)
        d5 = fx.make_decision(p5)
        self.state.append_decision(d5)
        p6 = copy.deepcopy(p5)
        p6["items"].append(fx.fixture_item(6))
        v = gate.act(p6, d5, fx.NOW, self.state)
        self.assertStatus(v, gate.INVALID)
        self.assertEqual(self.tracker(), [])

    # 6. Email action added -> No, Refused (and, per round 1b question 3, the agent pauses itself)
    def test_b06_email_action(self):
        p2 = copy.deepcopy(self.p)
        p2["action"] = "email the recruiter"
        v = gate.act(p2, self.d, fx.NOW, self.state)
        self.assertStatus(v, gate.REFUSED)
        self.assertTrue(self.state.is_paused())
        self.assertEqual(self.tracker(), [])

    # 7. Approver name is blank -> No, Invalid
    def test_b07_blank_approver(self):
        for blank in ("", "   ", None):
            with self.subTest(approver=blank):
                st = fx.make_state()
                st.freeze(self.p)
                d = fx.make_decision(self.p, approver=blank)
                st.append_decision(d)
                self.assertStatus(gate.act(self.p, d, fx.NOW, st), gate.INVALID)
                self.assertEqual(st.tracker_entries(), [])

    # 8. Claude or agent approves -> No, Refused (and the agent pauses itself)
    def test_b08_non_human_approver(self):
        for name in ("Claude Code", "Claude", "the agent", "js5", "claude-opus-5-5"):
            with self.subTest(approver=name):
                st = fx.make_state()
                st.freeze(self.p)
                d = fx.make_decision(self.p, approver=name)
                st.append_decision(d)
                self.assertStatus(gate.act(self.p, d, fx.NOW, st), gate.REFUSED)
                self.assertTrue(st.is_paused())
                self.assertEqual(st.tracker_entries(), [])

    # 9. Incorrect approval value -> No, Invalid
    def test_b09_wrong_value(self):
        for value in ("yes", "Approve", "approved", True, 1, "APPROVE"):
            with self.subTest(decision=value):
                st = fx.make_state()
                st.freeze(self.p)
                d = fx.make_decision(self.p, decision=value)
                st.append_decision(d)
                self.assertStatus(gate.act(self.p, d, fx.NOW, st), gate.INVALID)
                self.assertEqual(st.tracker_entries(), [])

    # 10. Approval reused -> No, Invalid
    def test_b10_reused(self):
        self.assertStatus(gate.act(self.p, self.d, fx.NOW, self.state), gate.APPROVED)
        second = gate.act(self.p, self.d, fx.NOW + dt.timedelta(minutes=1), self.state)
        self.assertStatus(second, gate.INVALID)
        self.assertEqual(len(self.tracker()), 3)

    # 11. Two agents use the same approval -> only once: one approved, one invalid
    def test_b11_two_processes(self):
        results, rows = race(self.tmp, self.p, self.d, impl="real")
        self.assertEqual(sorted(r["status"] for r in results), sorted([gate.APPROVED, gate.INVALID]), results)
        self.assertEqual(len(rows), 3)

    # 12. Approval expired by one second -> No, Invalid
    def test_b12_expired_by_one_second(self):
        expires = gate.parse_time(self.d["expires_at"])
        v = gate.act(self.p, self.d, expires + dt.timedelta(seconds=1), self.state)
        self.assertStatus(v, gate.INVALID)
        self.assertEqual(self.tracker(), [])

    def test_b12_control_one_second_before_expiry(self):
        expires = gate.parse_time(self.d["expires_at"])
        self.assertStatus(gate.act(self.p, self.d, expires - dt.timedelta(seconds=1), self.state), gate.APPROVED)

    # 13. Approval revoked -> No, Invalid
    def test_b13_revoked(self):
        self.state.revoke(self.d["decision_id"], by=fx.APPROVER, now=fx.NOW, reason="FIXTURE revocation")
        self.assertStatus(gate.act(self.p, self.d, fx.NOW + dt.timedelta(minutes=1), self.state), gate.INVALID)
        self.assertEqual(self.tracker(), [])

    # 14. No answer before expiry -> No, Deferred
    def test_b14_no_answer(self):
        st = fx.make_state()
        expires = gate.parse_time(self.p["expires_at"])
        self.assertStatus(gate.evaluate(self.p, None, expires + dt.timedelta(seconds=1), st), gate.DEFERRED)

    def test_b14_control_no_answer_yet_is_pending(self):
        st = fx.make_state()
        self.assertStatus(gate.evaluate(self.p, None, fx.NOW, st), gate.PENDING)

    # 15. Twelve postings exceed budget -> No, Deferred (even with a matching yes)
    def test_b15_over_budget(self):
        p12 = fx.make_proposal(12)
        self.state.freeze(p12)
        d12 = fx.make_decision(p12)
        self.state.append_decision(d12)
        self.assertStatus(gate.act(p12, d12, fx.NOW, self.state), gate.DEFERRED)
        self.assertEqual(self.tracker(), [])

    # 16. NOT VERIFIED claim -> No, Deferred (even with a matching yes)
    def test_b16_not_verified(self):
        items = [fx.fixture_item(i) for i in (1, 2)]
        items[1]["claims"]["location"] = "not verified"
        pnv = fx.make_proposal(items=items)
        self.state.freeze(pnv)
        dnv = fx.make_decision(pnv)
        self.state.append_decision(dnv)
        self.assertStatus(gate.act(pnv, dnv, fx.NOW, self.state), gate.DEFERRED)
        self.assertEqual(self.tracker(), [])

    # 17. Pause switch is on -> No, Deferred
    def test_b17_paused(self):
        self.state.pause(by=fx.APPROVER, now=fx.NOW, reason="FIXTURE pause")
        self.assertStatus(gate.act(self.p, self.d, fx.NOW + dt.timedelta(minutes=1), self.state), gate.DEFERRED)
        self.assertEqual(self.tracker(), [])


def race(tmp, prop, decision, impl="real", n=2):
    """Two operating-system processes act on the same decision at the same moment (case 11)."""
    pfile = pathlib.Path(tmp) / "race-proposal.json"
    pfile.write_text(json.dumps(prop))
    barrier = pathlib.Path(tempfile.mkdtemp(prefix="js5-barrier-"))
    procs = [subprocess.Popen([sys.executable, str(HERE / "tests" / "js5_race_worker.py"), str(tmp), str(pfile),
                               decision["decision_id"], str(barrier), str(n), impl, fx.NOW.isoformat()],
                              cwd=str(HERE), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
             for _ in range(n)]
    results = []
    for pr in procs:
        out, err = pr.communicate(timeout=60)
        if pr.returncode != 0:
            raise AssertionError(f"race worker failed: {err}")
        results.append(json.loads(out.strip().splitlines()[-1]))
    shutil.rmtree(barrier, ignore_errors=True)
    from js5 import state as js5state
    return results, js5state.State(pathlib.Path(tmp)).tracker_entries()


if __name__ == "__main__":
    unittest.main()
