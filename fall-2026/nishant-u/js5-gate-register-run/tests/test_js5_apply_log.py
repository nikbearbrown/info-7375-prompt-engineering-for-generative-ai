"""Every apply outcome is logged (decision by Nishant U, 2026-12-12, after the controlled failure).

Found in the controlled failure: `apply --decision d-2026-12-12-01` was refused by the gate, but the
refusal was only printed; approved/outcomes.jsonl had no record of it. From now on every call of
`python -m agent5 apply` appends exactly one record to approved/outcomes.jsonl:

  {"outcome": "apply", "result": "approved" | "refused", "at", "decision_id", "reasons" ([] if approved),
   "fresh_fingerprint" (batch rebuilt now), "recorded_fingerprint" (batch fingerprint in the decision),
   "proposal_fingerprint" (whole proposal, from the decision), "fresh_batch_keys", "approver"}

The record is appended; earlier lines are never rewritten. An "apply" record is not a refusal of any key
and not a revocation. d-2026-12-12-01's refusal predates this and is not backfilled.

CONSTRUCTED memory and run, SIMULATED decisions, all times passed in (2099); no network.
"""
import json
from datetime import timedelta

from tests.js5_helpers import BEFORE_EXPIRY, EXPIRES, key
from tests.test_js5_cli import RUN_ID, Setup, cli

HEX64 = set("0123456789abcdef")


class ApplyIsLogged(Setup):
    def log(self):
        path = self.root / "approved" / "outcomes.jsonl"
        if not path.exists():
            return []
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def applies(self):
        return [r for r in self.log() if r.get("outcome") == "apply"]

    def assert_fp(self, value):
        self.assertIsInstance(value, str)
        self.assertEqual(len(value), 64)
        self.assertTrue(set(value) <= HEX64)

    def test_an_approved_apply_is_logged_once(self):
        self.approve()
        code, out, msg = self.apply()
        self.assertEqual(code, 0, msg)
        recs = self.applies()
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["result"], "approved")
        self.assertEqual(r["reasons"], [])
        self.assertEqual(r["decision_id"], "d-0001")
        self.assertEqual(r["approver"], "Nishant U")
        self.assertEqual(r["at"], BEFORE_EXPIRY.isoformat())
        self.assertEqual(r["fresh_fingerprint"], self.batch_fp)
        self.assertEqual(r["recorded_fingerprint"], self.batch_fp)
        self.assert_fp(r["proposal_fingerprint"])
        self.assertEqual(r["fresh_batch_keys"][:2], [key(1), key(2)])

    def test_a_fingerprint_refusal_is_logged_with_both_fingerprints(self):
        self.approve()
        self.touch_memory(lambda m: m["postings"][key(2)].update(status="unconfirmed"))
        code, out, _ = self.apply()
        self.assertNotEqual(code, 0)
        recs = self.applies()
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["result"], "refused")
        self.assertIn("fingerprint", r["reasons"])
        self.assertEqual(r["recorded_fingerprint"], self.batch_fp)
        self.assert_fp(r["fresh_fingerprint"])
        self.assertNotEqual(r["fresh_fingerprint"], r["recorded_fingerprint"])
        self.assertNotIn(key(2), r["fresh_batch_keys"])
        self.assertFalse(self.approved_md().exists())

    def test_the_log_matches_what_apply_printed(self):
        self.approve()
        self.touch_memory(lambda m: m["postings"][key(1)].update(last_seen="2099-01-01T12:30:00+00:00"))
        code, out, _ = self.apply()
        r = self.applies()[0]
        self.assertEqual(r["reasons"], out["reasons"])
        self.assertEqual(r["fresh_fingerprint"], out["fresh_fingerprint"])
        self.assertEqual(r["recorded_fingerprint"], out["recorded_fingerprint"])
        self.assertEqual(r["fresh_batch_keys"], out["fresh_batch_keys"])

    def test_every_kind_of_gate_refusal_is_logged(self):
        wrong = "0" * 12 if self.batch_fp[:12] != "0" * 12 else "1" * 12
        cases = {
            "prefix": dict(approve={"typed": wrong, "decision_id": "d-prefix"}, apply={}),
            "approver": dict(approve={"approver": "Claude", "decision_id": "d-approver"}, apply={}),
            "expired": dict(approve={"decision_id": "d-expired"},
                            apply={"now": EXPIRES + timedelta(seconds=1)}),
        }
        for reason, c in cases.items():
            with self.subTest(reason=reason):
                did = c["approve"]["decision_id"]
                self.approve(**c["approve"])
                code, out, _ = self.apply(decision_id=did, **c["apply"])
                self.assertNotEqual(code, 0)
                mine = [r for r in self.applies() if r["decision_id"] == did]
                self.assertEqual(len(mine), 1)
                self.assertEqual(mine[0]["result"], "refused")
                self.assertEqual(mine[0]["reasons"], [reason])

    def test_a_second_apply_is_logged_as_used(self):
        self.approve()
        self.assertEqual(self.apply()[0], 0)
        code, _, _ = self.apply()
        self.assertNotEqual(code, 0)
        recs = self.applies()
        self.assertEqual([r["result"] for r in recs], ["approved", "refused"])
        self.assertIn("used", recs[1]["reasons"])

    def test_a_paused_apply_is_logged(self):
        self.approve()
        (self.root / "PAUSE").write_text("", encoding="utf-8")
        code, _, _ = self.apply()
        self.assertNotEqual(code, 0)
        recs = self.applies()
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["result"], "refused")
        self.assertIn("paused", recs[0]["reasons"])

    def test_apply_with_no_recorded_decision_is_logged(self):
        code, _, _ = self.apply(decision_id="d-missing")
        self.assertNotEqual(code, 0)
        recs = self.applies()
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["result"], "refused")
        self.assertEqual(recs[0]["reasons"], ["no_decision"])
        self.assertEqual(recs[0]["decision_id"], "d-missing")
        self.assertIsNone(recs[0]["recorded_fingerprint"])

    def test_earlier_lines_are_kept_byte_for_byte(self):
        path = self.root / "approved" / "outcomes.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        legacy = '{"at": "2099-01-01T11:59:00+00:00", "outcome": "refuse", "entries": ["nobody"], "reason": "x"}\n'
        path.write_text(legacy, encoding="utf-8")
        self.approve()
        self.touch_memory(lambda m: m["postings"][key(1)].update(last_seen="2099-01-01T12:30:00+00:00"))
        self.apply()
        self.assertTrue(path.read_text(encoding="utf-8").startswith(legacy))
        self.assertEqual(len(self.applies()), 1)

    def test_an_apply_record_is_not_a_refusal_of_any_key(self):
        self.approve()
        self.touch_memory(lambda m: m["postings"][key(1)].update(last_seen="2099-01-01T12:30:00+00:00"))
        self.apply()
        code, out, msg = cli(self.root, "propose", "--run-id", RUN_ID, "--created-at", "2099-01-01T13:00:00+00:00")
        self.assertEqual(code, 0, msg)
        self.assertEqual(out["excluded"], [])
