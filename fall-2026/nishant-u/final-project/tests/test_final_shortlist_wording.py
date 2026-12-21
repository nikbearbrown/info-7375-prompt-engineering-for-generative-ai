"""The approved-shortlist template uses neutral wording: no gendered pronoun for the approver. Written before the
change (2026-12-18), at Nishant U's request. Shortlists already written are records and are not rewritten."""
import re
import unittest
from datetime import datetime, timezone

from agent5 import gate

PROPOSAL = {"run_id": "2099-01-01-run", "run_date": "2099-01-01", "scope": {"boards": ["greenhouse:faire"]},
            "created_at": "2099-01-01T00:00:00+00:00", "expires_at": "2099-01-03T00:00:00+00:00", "entries": []}
DECISION = {"decision_id": "d-2099-01-01-01", "approver": "Nishant U"}


class ShortlistWording(unittest.TestCase):
    def text(self):
        return gate.render(PROPOSAL, DECISION, datetime(2099, 1, 1, tzinfo=timezone.utc))

    def test_no_gendered_pronouns(self):
        self.assertIsNone(re.search(r"\b(he|him|his|himself|she|her|hers|herself)\b", self.text(), re.I))

    def test_still_says_the_agent_sends_nothing(self):
        t = self.text()
        self.assertIn("The agent never applies, emails, messages or logs in", t)
        self.assertIn("Nishant U", t)


if __name__ == "__main__":
    unittest.main()
