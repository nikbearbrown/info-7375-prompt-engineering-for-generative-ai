"""The SIMULATED controlled-failure trigger (CONTROLLED-FAILURE.md F3) on SEEDED fixture runs. No network."""
import json
import unittest
from datetime import timedelta

from agent5 import failure, gate
from agent5.canon import file_hash
from tests import test_gate


class Trigger(unittest.TestCase):
    G = test_gate.Gate
    setUp, tearDown, make, show, approve, fp = G.setUp, G.tearDown, G.make, G.show, G.approve, G.fp

    def test_simulated_404_blocks_release_and_leaves_the_real_project_alone(self):
        self.make("f-seeded")
        fp = self.fp("f-seeded")
        self.assertEqual(self.show("f-seeded"), 0)
        self.assertEqual(self.approve("f-seeded", fp), 0)
        log_before = file_hash(self.root / gate.LOG)
        code = failure.trigger(self.root, "f-seeded", job_id="8000", now=self.t0 + timedelta(minutes=2),
                               scope_date=self.sd)
        self.assertEqual(code, 0)
        out = next((self.root / "failure").iterdir())
        res = json.loads((out / "trigger-result.json").read_text())
        self.assertIn("SIMULATED", res["label"])
        self.assertTrue(res["fingerprint_still_matches_approval"])   # F5: a valid fingerprint ...
        self.assertEqual(res["release_exit_code"], 2)                 # ... and a blocked release
        self.assertFalse(res["released_shortlist_written"])
        self.assertEqual(res["release_result"]["changes"][0]["fields"], ["availability"])
        self.assertTrue(res["real_project_untouched"])
        self.assertTrue(res["blocked_by_availability"])
        self.assertIn("gate-proposal.json", res["real_before"]["run_dir_sha256"])  # every file hashed (F9)
        self.assertEqual(file_hash(self.root / gate.LOG), log_before)
        self.assertFalse((self.root / "runs/f-seeded/released-shortlist.md").exists())

    def test_changed_pay_in_one_posting_refuses_the_old_yes(self):
        self.make("c-seeded")
        fp = self.fp("c-seeded")
        self.show("c-seeded")
        self.approve("c-seeded", fp)
        code = failure.change_demo(self.root, "c-seeded", job_id="8000", old="$120,000", new="$130,000",
                                   now=self.t0 + timedelta(minutes=2), scope_date=self.sd)
        self.assertEqual(code, 0)
        res = json.loads(next((self.root / "evidence").iterdir()).joinpath("change-result.json").read_text())
        self.assertIn("PLANTED", res["label"])
        self.assertEqual(res["a3_fields_changed"], ["pay", "description_sha256"])
        self.assertNotEqual(res["fingerprint_before"], res["fingerprint_after"])
        self.assertEqual((res["approve_with_old_yes_exit"], res["release_exit"]), (2, 2))
        self.assertTrue(res["real_gate_log_unchanged"])

    def test_a_refusal_for_another_reason_is_not_counted_as_caught(self):
        self.make("n-seeded")
        fp = self.fp("n-seeded")
        self.show("n-seeded")
        self.approve("n-seeded", fp)
        # 40 minutes later the approval has expired: release is refused, but not by the availability check (F9)
        code = failure.trigger(self.root, "n-seeded", job_id="8000", now=self.t0 + timedelta(minutes=40),
                               scope_date=self.sd)
        self.assertEqual(code, 1)
        res = json.loads(next((self.root / "failure").iterdir()).joinpath("trigger-result.json").read_text())
        self.assertFalse(res["caught"])
        self.assertEqual(res["release_exit_code"], 2)

    def test_attention_demo_reviews_five_and_defers_the_rest(self):
        """A6 on a PLANTED queue of nine kept postings: five reviewed, four deferred for attention, real run unchanged."""
        self.make("q-seeded")
        self.show("q-seeded")
        code = failure.attention_demo(self.root, "q-seeded", copies=8, job_id="8000", now=self.t0, scope_date=self.sd)
        self.assertEqual(code, 0)
        out = next((self.root / "evidence").glob("attention-overflow-8-*"))
        res = json.loads((out / "attention-result.json").read_text())
        self.assertIn("PLANTED", res["label"])
        self.assertEqual(len(res["reviewed"]), 5)
        self.assertEqual(len(res["deferred_for_attention"]), 4)
        self.assertTrue(res["real_project_untouched"])
        self.assertIn("attention budget (A6)", (out / res["proposal"]).read_text())

    def test_refuses_without_a_gate_log(self):
        self.make("g-seeded")
        self.assertEqual(failure.trigger(self.root, "g-seeded", job_id="8000", scope_date=self.sd), 2)


if __name__ == "__main__":
    unittest.main()
