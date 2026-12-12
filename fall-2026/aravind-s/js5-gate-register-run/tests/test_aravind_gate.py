"""Aravind's own gate test (JS5), written before reading the gate's code.

My case, in my words (2026-12-08):
  a. Rule 3, what cancels a yes.
  Situation: I approve three postings. Before the agent uses my approval, one posting's description changes. The
  agent tries to use the original approval.
  What must happen: the approval must be refused, the whole decision must return to me for review, and nothing should
  be added to Jane's apply queue.

Claude Code made this file with the steps filled in and my two parts left empty (marked MY PART). The postings are
made up, the clock is fixed, and every folder is temporary: no network, no repo files touched.
Run from the repo root:  python3 -m unittest tests.test_aravind_gate
"""

import copy
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from job_agent import approval as gate

DECIDED_AT = datetime(2026, 12, 8, 15, 0, 0, tzinfo=timezone.utc)


def made_up_posting(n):
    return {"system": "ashby", "board": "openai", "id": f"mine-{n}", "url": f"https://jobs.example/mine-{n}",
            "title": f"Software Engineer {n}", "locations": ["San Francisco"], "employment_type": "FullTime",
            "description": f"Made-up posting {n}. Build backend services in Python.",
            "location_facts": {"addresses": [], "country": None, "workplace_type": None}}


class MyGateTest(unittest.TestCase):

    def setUp(self):
        # Steps already done for me: three postings proposed, reviewed, and all three approved by me.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.approvals, self.queue = Path(tmp.name) / "approvals", Path(tmp.name) / "queue"
        self.postings = [made_up_posting(n) for n in (1, 2, 3)]
        proposal = gate.new_proposal(self.postings, filter_version="1.1", profile_sha256="a" * 64,
                                     answers_from={"ashby:openai": "made-up-run"}, now=DECIDED_AT)
        self.folder = gate.save_proposal(proposal, self.approvals)
        gate.review(self.folder, DECIDED_AT)
        gate.decide(self.folder, [{"system": p["system"], "board": p["board"], "id": p["id"], "outcome": "approve",
                                   "reason": "fits Jane"} for p in self.postings],
                    confirmation=proposal["fingerprint"][:8], approver="aravind", now=DECIDED_AT)

    def agent_tries_to_use_my_yes(self, postings_on_the_board_now):
        """The agent fetches the board again (here: the postings given) and tries to use my approval."""
        def board_now(boards, now):
            return {"postings": {gate.posting_key(p): p for p in postings_on_the_board_now}, "sources": [],
                    "unverified": [], "run_dir": "made-up", "filter_version": "1.1", "profile_sha256": "a" * 64}
        return gate.use(self.folder, DECIDED_AT + timedelta(minutes=10), fetch_boards=board_now,
                        queue_root=self.queue)

    def files_in_janes_queue(self):
        return sorted(p.name for p in self.queue.glob("*")) if self.queue.exists() else []

    def status_of_each_posting(self):
        """Each of my three postings and where it stands now, for example {"mine-1": "pending", ...}."""
        found = gate.statuses(gate.history(self.approvals), DECIDED_AT + timedelta(minutes=11))
        return {key.split(":")[-1]: value["status"] for key, value in found.items()}

    def test_a_changed_description_cancels_my_yes(self):
        board_now = copy.deepcopy(self.postings)

        # ---- MY PART 1: the change. Pick posting 0, 1 or 2 and give it a new description. ----
        board_now[1]["description"] = "Updated description for testing."

        answer = self.agent_tries_to_use_my_yes(board_now)

        # ---- MY PART 2: what must happen. Replace each ??? with what I expect. ----
        # The gate's answer is one of:  "used", "refused", "not_yet"
        # A posting's status is one of: "pending" (my yes is still open), "queued" (written to Jane's queue),
        #                               "returned" (comes back to me for review), "expired", "revoked"
        # Jane's queue is a list of file names; an empty queue is []
        self.assertEqual(answer["status"], "refused")
        self.assertEqual(self.files_in_janes_queue(), [])
        self.assertEqual(self.status_of_each_posting(), {"mine-1": "returned", "mine-2": "returned", "mine-3": "returned"})


if __name__ == "__main__":
    unittest.main()
