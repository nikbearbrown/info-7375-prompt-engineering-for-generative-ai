"""The approval gate's commands (APPROVAL.md, "Commands") on made-up fixture postings: one whole sitting from
propose to use, with typed answers fed in and a fixed clock. No network and no repo state: the folders are
temporary and the fresh fetch at use is a fake that returns the fixture postings.

Run from the repo root:  python3 -m unittest tests.test_approval_cli -v
"""

import argparse
import copy
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

from job_agent import approval as gate
from job_agent import approval_cli, policy
from job_agent.errors import Refused
from tests.test_approval import FILTER_VERSION, PROFILE, T0, posting


def parse(argv):
    parser = argparse.ArgumentParser()
    approval_cli.add_parsers(parser.add_subparsers(dest="command", required=True))
    return parser.parse_args(argv)


class GateCommands(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.current = self.fixture_current(7)
        self.unverified = []

        def fake_fetch(boards, now):
            items = [self.current["postings"][key] for key in self.current["postings"]]
            return {"postings": {gate.posting_key(p): copy.deepcopy(p) for p in items}, "sources": [],
                    "unverified": list(self.unverified), "run_dir": "fixture", "filter_version": FILTER_VERSION,
                    "profile_sha256": PROFILE}
        files = policy.Files(self.repo, write_roots=["js5/approvals", "js5/queue", "js5/runs"], read_roots=["js5"])
        for name, value in (("APPROVALS", self.repo / "js5" / "approvals"), ("QUEUE", self.repo / "js5" / "queue"),
                            ("gate_files", lambda repo=None: files),
                            ("current_shortlist", lambda *a, **k: self.current), ("fetch_fresh", fake_fetch)):
            patcher = mock.patch.object(gate, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    @staticmethod
    def fixture_current(count):
        records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Software Engineer, Fixture {n}",
                    "score": 90 - n, "publishedAt": None, "fate": "kept", "score_terms": [], "cautions": [],
                    "flags": []} for n in range(1, count + 1)]
        return {"records": records, "chosen": {"top": records},
                "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in records},
                "filter_version": FILTER_VERSION, "profile_sha256": PROFILE,
                "sources": [{"system": "ashby", "name": "openai", "run": "fixture-run", "file": None, "sha256": None}]}

    def cli(self, argv, answers=(), at=T0):
        lines, typed = [], iter(answers)

        def ask(prompt):  # like input(): EOFError when the typed answers run out
            try:
                return next(typed)
            except StopIteration:
                raise EOFError from None
        code = approval_cli.main(parse(argv), ask=ask, clock=lambda: at, out=lines.append)
        return code, "\n".join(lines)

    def sitting(self):
        code, said = self.cli(["propose"])
        self.assertEqual(code, 0)
        proposal_id = said.split()[1].rstrip(":")
        code, said = self.cli(["review", proposal_id])
        confirmation = said.split("confirmation code: ")[1].split()[0]
        return proposal_id, confirmation

    def test_one_sitting_from_propose_to_use_writes_only_the_approved_postings(self):
        code, said = self.cli(["propose"])
        self.assertEqual(code, 0)
        self.assertIn(": 5 postings (at most 5 per sitting, rule 5)", said)
        self.assertIn("waiting after this proposal: 2", said)
        proposal_id = said.split()[1].rstrip(":")
        code, said = self.cli(["review", proposal_id], at=T0 + timedelta(minutes=1))
        confirmation = said.split("confirmation code: ")[1].split()[0]
        answers = ["Approve", "yes", "approve", "FIXTURE: fits", "refuse", "FIXTURE: robotics", "defer",
                   "FIXTURE: check first", "escalate", "FIXTURE: export control", "the employer's recruiting team",
                   "approve", "FIXTURE: fits", "aravind", confirmation]
        code, said = self.cli(["decide", proposal_id], answers, at=T0 + timedelta(minutes=26, seconds=30))
        self.assertEqual(code, 0)
        self.assertEqual(said.count("is not one of approve, refuse, defer, escalate"), 2)  # never read as a yes
        self.assertIn("measured review time: 25 min 30 s", said)
        decision_id = "d-" + proposal_id
        code, said = self.cli(["use", decision_id], at=T0 + timedelta(minutes=30))
        self.assertEqual(code, 0)
        self.assertIn("used: 2 approved postings written to js5/queue/queue.v1.json", said)
        queue = gate.read_json(self.repo / "js5" / "queue" / "queue.v1.json")
        self.assertEqual([p["id"] for p in queue["postings"]], ["fixture-1", "fixture-5"])
        code, said = self.cli(["gate-status"], at=T0 + timedelta(hours=1))
        for line in ("proposals made: 1", "waiting for a decision now: 3", "postings in the queue: 2",
                     "postings refused: 1", "postings deferred: 1", "postings escalated and held: 1",
                     "outcomes recorded: approve 2, refuse 1, defer 1, escalate 1",
                     "held: ashby:openai:fixture-4 waits for the employer's recruiting team"):
            self.assertIn(line, said)

    def test_a_wrong_code_or_name_records_nothing_and_a_second_use_is_refused(self):
        proposal_id, confirmation = self.sitting()
        approve_all = [word for _ in range(5) for word in ("approve", "FIXTURE")]
        with self.assertRaises(Refused):
            self.cli(["decide", proposal_id], approve_all + ["aravind", "00000000" if confirmation != "00000000"
                                                             else "11111111"])
        with self.assertRaises(Refused):
            self.cli(["decide", proposal_id], approve_all + ["Jane", confirmation])
        self.assertFalse((gate.APPROVALS / proposal_id / "decision.json").exists())
        self.assertEqual(self.cli(["decide", proposal_id], approve_all + ["aravind", confirmation])[0], 0)
        self.assertEqual(self.cli(["use", "d-" + proposal_id], at=T0 + timedelta(minutes=5))[0], 0)
        code, said = self.cli(["use", "d-" + proposal_id], at=T0 + timedelta(minutes=6))
        self.assertEqual(code, 3)
        self.assertIn("already closed by use", said)

    def test_a_board_that_cannot_be_verified_is_not_yet_and_a_change_cancels_the_whole_decision(self):
        proposal_id, confirmation = self.sitting()
        approve_all = [word for _ in range(5) for word in ("approve", "FIXTURE")]
        self.cli(["decide", proposal_id], approve_all + ["aravind", confirmation])
        self.unverified = [{"board": "ashby:openai", "why": "FIXTURE: HTTP 503"}]
        code, said = self.cli(["use", "d-" + proposal_id], at=T0 + timedelta(minutes=5))
        self.assertEqual(code, 1)
        self.assertIn("The decision stays open until it expires", said)
        self.unverified = []
        self.current["postings"]["ashby:openai:fixture-2"]["title"] = "Senior Staff Engineer, Fixture 2"
        code, said = self.cli(["use", "d-" + proposal_id], at=T0 + timedelta(minutes=10))
        self.assertEqual(code, 3)
        self.assertIn("ashby:openai:fixture-2: changed (title)", said)
        self.assertIn("The whole decision comes back in the next proposal.", said)
        self.assertFalse((gate.QUEUE / "queue.v1.json").exists())

    def test_more_than_fifteen_waiting_puts_the_pause_on_the_first_line(self):
        self.current = self.fixture_current(18)
        code, said = self.cli(["propose"])  # nothing listed yet: the top postings join, 5 proposed and 13 waiting
        self.assertNotEqual(said.splitlines()[0], approval_cli.PAUSED_LINE)
        for command in (["propose"], ["gate-status"]):  # 18 on the list now
            with self.subTest(command=command[0]):
                code, said = self.cli(command, at=T0 + timedelta(minutes=len(command[0])))
                self.assertEqual(said.splitlines()[0], approval_cli.PAUSED_LINE)

    def test_only_aravind_may_revoke_and_a_bad_id_is_broken_input(self):
        proposal_id, confirmation = self.sitting()
        approve_all = [word for _ in range(5) for word in ("approve", "FIXTURE")]
        self.cli(["decide", proposal_id], approve_all + ["aravind", confirmation])
        with self.assertRaises(Refused):
            self.cli(["revoke", "d-" + proposal_id, "--reason", "FIXTURE"], ["jane"])
        code, said = self.cli(["revoke", "d-" + proposal_id, "--reason", "FIXTURE: wrong posting"], ["aravind"])
        self.assertEqual(code, 0)
        self.assertIn("Every posting in it comes back in the next proposal.", said)
        for bad in ("../../etc", "d-p-../x", "p-2026-12-07T230000Z/.."):
            with self.subTest(bad=bad), self.assertRaises(Exception) as caught:
                self.cli(["use", bad])
            self.assertEqual(type(caught.exception).__name__, "BrokenInput")

    def test_input_that_ends_early_records_nothing(self):
        proposal_id, _ = self.sitting()
        code, said = self.cli(["decide", proposal_id], ["approve"])
        self.assertEqual(code, 2)
        self.assertIn("nothing was recorded", said)
        self.assertFalse((gate.APPROVALS / proposal_id / "decision.json").exists())


if __name__ == "__main__":
    unittest.main()
