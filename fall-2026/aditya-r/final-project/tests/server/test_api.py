"""API tests: every dashboard control reaches the real DayThread backend (Claude, Opus 5.5, 2026-12-18).

Uses FastAPI's TestClient against a temporary database with the ConstantChecker test double, so
these tests show plumbing, not model accuracy.
"""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from daythread.testing import ConstantChecker
from server.app import FP, create_app
from server.scenarios import SCENARIOS


class Api(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "t.sqlite"
        self.client = TestClient(create_app(self.db, checker=ConstantChecker(0.95), serve_ui=False))

    def tearDown(self):
        self._tmp.cleanup()

    def scenario(self, sid):
        s = next(x for x in SCENARIOS if x["id"] == sid)
        return {"client_id": s["client_id"], "day": s["day"], "turns": s["turns"]}

    def test_three_cases_to_receipt(self):
        run = self.client.post("/api/sessions", json=self.scenario("three-cases")).json()
        self.assertEqual(run["exit_reason"], "completed")
        detail = self.client.get(f"/api/sessions/{run['session_id']}").json()
        finals = [s["final"] for s in detail["report"]["sentences"]]
        self.assertEqual(finals, ["concern", "no_concern", "no_concern"])
        self.assertIn("fall", detail["report"]["sentences"][1]["keyword_baseline"])  # baseline would alert
        self.assertEqual(detail["run"]["exit_reason"], "completed")
        (item,) = self.client.get("/api/review").json()
        snap = self.client.post(f"/api/review/{item['review_item_id']}/snapshot").json()
        bad = self.client.post(f"/api/review/{item['review_item_id']}/decision",
                               json={"snapshot_request_id": snap["request_id"], "displayed_digest": "0" * 64,
                                     "decision": "approve", "reviewer": "Aditya (fictional coordinator)"})
        self.assertEqual((bad.status_code, bad.json()["code"]), (409, "digest_not_displayed"))
        ok = self.client.post(f"/api/review/{item['review_item_id']}/decision",
                              json={"snapshot_request_id": snap["request_id"], "displayed_digest": snap["digest"],
                                    "decision": "approve", "reviewer": "Aditya (fictional coordinator)"})
        self.assertEqual(ok.status_code, 200)
        ex = self.client.post(f"/api/proposals/{snap['proposal_id']}/execute").json()
        self.assertTrue(ex["executed"])
        self.assertIs(ex["receipt"]["delivered"], False)
        again = self.client.post(f"/api/proposals/{snap['proposal_id']}/execute").json()
        self.assertEqual(again["reason"], "already_executed")
        kinds = {e["kind"] for e in self.client.get("/api/audit").json()}
        self.assertTrue({"decision_refused", "decision_recorded", "receipt_written", "execution_refused"} <= kinds)

    def test_policy_refusal_is_shown_with_its_code(self):
        self.client.post("/api/sessions", json=self.scenario("three-cases"))
        (item,) = self.client.get("/api/review").json()
        r = self.client.post(f"/api/proposals/{item['current_proposal_id']}/revise", json={"target": "sms:daughter"})
        self.assertEqual((r.status_code, r.json()["code"]), (403, "target_not_allowed"))

    def test_overflow_is_incomplete(self):
        run = self.client.post("/api/sessions", json=self.scenario("overflow")).json()
        self.assertEqual(run["exit_reason"], "incomplete")
        self.assertEqual(run["trace"][-2]["detail"]["turns_unprocessed"], 1)

    def test_budget_above_limit_refused(self):
        r = self.client.post("/api/sessions", json={**self.scenario("quiet"), "max_turns": 21})
        self.assertEqual((r.status_code, r.json()["code"]), (409, "invalid_budget"))

    def test_lab_runs_both_paths(self):
        out = self.client.post("/api/lab/forced-omission").json()
        self.assertEqual(out["summary_full_concerns"], ["fall"])
        self.assertEqual(out["raw"]["status"], "complete")
        self.assertTrue(out["raw"]["review_item_ids"])

    def test_missing_checker_is_reported_not_hidden(self):
        client = TestClient(create_app(Path(self._tmp.name) / "n.sqlite", checker=None, serve_ui=False))
        self.assertFalse(client.get("/api/overview").json()["checker"]["loaded"])
        out = client.post("/api/lab/forced-omission").json()
        self.assertEqual(out["summary_full_error"], "check_failed")
        self.assertEqual(out["raw"]["status"], "incomplete")
        self.assertTrue(all(s["final"] == "needs_review" for s in out["raw"]["sentences"]))

    def test_evaluation_and_training_read_saved_files(self):
        ev = self.client.get("/api/evaluation").json()
        self.assertIn("keyword", ev["splits"]["dev"])
        self.assertTrue(set(ev["splits"]["dev"]) <= {"keyword", "untrained", "finetuned"})
        if (FP / "runs" / "eval" / "dev" / "shortcut_diagnostics.json").is_file():
            self.assertIn("shortcut_diagnostics", ev["diagnostics"]["dev"])
        self.assertIsNone(ev["final"])
        self.assertIn("runs", self.client.get("/api/training").json())


if __name__ == "__main__":
    unittest.main()
