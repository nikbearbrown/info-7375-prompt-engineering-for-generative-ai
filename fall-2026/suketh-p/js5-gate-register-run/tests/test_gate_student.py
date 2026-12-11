import tempfile
import unittest

from jobwatch import gate


class GateFingerprintTest(unittest.TestCase):
    def test_location_change_refuses_existing_approval(self):
        proposal_id = "synthetic-location-change"
        board = "greenhouse/anthropic"
        proposal = gate.new_proposal(
            proposal_id,
            items=[
                {
                    "board": board,
                    "key": "101",
                    "title": "Machine Learning Engineer",
                    "location": "Boston, MA",
                    "url": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/101",
                }
            ],
            scope={"boards": [board], "capture_run": "SYNTHETIC"},
            issued_at="2026-12-11T14:00:00Z",
        )
        decision = gate.new_decision(
            proposal,
            decision_id="synthetic-approval-001",
            approver="Suketh Reddy Produtoor",
            verdict="approve",
            decided_at="2026-12-11T14:05:00Z",
        )

        # I change only the location after the decision binds to the proposal.
        proposal["items"][0]["location"] = "London, UK"

        with tempfile.TemporaryDirectory() as root:
            result = gate.decide(
                proposal,
                decision,
                root=root,
                now="2026-12-11T14:10:00Z",
            )

            self.assertEqual(result["outcome"], "REFUSED", result["reasons"])
            self.assertTrue(
                any(
                    reason.startswith("fingerprint differs")
                    for reason in result["reasons"]
                ),
                result["reasons"],
            )
            self.assertIsNone(result["published"])

            with self.assertRaises(FileNotFoundError):
                with open(f"{root}/approved/{proposal_id}.md", "rb"):
                    pass
