"""`gate evidence` must write nothing. Requested as a regression test.

WHY.

`gate evidence` was added so a reviewer could see what a proposal rests on,
and its first implementation called `gate show`. `show` is not an inspection:
it rewrites proposal.json with a fresh `built_at`, which **restarts the
30-minute approval window**, and it appends a `show` event to the append-only
gate log. So the act of reading the evidence changed the approval state and
left an audit trail saying a person had been shown something when nobody had.

Entry 16 of evidence/approvals/gate-log.jsonl is exactly that: a `show` event
written by the inspection command being tested, two minutes after the real
one. Ashwin caught it before running the command:

    "Before I run step 2, make gate evidence genuinely read-only. It currently
     calls show(), which rewrites the proposal, refreshes the approval window
     and adds another show event. Inspecting evidence should not alter the
     approval state. Add a regression test confirming that."

Every test below is byte-level rather than behavioural on purpose. "The
window still looks open" is the kind of assertion that passes while a file is
being quietly rewritten underneath it.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import gate  # noqa: E402
from tests import runfixture  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
FIXTURES = os.path.join(HERE, "fixtures_gate")
T0 = datetime(2026, 12, 14, 18, 31, 0, tzinfo=timezone.utc)

#: A real run that reaches a gate-ready proposal, used so these tests exercise
#: the same path a reviewer does rather than a hand-built stub.
REAL_RUN = "dev-stale-cache-01-live-06"


class FakeTerminal(object):
    """stdin that claims to be a tty. `approve` refuses a non-tty (exit 2),
    which is the rule that stops a script approving its own proposal, and it
    fires before the window check -- so a test about the window has to get
    past it honestly rather than by skipping the prompt."""

    def __init__(self, answers):
        self.answers = list(answers)

    def isatty(self):
        return True

    def readline(self):
        return (self.answers.pop(0) + "\n") if self.answers else "\n"


def digest(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


class EvidenceIsReadOnly(unittest.TestCase):
    """Run against a COPY of the real tree, so a bug here cannot touch it."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        source = os.path.join(PROJECT_ROOT, "evidence", "runs", REAL_RUN)
        if not os.path.isdir(source):
            self.skipTest("the gate-demonstration run %s is not present" % REAL_RUN)
        self.runs = os.path.join(self.tmp, "evidence", "runs")
        os.makedirs(self.runs)
        # Un-planted on the way in: while the CONTRACT 6 controlled failure
        # is live in the real tree, this run's cited span does not match its
        # recorded sha256, and gate.show below would refuse for a reason that
        # has nothing to do with what these tests check.
        runfixture.copy_run(source, os.path.join(self.runs, REAL_RUN), REAL_RUN)
        self.approvals = os.path.join(self.tmp, "evidence", "approvals")
        os.makedirs(self.approvals)
        self.log = os.path.join(self.approvals, "gate-log.jsonl")
        self.proposal = os.path.join(self.runs, REAL_RUN, "proposal.json")
        # Open the window the way a reviewer would, so there is state to disturb.
        gate.show(REAL_RUN, root=self.tmp, now=T0)

    def _log_lines(self):
        if not os.path.exists(self.log):
            return 0
        with open(self.log) as handle:
            return sum(1 for _ in handle)

    def fingerprint_prefix(self):
        """approve makes the human TYPE the fingerprint prefix, so a test
        that wants to reach the window check has to supply it like a person
        would rather than route around the confirmation."""
        with open(self.proposal) as handle:
            return json.load(handle)["fingerprint"][:12]

    def snapshot(self):
        return {
            "proposal": digest(self.proposal),
            "log": digest(self.log),
            "log_lines": self._log_lines(),
            "listing": sorted(os.listdir(os.path.join(self.runs, REAL_RUN))),
        }

    def test_evidence_changes_no_byte_of_the_proposal(self):
        before = self.snapshot()
        gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=5))
        self.assertEqual(before["proposal"], self.snapshot()["proposal"])

    def test_evidence_appends_nothing_to_the_gate_log(self):
        before = self.snapshot()
        gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=5))
        after = self.snapshot()
        self.assertEqual(before["log_lines"], after["log_lines"])
        self.assertEqual(before["log"], after["log"])

    def test_evidence_creates_no_file_at_all(self):
        before = self.snapshot()
        gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=5))
        self.assertEqual(before["listing"], self.snapshot()["listing"])

    def test_ten_inspections_change_nothing(self):
        """One write hidden behind ten reads is still a write."""
        before = self.snapshot()
        for minute in range(1, 11):
            gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=minute))
        self.assertEqual(before, self.snapshot())

    def test_inspecting_does_not_extend_the_approval_window(self):
        """THE ONE THAT MATTERS.

        `show` restarts the 30-minute window by rewriting `built_at`. If
        `evidence` did the same, a reviewer who read the evidence carefully
        for an hour would find the window mysteriously still open -- the gate
        silently granting them more time because they looked at it. The
        window must expire on the schedule the real `show` set.
        """
        for minute in (5, 15, 25, 29):
            gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=minute))
        with self.assertRaises(gate.GateRefused) as caught:
            gate.approve(
                REAL_RUN,
                root=self.tmp,
                now=T0 + timedelta(minutes=31),
                stdin=FakeTerminal([
                    "Priya Raman, on-call engineer",
                    self.fingerprint_prefix(),
                    "Reverting the TTL change; see my note.",
                    gate.APPROVE_WORD,
                ]),
                stdout=io.StringIO(),
            )
        self.assertIn("window", caught.exception.reason)

    def test_the_window_is_still_open_within_it_despite_inspections(self):
        """The other half: inspecting must not CLOSE it early either."""
        for minute in (2, 4, 6):
            gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=minute))
        result = gate.approve(
            REAL_RUN,
            root=self.tmp,
            now=T0 + timedelta(minutes=10),
            stdin=FakeTerminal([
                "Priya Raman, on-call engineer",
                self.fingerprint_prefix(),
                "Reverting the TTL change; see my note.",
                gate.APPROVE_WORD,
            ]),
            stdout=io.StringIO(),
        )
        self.assertEqual(REAL_RUN, result["run_id"])

    def test_the_built_at_a_reviewer_sees_is_the_one_show_recorded(self):
        with open(self.proposal) as handle:
            stored = json.load(handle)["built_at"]
        gate.evidence(REAL_RUN, root=self.tmp, now=T0 + timedelta(minutes=20))
        with open(self.proposal) as handle:
            self.assertEqual(stored, json.load(handle)["built_at"])


class EvidenceShowsWhatTheReviewerAskedFor(unittest.TestCase):
    """Reads the REAL run, deliberately: the rendering has to be right for
    the run a person is actually going to inspect, not for a stub. Safe
    because `evidence` is read-only, which the class above proves byte for
    byte before this one relies on it."""

    def setUp(self):
        if not os.path.isdir(os.path.join(PROJECT_ROOT, "evidence", "runs", REAL_RUN)):
            self.skipTest("the gate-demonstration run is not present")
        self.text = gate.evidence(REAL_RUN, root=PROJECT_ROOT, now=T0)

    def test_each_claim_appears_with_its_text_not_just_its_id(self):
        self.assertIn("cl-001", self.text)
        self.assertIn("claim:", self.text)

    def test_the_cited_evidence_appears_in_full(self):
        self.assertIn("ev-0052", self.text)
        self.assertIn("price cache ttl 60s -> 3600s", self.text)

    def test_the_citation_verdict_is_attributed_to_the_checker(self):
        self.assertIn("from agent.checker", self.text)

    def test_what_was_collected_and_not_cited_is_shown(self):
        """The reviewer's actual question: is the missing link absent from
        the evidence, or only absent from the citations?"""
        self.assertIn("COLLECTED BY THIS RUN BUT NOT CITED", self.text)
        self.assertIn("ev-0057", self.text)

    def test_what_was_never_collected_is_counted_by_level(self):
        self.assertIn("NEVER COLLECTED", self.text)
        self.assertIn("logs/api.log", self.text)
        self.assertIn("warn", self.text)

    def test_it_offers_no_opinion_on_whether_the_action_is_right(self):
        self.assertIn("That judgement is yours", self.text)
        self.assertIn("It has NOT checked that", self.text)

    def test_it_states_that_it_wrote_nothing(self):
        self.assertIn("wrote nothing", self.text)


class EvidenceWorksOnARefusedProposal(unittest.TestCase):
    """A proposal you cannot inspect is one you cannot learn anything from.

    `demo-integration` proposes reverting dp-0007, which does not exist, and
    the gate refuses it. That is exactly the run a reviewer most wants to
    read, so `evidence` renders it instead of raising.

    RUNS AGAINST A COPY, and the first version of this class did not. It
    called `gate.show(run, root=PROJECT_ROOT, write=False)` and wrote THREE
    `refused` events into the real append-only gate log at
    evidence/approvals/gate-log.jsonl, stamped 2026-12-14T18:31:00Z -- this
    file's fixed test clock -- landing after a 2026-12-17 entry. Fabricated
    audit records, written by the test suite, into the log that exists to
    say what a human was shown and when.

    They have NOT been deleted. Removing entries from an append-only audit
    log to tidy up an embarrassment is precisely the move the log exists to
    make impossible, and a log that gets edited when its contents are
    inconvenient is worth nothing. They are described in
    docs/CONTRACT-CHANGES.md C-012 instead.

    Note also what that bug depended on: `show(write=False)` does not stop
    `show` from logging. The flag suppresses proposal.json and nothing else.
    """

    def setUp(self):
        self.run = "demo-integration"
        source = os.path.join(PROJECT_ROOT, "evidence", "runs", self.run)
        if not os.path.isdir(source):
            self.skipTest("the preserved demo-integration run is not present")
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        runs = os.path.join(self.tmp, "evidence", "runs")
        os.makedirs(runs)
        runfixture.copy_run(source, os.path.join(runs, self.run), self.run)

    def test_a_refused_proposal_is_still_inspectable(self):
        with self.assertRaises(gate.GateRefused):
            gate.show(self.run, root=self.tmp, now=T0, write=False)
        text = gate.evidence(self.run, root=self.tmp, now=T0)
        self.assertIn("THE GATE WOULD REFUSE THIS PROPOSAL", text)
        self.assertIn("dp-0007", text)

    def test_inspecting_a_refused_proposal_also_writes_nothing(self):
        log = os.path.join(self.tmp, "evidence", "approvals", "gate-log.jsonl")
        before = digest(log)
        gate.evidence(self.run, root=self.tmp, now=T0)
        self.assertEqual(before, digest(log))


class TheSuiteMustNotWriteToTheRealAuditLog(unittest.TestCase):
    """A guard against the mistake above happening again.

    Any test that passes root=PROJECT_ROOT into a gate function which logs
    will append to the real evidence/approvals/gate-log.jsonl. This asserts
    that running the inspection path against the real tree leaves it
    untouched, which is the only call in this file that still points there.
    """

    def test_evidence_against_the_real_tree_changes_the_real_log_not_at_all(self):
        real_log = os.path.join(PROJECT_ROOT, "evidence", "approvals",
                                "gate-log.jsonl")
        run = os.path.join(PROJECT_ROOT, "evidence", "runs", REAL_RUN)
        if not (os.path.exists(real_log) and os.path.isdir(run)):
            self.skipTest("no real gate log or no gate-demonstration run")
        before = digest(real_log)
        gate.evidence(REAL_RUN, root=PROJECT_ROOT, now=T0)
        self.assertEqual(
            before, digest(real_log),
            "a test just wrote to the real append-only audit log",
        )


if __name__ == "__main__":
    unittest.main()
