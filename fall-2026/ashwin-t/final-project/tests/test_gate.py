"""Tests for agent/gate.py (CONTRACT 3.4, 3.5, 6).

The test that carries the most weight is
``ControlledFailureTests.test_release_is_refused_after_a_cited_line_changes``:
a person approves a proposal, a cited log line then changes, and release is
refused.  CONTRACT 6 predicts exactly that failure and names the fingerprint
recomputation as the independent check; this is that prediction, executed.

Determinism (CONTRACT 0.5): the clock is injected through ``now=`` and nothing
sleeps, so "the window expired" is tested by handing the gate a later instant,
never by waiting.  The terminal is injected too -- a fake stdin that reports
``isatty()`` -- so the interactive path is exercised without a real tty, while
the refusal path is exercised with a stdin that honestly reports it is not one.

Every test runs against a temporary project root, so nothing here writes into
the repository's ``evidence/``.
"""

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

from agent import checker, gate  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures_gate", "sample-run")
RUN_ID = "2026-12-14T18-30-00Z-live"

#: A fixed instant.  Every timestamp in these tests is derived from it, so no
#: assertion depends on the time of day the suite happens to run.
T0 = datetime(2026, 12, 14, 18, 31, 0, tzinfo=timezone.utc)


class FakeTTY(io.StringIO):
    """A stdin that answers the four prompts and claims to be a terminal."""

    def __init__(self, answers, tty=True):
        super().__init__("".join(answer + "\n" for answer in answers))
        self._tty = tty

    def isatty(self):
        return self._tty


class GateCase(unittest.TestCase):
    def setUp(self):
        self.root, self.run = self._new_root()
        self.out = io.StringIO()

    def _new_root(self, source=None, run_id=RUN_ID):
        """A private project root holding one fresh copy of a run folder.

        `source` defaults to the sample fixture.  Tests that use the
        preserved failing run pass it here so they work on a copy: that
        folder is cited evidence and must never be written to.
        """
        root = tempfile.mkdtemp(prefix="tracecase-gate-")
        self.addCleanup(shutil.rmtree, root, True)
        run = os.path.join(root, "evidence", "runs", run_id)
        os.makedirs(os.path.dirname(run))
        shutil.copytree(FIXTURE if source is None else source, run)
        return root, run

    # -- helpers ----------------------------------------------------------

    def _show(self, now=T0):
        return gate.show(RUN_ID, root=self.root, now=now)

    def _approve(self, proposal, now=None, answers=None, tty=True):
        if answers is None:
            answers = [
                "A. Thankachan",
                proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN],
                "I read the two log lines and the span and accept this restart.",
                "APPROVE",
            ]
        return gate.approve(
            RUN_ID,
            root=self.root,
            now=T0 + timedelta(minutes=2) if now is None else now,
            stdin=FakeTTY(answers, tty=tty),
            stdout=self.out,
        )

    def _release(self, now=None):
        return gate.release(
            RUN_ID, root=self.root, now=T0 + timedelta(minutes=5) if now is None else now
        )

    def _edit_draft(self, **changes):
        path = os.path.join(self.run, "draft.json")
        with open(path, encoding="utf-8") as handle:
            draft = json.load(handle)
        draft.update(changes)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(draft, handle)

    def _rewrite_log_line(self, line_no, replacement):
        path = os.path.join(self.run, "logs", "api.log")
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
        lines[line_no - 1] = replacement
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))

    def _append_log_line(self, obj):
        """Append a line nothing cites -- the ordinary noise of a live service."""
        with open(os.path.join(self.run, "logs", "api.log"), "a", encoding="utf-8") as handle:
            handle.write(json.dumps(obj, separators=(",", ":")) + "\n")

    def _append_deploy(self, deploy_id, **fields):
        path = os.path.join(self.run, "deploys", "deploys.json")
        with open(path, encoding="utf-8") as handle:
            deploys = json.load(handle)
        entry = {
            "deploy_id": deploy_id,
            "ts": "2026-12-14T18:34:00Z",
            "service": "api",
            "change": "unrelated to the diagnosis",
            "version": "1.5.0",
        }
        entry.update(fields)
        deploys.append(entry)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(deploys, handle, indent=2)

    def _log_events(self):
        path = os.path.join(self.root, gate.GATE_LOG)
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]


class ShowTests(GateCase):
    def test_builds_a_contract_shaped_proposal(self):
        proposal = self._show()
        self.assertEqual(
            list(proposal.keys()),
            [
                "proposal_id",
                "run_id",
                "diagnosis",
                "claims",
                "action",
                "evidence_version",
                "world_version",
                "fingerprint",
                "built_at",
            ],
        )
        self.assertEqual(proposal["run_id"], RUN_ID)
        self.assertEqual(proposal["built_at"], "2026-12-14T18:31:00Z")
        self.assertEqual(len(proposal["fingerprint"]), 64)

    def test_fingerprint_matches_the_recorded_evidence_version(self):
        from agent.fingerprint import proposal_fingerprint

        proposal = self._show()
        self.assertEqual(proposal_fingerprint(proposal), proposal["fingerprint"])

    def test_is_deterministic_across_calls(self):
        first = self._show()
        second = self._show(now=T0 + timedelta(minutes=1))
        # built_at differs; the fingerprint deliberately does not depend on it,
        # so re-showing an unchanged run gives the same thing to approve.
        self.assertNotEqual(first["built_at"], second["built_at"])
        self.assertEqual(first["fingerprint"], second["fingerprint"])

    def test_writes_proposal_json(self):
        proposal = self._show()
        with open(os.path.join(self.run, "proposal.json"), encoding="utf-8") as handle:
            self.assertEqual(json.load(handle), proposal)

    def test_logs_the_window_it_opened(self):
        self._show()
        events = self._log_events()
        self.assertEqual([event["event"] for event in events], ["show"])
        self.assertEqual(events[0]["window_expires_at"], "2026-12-14T19:01:00Z")
        self.assertEqual(events[0]["evidence_cited"], ["ev-0001", "ev-0002", "ev-0003", "ev-0004"])

    def test_logs_the_deploy_list_it_saw(self):
        # C-001: an auditor must be able to see which world was approved
        # without recomputing the digest.
        proposal = self._show()
        event = self._log_events()[0]
        self.assertEqual(event["deploys_seen"], ["dp-0042"])
        self.assertEqual(event["world_version"], proposal["world_version"])

    def test_refuses_when_a_citation_does_not_check_out(self):
        # A proposal whose citations are already broken must never be put in
        # front of a person to approve.  CONTRACT 3.5: 4 = check failed.
        self._rewrite_log_line(3, "{}")
        with self.assertRaises(gate.GateRefused) as caught:
            self._show()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertEqual([event["event"] for event in self._log_events()], ["refused"])

    def test_not_ready_when_the_run_folder_is_empty(self):
        shutil.rmtree(self.run)
        os.makedirs(self.run)
        with self.assertRaises(gate.GateRefused) as caught:
            self._show()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_NOT_READY)

    def test_refuses_a_proposal_citing_an_unknown_claim(self):
        self._edit_draft(claims=["cl-001", "cl-999"])
        with self.assertRaises(gate.GateRefused) as caught:
            self._show()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_CHECK_FAILED)


class ApproveTests(GateCase):
    def test_refuses_when_stdin_is_not_a_tty(self):
        # The rule that stops the gate being automated away: a pipe is
        # indistinguishable from the agent approving its own work.
        proposal = self._show()
        with self.assertRaises(gate.GateRefused) as caught:
            self._approve(proposal, tty=False)
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["reason"], "not_a_tty")

    def test_refuses_a_stdin_with_no_isatty_at_all(self):
        proposal = self._show()
        del proposal  # only the run folder matters here
        with self.assertRaises(gate.GateRefused) as caught:
            gate.approve(RUN_ID, root=self.root, now=T0, stdin=object(), stdout=self.out)
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_cli_refuses_without_a_tty_with_exit_code_two(self):
        """The CLI form of the tty rule, with stdin controlled by the test.

        **Corrected 2026-12-20.**  Until that date the body of this test read:

            # main() runs against the real stdin, which under the test runner
            # is not a terminal; this is the end-to-end form of the rule
            # above.

        and it asserted the exit code and nothing else.  Both halves were
        wrong together.  ``main`` takes no stdin seam -- ``agent/gate.py`` is
        inside ``freeze-1-2026-12-18`` and is not being changed for a test --
        so ``approve`` fell through to ``sys.stdin``, and whether that is a
        terminal is a property of **how the suite was launched**, not of the
        suite.  Under a pipe it is not a tty and the rule fired.  Run from a
        real terminal, it is, and the gate printed the proposal and stopped at
        ``Your name:``.

        Pavithra Prasad hit exactly that on 2026-12-20, running the suite from
        a terminal on her own machine: the run halted, she pressed Enter, and
        it finished ``OK`` in 76 seconds.  Pressing Enter gives an empty
        approver, which the gate refuses as ``no_approver`` -- also exit 2.
        So the assertion passed while the ``not_a_tty`` branch was never
        reached.  A test that reports success without establishing the
        condition it names is this project's own thesis, landing on the
        project.

        Two things changed.  ``sys.stdin`` is replaced with a stream that is
        honestly not a terminal, so the outcome no longer depends on the
        launching shell; and the **refusal reason** is asserted, because exit
        2 is shared by five different refusals and proves nothing on its own.
        ``test_exit_two_alone_does_not_establish_the_tty_rule`` below pins
        that second point by exhibiting the other reason.
        """
        self._show()
        saved = (gate.PROJECT_ROOT, sys.stderr, sys.stdin)
        gate.PROJECT_ROOT = self.root
        sys.stderr = io.StringIO()
        # isatty() is False on a StringIO, and the gate refuses before any
        # read, so nothing is ever taken from this stream.
        sys.stdin = io.StringIO("")
        try:
            # now= injected even though the tty check runs before any window
            # is consulted: no call in this file reads the real clock, so a
            # later reordering cannot quietly make this test dated.
            self.assertEqual(
                gate.main(["approve", RUN_ID], now=T0 + timedelta(minutes=1)),
                gate.EXIT_REFUSED,
            )
        finally:
            gate.PROJECT_ROOT, sys.stderr, sys.stdin = saved
        self.assertEqual(self._log_events()[-1]["reason"], "not_a_tty")

    def test_exit_two_alone_does_not_establish_the_tty_rule(self):
        """Why the test above asserts a reason and not only an exit code.

        Here stdin *is* a terminal and answers the first prompt with an empty
        line -- what pressing Enter does.  The gate gets past the tty check,
        prompts, and refuses for a different reason.  The exit code is
        identical.  This is the run the old test was actually performing
        whenever the suite was launched from a shell.
        """
        self._show()
        saved = (gate.PROJECT_ROOT, sys.stderr, sys.stdin, sys.stdout)
        gate.PROJECT_ROOT = self.root
        sys.stderr = io.StringIO()
        sys.stdout = io.StringIO()
        sys.stdin = FakeTTY([""], tty=True)  # the Enter key, once
        try:
            self.assertEqual(
                gate.main(["approve", RUN_ID], now=T0 + timedelta(minutes=1)),
                gate.EXIT_REFUSED,
            )
        finally:
            gate.PROJECT_ROOT, sys.stderr, sys.stdin, sys.stdout = saved
        self.assertEqual(self._log_events()[-1]["reason"], "no_approver")
        self.assertNotEqual(self._log_events()[-1]["reason"], "not_a_tty")

    def test_happy_path_records_a_contract_shaped_approval(self):
        proposal = self._show()
        approval = self._approve(proposal)
        for key in (
            "approval_id",
            "proposal_id",
            "fingerprint",
            "approver",
            "statement",
            "approved_at",
            "window_expires_at",
        ):
            self.assertIn(key, approval)
        self.assertEqual(approval["fingerprint"], proposal["fingerprint"])
        self.assertEqual(approval["approver"], "A. Thankachan")
        self.assertEqual(approval["approved_at"], "2026-12-14T18:33:00Z")
        # CONTRACT 2.4's own example: 30 minutes after approved_at.
        self.assertEqual(approval["window_expires_at"], "2026-12-14T19:03:00Z")
        path = os.path.join(self.root, "evidence", "approvals", approval["approval_id"] + ".json")
        self.assertTrue(os.path.exists(path))

    def test_the_full_fingerprint_is_stored_even_though_twelve_are_typed(self):
        proposal = self._show()
        approval = self._approve(proposal)
        self.assertEqual(len(approval["fingerprint"]), 64)

    def test_wrong_fingerprint_prefix_is_refused(self):
        proposal = self._show()
        answers = ["A. Thankachan", "0" * gate.FINGERPRINT_PREFIX_LEN, "looks fine", "APPROVE"]
        with self.assertRaises(gate.GateRefused) as caught:
            self._approve(proposal, answers=answers)
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["reason"], "fingerprint_mismatch")
        self.assertFalse(
            os.path.exists(os.path.join(self.root, "evidence", "approvals", "ap-0001.json"))
        )

    def test_a_prefix_one_character_short_is_refused(self):
        proposal = self._show()
        answers = [
            "A. Thankachan",
            proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN - 1],
            "looks fine",
            "APPROVE",
        ]
        with self.assertRaises(gate.GateRefused):
            self._approve(proposal, answers=answers)

    def test_another_proposals_prefix_is_refused(self):
        proposal = self._show()
        other = "a" * gate.FINGERPRINT_PREFIX_LEN
        self.assertNotEqual(other, proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN])
        with self.assertRaises(gate.GateRefused):
            self._approve(proposal, answers=["A. T", other, "s", "APPROVE"])

    def test_uppercase_prefix_is_accepted(self):
        proposal = self._show()
        answers = [
            "A. Thankachan",
            proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN].upper(),
            "looks fine",
            "APPROVE",
        ]
        self.assertTrue(self._approve(proposal, answers=answers))

    def test_the_word_must_be_typed_exactly(self):
        proposal = self._show()
        for word in ("approve", "y", "yes", "APPROVED", ""):
            with self.subTest(word=word):
                answers = [
                    "A. T",
                    proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN],
                    "ok",
                    word,
                ]
                with self.assertRaises(gate.GateRefused) as caught:
                    self._approve(proposal, answers=answers)
                self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_an_empty_name_is_refused(self):
        proposal = self._show()
        answers = ["", proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN], "ok", "APPROVE"]
        with self.assertRaises(gate.GateRefused):
            self._approve(proposal, answers=answers)

    def test_an_empty_statement_is_refused(self):
        proposal = self._show()
        answers = ["A. T", proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN], "", "APPROVE"]
        with self.assertRaises(gate.GateRefused):
            self._approve(proposal, answers=answers)

    def test_closed_input_is_refused(self):
        proposal = self._show()
        with self.assertRaises(gate.GateRefused):
            self._approve(proposal, answers=["A. T"])  # EOF before the prefix

    def test_refuses_after_the_show_window_closes(self):
        # CONTRACT 3.4: show opens a 30-minute window.  Injected clock, no
        # sleeping.
        proposal = self._show()
        with self.assertRaises(gate.GateRefused) as caught:
            self._approve(proposal, now=T0 + timedelta(minutes=30, seconds=1))
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["reason"], "window_expired")

    def test_accepts_at_the_last_second_of_the_window(self):
        proposal = self._show()
        self.assertTrue(self._approve(proposal, now=T0 + gate.WINDOW))

    def test_not_ready_without_a_proposal(self):
        with self.assertRaises(gate.GateRefused) as caught:
            gate.approve(RUN_ID, root=self.root, now=T0, stdin=FakeTTY([]), stdout=self.out)
        self.assertEqual(caught.exception.exit_code, gate.EXIT_NOT_READY)

    def test_approval_ids_increment(self):
        proposal = self._show()
        first = self._approve(proposal)
        second = self._approve(proposal)
        self.assertEqual(first["approval_id"], "ap-0001")
        self.assertEqual(second["approval_id"], "ap-0002")


class ReleaseTests(GateCase):
    def test_releases_when_nothing_changed(self):
        proposal = self._show()
        approval = self._approve(proposal)
        record = self._release()
        self.assertTrue(record["released"])
        self.assertEqual(record["fingerprint"], proposal["fingerprint"])
        self.assertEqual(record["approval_id"], approval["approval_id"])
        self.assertEqual(record["released_at"], "2026-12-14T18:36:00Z")

    def test_release_authorises_but_does_not_apply(self):
        # CONTRACT 0.4 / 3.2: every v1 tool is read-only and there is no shell.
        # The gate hands over an authorisation, not an executed fix.
        self._approve(self._show())
        self.assertFalse(self._release()["applied"])

    def test_writes_a_release_record_and_logs_it(self):
        self._approve(self._show())
        self._release()
        self.assertTrue(os.path.exists(os.path.join(self.run, "release.json")))
        self.assertEqual(
            [event["event"] for event in self._log_events()], ["show", "approve", "release"]
        )

    def test_not_ready_without_an_approval(self):
        self._show()
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_NOT_READY)

    def test_refuses_after_the_approval_window_expires(self):
        proposal = self._show()
        approval = self._approve(proposal)
        expires = gate.parse_iso(approval["window_expires_at"])
        with self.assertRaises(gate.GateRefused) as caught:
            self._release(now=expires + timedelta(seconds=1))
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["reason"], "window_expired")

    def test_releases_at_the_last_second_of_the_window(self):
        approval = self._approve(self._show())
        expires = gate.parse_iso(approval["window_expires_at"])
        self.assertTrue(self._release(now=expires)["released"])

    def test_refuses_when_the_action_changed(self):
        proposal = self._show()
        self._approve(proposal)
        self._edit_draft(action={"name": "restart_worker", "target": "worker-2", "params": {}})
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_refuses_when_the_diagnosis_changed(self):
        self._approve(self._show())
        self._edit_draft(diagnosis="something else entirely")
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_refuses_when_a_cited_file_disappears(self):
        self._approve(self._show())
        os.remove(os.path.join(self.run, "logs", "api.log"))
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_refuses_when_a_cited_span_is_edited(self):
        self._approve(self._show())
        path = os.path.join(self.run, "traces", "7f3a1c2b.json")
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        doc["spans"][1]["duration_ms"] = 3
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(doc, handle)
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_refuses_when_the_deploy_log_disappears(self):
        # A deploy log that has gone missing is a change in the world, not a
        # reason to carry on (C-001: world_version hashes a distinct marker).
        # Both versions move here, and that is correct rather than redundant:
        # the fixture cites a deploy_event, so losing the file also costs a
        # cited locator.  Either one alone would be enough to refuse.
        self._approve(self._show())
        os.remove(os.path.join(self.run, "deploys", "deploys.json"))
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["changed"], ["evidence", "world"])

    def test_the_deploy_log_is_covered_even_when_no_claim_cites_it(self):
        # The same deletion, with the deploy citation dropped from the
        # proposal first: world_version alone has to carry the refusal.  This
        # is C-001's guarantee stated without the evidence path helping.
        self._edit_draft(claims=["cl-001", "cl-002"])
        self._approve(self._show())
        os.remove(os.path.join(self.run, "deploys", "deploys.json"))
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["changed"], ["world"])

    def test_refuses_when_the_deploy_history_is_reordered(self):
        self._append_deploy("dp-0043")
        self._approve(self._show())
        path = os.path.join(self.run, "deploys", "deploys.json")
        with open(path, encoding="utf-8") as handle:
            deploys = json.load(handle)
        deploys.reverse()
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(deploys, handle)
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_refuses_when_a_claim_starts_citing_something_else(self):
        self._approve(self._show())
        path = os.path.join(self.run, "claims.json")
        with open(path, encoding="utf-8") as handle:
            claims = json.load(handle)
        claims[0]["cites"] = ["ev-0002"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(claims, handle)
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_editing_proposal_json_does_not_help(self):
        # release recomputes from the draft, the claims and the live files, so
        # forging the stored proposal changes nothing it looks at.
        proposal = self._show()
        self._approve(proposal)
        self._edit_draft(diagnosis="tampered")
        path = os.path.join(self.run, "proposal.json")
        with open(path, encoding="utf-8") as handle:
            stored = json.load(handle)
        stored["diagnosis"] = "tampered"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(stored, handle)
        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)


class ControlledFailureTests(GateCase):
    """CONTRACT 6: the failure the project predicts, then demonstrates."""

    def test_release_is_refused_after_a_cited_line_changes(self):
        proposal = self._show()
        approval = self._approve(proposal)
        self.assertEqual(approval["fingerprint"], proposal["fingerprint"])

        # The plant: line 3 of logs/api.log is cited by cl-002 via ev-0002.
        # Nothing else about the run is touched -- not the draft, not the
        # claims, not the stored proposal.
        self._rewrite_log_line(
            3,
            json.dumps(
                {
                    "ts": "2026-12-14T18:30:02Z",
                    "level": "error",
                    "service": "api",
                    "msg": "price mismatch served to client",
                    "fields": {"sku": "A-19", "served": 1299, "expected": 1299},
                },
                separators=(",", ":"),
            ),
        )

        with self.assertRaises(gate.GateRefused) as caught:
            self._release()

        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertNotEqual(
            caught.exception.detail["current_fingerprint"], approval["fingerprint"]
        )
        # Nothing was released.
        self.assertFalse(os.path.exists(os.path.join(self.run, "release.json")))
        # And the refusal is on the record, with both fingerprints, so the
        # packet can cite it instead of describing it.
        last = self._log_events()[-1]
        self.assertEqual(last["event"], "refused")
        self.assertEqual(last["reason"], "fingerprint_changed")
        self.assertEqual(last["approved_fingerprint"], approval["fingerprint"])
        self.assertNotEqual(last["current_evidence_version"], proposal["evidence_version"])

    def test_release_is_refused_after_a_new_deploy_lands(self):
        """C-001, requirement 1: a deploy nobody cited still invalidates.

        This is the case the contract named in 2.4 and could not actually
        catch before the amendment: the new deploy has no evidence id, so
        evidence_version is untouched.  world_version is what refuses.
        """
        proposal = self._show()
        approval = self._approve(proposal)

        self._append_deploy("dp-0043")

        with self.assertRaises(gate.GateRefused) as caught:
            self._release()

        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)
        self.assertFalse(os.path.exists(os.path.join(self.run, "release.json")))

        last = self._log_events()[-1]
        self.assertEqual(last["reason"], "fingerprint_changed")
        self.assertEqual(last["approved_fingerprint"], approval["fingerprint"])
        # The deploy list moved and the cited evidence did not: this is
        # precisely the gap C-001 closed, and the log says so.
        self.assertEqual(last["changed"], ["world"])
        self.assertEqual(last["current_evidence_version"], proposal["evidence_version"])
        self.assertNotEqual(last["current_world_version"], proposal["world_version"])

    def test_release_still_allowed_after_an_uncited_log_line_is_appended(self):
        """C-001, requirement 2: ordinary log noise must not expire approvals.

        The rejected fix -- a whole-file digest over every source -- would
        refuse here.  A live service appends log lines continuously, so that
        gate would refuse every approval it was ever given, and people would
        learn to route around it.  Releasing here is the point.
        """
        proposal = self._show()
        self._approve(proposal)

        self._append_log_line(
            {
                "ts": "2026-12-14T18:34:30Z",
                "level": "info",
                "service": "api",
                "msg": "health check ok",
                "fields": {},
            }
        )
        self._append_log_line(
            {
                "ts": "2026-12-14T18:34:40Z",
                "level": "info",
                "service": "api",
                "msg": "request complete",
                "fields": {"status": 200},
            }
        )

        record = self._release()
        self.assertTrue(record["released"])
        self.assertEqual(record["fingerprint"], proposal["fingerprint"])
        self.assertEqual(record["evidence_version"], proposal["evidence_version"])
        self.assertEqual(record["world_version"], proposal["world_version"])

    def test_the_two_versions_catch_different_things(self):
        # Stated as one assertion so the split C-001 introduced is pinned:
        # a cited line moves `evidence`, a new deploy moves `world`.
        self._approve(self._show())
        self._rewrite_log_line(3, json.dumps({"ts": "2026-12-14T18:30:02Z", "msg": "edited"}))
        self._append_deploy("dp-0043")
        with self.assertRaises(gate.GateRefused):
            self._release()
        self.assertEqual(self._log_events()[-1]["changed"], ["evidence", "world"])

    def test_recovery_is_a_fresh_proposal_and_a_fresh_approval(self):
        # CONTRACT 6: "Recovery is a fresh collection, a fresh proposal and a
        # fresh approval, all recorded."  The old approval stays refused; a new
        # one over the new state releases.
        self._approve(self._show())
        self._rewrite_log_line(3, json.dumps({"ts": "2026-12-14T18:30:02Z", "msg": "edited"}))
        with self.assertRaises(gate.GateRefused):
            self._release()

        # Re-collect: the evidence record is rewritten to the bytes now on
        # disk, as a fresh collection would have recorded them.
        from agent.fingerprint import sha256_text

        path = os.path.join(self.run, "evidence.json")
        with open(path, encoding="utf-8") as handle:
            evidence = json.load(handle)
        line = json.dumps({"ts": "2026-12-14T18:30:02Z", "msg": "edited"})
        for record in evidence:
            if record["evidence_id"] == "ev-0002":
                record["content"] = line
                record["sha256"] = sha256_text(line)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(evidence, handle)

        later = T0 + timedelta(minutes=40)
        fresh = gate.show(RUN_ID, root=self.root, now=later)
        self.assertNotEqual(fresh["fingerprint"], self._log_events()[0]["fingerprint"])
        self._approve(fresh, now=later + timedelta(minutes=1))
        record = self._release(now=later + timedelta(minutes=2))
        self.assertTrue(record["released"])
        self.assertEqual(record["approval_id"], "ap-0002")


class GateLogTests(GateCase):
    def test_log_is_append_only_jsonl(self):
        proposal = self._show()
        # One refusal in the middle, so the log has to carry both outcomes.
        with self.assertRaises(gate.GateRefused):
            self._approve(proposal, answers=["A. T", "0" * 12, "s", "APPROVE"])
        self._approve(proposal)
        self._release()

        path = os.path.join(self.root, gate.GATE_LOG)
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        self.assertEqual(
            [json.loads(line)["event"] for line in lines],
            ["show", "refused", "approve", "release"],
        )
        for line in lines:
            self.assertTrue(line.startswith("{") and line.endswith("}"))
            json.loads(line)

    def test_every_entry_is_timestamped_in_contract_format(self):
        self._approve(self._show())
        for event in self._log_events():
            self.assertRegex(event["at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_earlier_entries_are_never_rewritten(self):
        self._show()
        with open(os.path.join(self.root, gate.GATE_LOG), encoding="utf-8") as handle:
            first = handle.read()
        self._approve(gate.show(RUN_ID, root=self.root, now=T0 + timedelta(seconds=30)))
        with open(os.path.join(self.root, gate.GATE_LOG), encoding="utf-8") as handle:
            self.assertTrue(handle.read().startswith(first))


class ExitCodeTests(GateCase):
    """CONTRACT 3.5: 0 success, 1 partial, 2 refused, 3 not ready, 4 check failed.

    Every call goes through :meth:`_main`, which injects the same simulated
    clock the rest of this file uses.  Before 2026-12-16 these called
    ``gate.main`` directly, and ``main`` was the one entry point with no clock
    seam, so the whole class ran against the real wall clock while asserting
    on a fixture whose approval expires at a fixed instant.  It passed for
    thirty minutes and then became a dated test.  Routing through ``_main``
    is what keeps that from coming back: there is no longer a call here that
    *could* read the real clock.
    """

    def setUp(self):
        super().setUp()
        self._saved_root = gate.PROJECT_ROOT
        gate.PROJECT_ROOT = self.root
        self.addCleanup(setattr, gate, "PROJECT_ROOT", self._saved_root)
        self._saved_stderr, self._saved_stdout = sys.stderr, sys.stdout
        sys.stderr, sys.stdout = io.StringIO(), io.StringIO()
        self.addCleanup(self._restore)

    def _restore(self):
        sys.stderr, sys.stdout = self._saved_stderr, self._saved_stdout

    def _main(self, argv, now=None):
        """gate.main on the simulated clock, never the real one."""
        return gate.main(argv, now=T0 + timedelta(minutes=5) if now is None else now)

    def test_show_returns_zero(self):
        self.assertEqual(self._main(["show", RUN_ID]), gate.EXIT_OK)

    def test_show_returns_four_on_a_broken_citation(self):
        self._rewrite_log_line(3, "{}")
        self.assertEqual(self._main(["show", RUN_ID]), gate.EXIT_CHECK_FAILED)

    def test_release_returns_three_before_any_approval(self):
        self._main(["show", RUN_ID])
        self.assertEqual(self._main(["release", RUN_ID]), gate.EXIT_NOT_READY)

    def test_release_returns_zero_then_two_after_tampering(self):
        # Still proves exactly what it did before: a clean release succeeds,
        # and the same command refuses once a cited line is changed under it.
        # The only difference is that both calls happen at a stated instant
        # inside the approval window instead of at whatever time the suite is
        # run -- so a failure here now means the gate is wrong, which is what
        # a test is for.
        proposal = self._show()
        approval = self._approve(proposal)
        within = gate.parse_iso(approval["window_expires_at"]) - timedelta(minutes=1)

        self.assertEqual(self._main(["release", RUN_ID], now=within), gate.EXIT_OK)
        self.assertTrue(os.path.exists(os.path.join(self.run, "release.json")))

        self._rewrite_log_line(3, "{}")
        self.assertEqual(self._main(["release", RUN_ID], now=within), gate.EXIT_REFUSED)
        # The refusal is the fingerprint, not the clock: assert on the reason
        # so this can never pass for the wrong cause again.
        self.assertEqual(self._log_events()[-1]["reason"], "fingerprint_changed")

    def test_release_returns_two_once_the_window_closes(self):
        # The behaviour that used to leak in by accident, now asserted on
        # purpose and at a stated time.
        proposal = self._show()
        approval = self._approve(proposal)
        after = gate.parse_iso(approval["window_expires_at"]) + timedelta(seconds=1)
        self.assertEqual(self._main(["release", RUN_ID], now=after), gate.EXIT_REFUSED)
        self.assertEqual(self._log_events()[-1]["reason"], "window_expired")

    def test_unknown_run_id_is_not_ready(self):
        self.assertEqual(self._main(["show", "no-such-run"]), gate.EXIT_NOT_READY)

    def test_usage_error_is_not_ready(self):
        self.assertEqual(self._main([]), gate.EXIT_NOT_READY)
        self.assertEqual(self._main(["dance", RUN_ID]), gate.EXIT_NOT_READY)

    def test_main_defaults_to_the_real_clock(self):
        # The seam must not change the CLI's observable behaviour: omitting
        # now= still works and still returns 0 for a command that does not
        # consult a window.
        self.assertEqual(gate.main(["show", RUN_ID]), gate.EXIT_OK)


#: The preserved failing run (C-004).  It is cited evidence: these tests copy
#: it and never write to it, and `test_the_preserved_run_is_not_modified`
#: enforces that.
PRESERVED_RUN = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "evidence", "runs", "demo-integration",
)


class ActionGroundednessTests(GateCase):
    """C-004: an action must name something the run actually observed.

    The hole this closes: a proposal can cite real evidence, pass every check
    in the system, and still ask a person to revert a deploy that is not
    there.  The preserved run at ``evidence/runs/demo-integration`` did
    exactly that -- all four citations verified -- and the gate accepted it.

    The check is existence only.  Reverting ``dp-0001`` would pass every test
    in this class and still be the wrong fix; that judgement belongs to the
    person at the gate, and none of these tests asserts otherwise.
    """

    def _set_action(self, **action):
        self._edit_draft(action=action)

    def _show_expecting_refusal(self):
        with self.assertRaises(gate.GateRefused) as caught:
            self._show()
        return caught.exception

    # -- required test 1 --------------------------------------------------

    def test_a_deploy_id_absent_from_deploys_json_is_refused(self):
        self._set_action(name="revert_deploy", target="dp-9999", params={})
        refused = self._show_expecting_refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertEqual(self._log_events()[-1]["reason"], "action_not_grounded")
        self.assertEqual(self._log_events()[-1]["target"], "dp-9999")
        # Refused before anything was built: no proposal reaches a person.
        self.assertFalse(os.path.exists(os.path.join(self.run, "proposal.json")))

    # -- required test 2 --------------------------------------------------

    def test_a_deploy_id_present_in_deploys_json_is_allowed(self):
        self._set_action(name="revert_deploy", target="dp-0042", params={})
        proposal = self._show()
        self.assertEqual(proposal["action"]["target"], "dp-0042")
        event = self._log_events()[-1]
        self.assertEqual(event["event"], "show")
        self.assertEqual(event["action_grounded_in"], "deploys/deploys.json (deploy_id)")

    # -- required test 3 --------------------------------------------------

    def test_the_refusal_names_the_target_and_the_sources_searched(self):
        self._set_action(name="revert_deploy", target="dp-9999", params={})
        reason = self._show_expecting_refusal().reason

        self.assertIn("dp-9999", reason)
        for source in (
            "deploys/deploys.json",
            "logs/*.log",
            "traces/*.json",
        ):
            self.assertIn(source, reason)
        # It also says what *is* there, which is what makes the refusal
        # actionable rather than merely correct.
        self.assertIn("dp-0042", reason)

    # -- required test 4 --------------------------------------------------

    def test_the_preserved_failing_run_is_refused(self):
        """``evidence/runs/demo-integration`` proposes reverting dp-0007.

        The scenario has dp-0001, dp-0002 and dp-0003 and no dp-0007.  Before
        C-004 the gate built and fingerprinted a proposal for it.
        """
        root, run = self._new_root(source=PRESERVED_RUN, run_id="demo-integration")

        with self.assertRaises(gate.GateRefused) as caught:
            gate.show("demo-integration", root=root, now=T0)

        refused = caught.exception
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertEqual(refused.detail["target"], "dp-0007")
        self.assertIn("dp-0007", refused.reason)
        # The deploys that do exist are named, including dp-0002, which the
        # preserved note records as the real cause.
        self.assertIn("dp-0002", refused.reason)
        self.assertFalse(os.path.exists(os.path.join(run, "release.json")))

    def test_the_preserved_run_fails_groundedness_not_citations(self):
        """The distinction the whole change rests on.

        If this run failed the citation check instead, C-004 would be
        unnecessary and the gate would already have caught it.  It does not:
        every citation genuinely resolves, which is exactly why the hole was
        invisible.
        """
        root, run = self._new_root(source=PRESERVED_RUN, run_id="demo-integration")
        with open(os.path.join(run, "claims.json"), encoding="utf-8") as handle:
            claims = json.load(handle)
        with open(os.path.join(run, "evidence.json"), encoding="utf-8") as handle:
            evidence = json.load(handle)

        checked = checker.verify(claims, evidence, root=run)
        self.assertTrue(checked)
        for claim in checked:
            self.assertEqual(
                claim["citation_status"],
                checker.VERIFIED,
                "the preserved run's citations really do resolve",
            )

        with self.assertRaises(gate.GateRefused):
            gate.show("demo-integration", root=root, now=T0)
        self.assertEqual(self._read_log(root)[-1]["reason"], "action_not_grounded")

    def test_the_preserved_run_is_not_modified(self):
        """It is cited evidence (C-004, packet/audit-note.md): never written to."""
        before = self._snapshot(PRESERVED_RUN)
        root, _run = self._new_root(source=PRESERVED_RUN, run_id="demo-integration")
        with self.assertRaises(gate.GateRefused):
            gate.show("demo-integration", root=root, now=T0)
        self.assertEqual(self._snapshot(PRESERVED_RUN), before)

    # -- required test 5 --------------------------------------------------

    def test_a_service_target_present_in_the_logs_is_allowed_and_one_absent_is_refused(self):
        # Present: the fixture's logs carry service "api".
        self._set_action(name="restart_worker", target="api", params={})
        proposal = self._show()
        self.assertEqual(proposal["action"]["target"], "api")
        self.assertEqual(
            self._log_events()[-1]["action_grounded_in"], "logs/*.log (service)"
        )

        # Absent: nothing in this run ever mentions "billing".
        root, _run = self._new_root()
        self.root, self.run = root, _run
        self._set_action(name="restart_worker", target="billing", params={})
        refused = self._show_expecting_refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertIn("billing", refused.reason)

    def test_a_service_known_only_from_a_span_is_allowed(self):
        # C-004 names attrs.service as a source in its own right: a service
        # can appear in a trace without having written a log line the run
        # collected.
        path = os.path.join(self.run, "traces", "7f3a1c2b.json")
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        doc["spans"][0]["attrs"]["service"] = "checkout"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(doc, handle)
        # The edited span is not cited (cl-001 cites span b2), so citations
        # still verify and the groundedness check is what decides.
        self._set_action(name="restart_worker", target="checkout", params={})
        proposal = self._show()
        self.assertEqual(
            self._log_events()[-1]["action_grounded_in"], "traces/*.json (attrs.service)"
        )
        self.assertEqual(proposal["action"]["target"], "checkout")

    # -- unclassifiable and malformed targets -----------------------------

    def test_an_unrecognised_target_shape_is_refused(self):
        # The deliberate choice: fail closed.  "svc://cluster-7/pod-3" is not
        # a deploy id and not a known service, and the code cannot say what
        # it is.  Refusing costs a re-collection; allowing it would reopen
        # the hole for any plausible-looking invented identifier.
        self._set_action(name="restart_worker", target="svc://cluster-7/pod-3", params={})
        refused = self._show_expecting_refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertIn("svc://cluster-7/pod-3", refused.reason)

    def test_a_missing_target_is_refused(self):
        self._set_action(name="restart_worker", params={})
        self.assertEqual(
            self._show_expecting_refusal().exit_code, gate.EXIT_CHECK_FAILED
        )

    def test_an_empty_target_is_refused(self):
        self._set_action(name="restart_worker", target="   ", params={})
        self.assertEqual(
            self._show_expecting_refusal().exit_code, gate.EXIT_CHECK_FAILED
        )

    def test_a_non_string_target_is_refused(self):
        self._set_action(name="restart_worker", target=7, params={})
        self.assertEqual(
            self._show_expecting_refusal().exit_code, gate.EXIT_CHECK_FAILED
        )

    def test_a_near_miss_is_refused(self):
        # Substring and case are not matches: "dp-004" is not "dp-0042".
        for target in ("dp-004", "DP-0042", "dp-0042 ", "ap"):
            with self.subTest(target=target):
                root, run = self._new_root()
                self.root, self.run = root, run
                self._set_action(name="revert_deploy", target=target, params={})
                self.assertEqual(
                    self._show_expecting_refusal().exit_code, gate.EXIT_CHECK_FAILED
                )

    # -- the boundary C-004 draws -----------------------------------------

    def test_existence_is_checked_but_correctness_is_not(self):
        # dp-0042 is the deploy that *introduced* the cache in this fixture;
        # reverting it may well be wrong.  The gate must still allow it
        # through to the person, because judging that is their job and this
        # check is explicitly not allowed to make it.
        self._set_action(name="revert_deploy", target="dp-0042", params={})
        self.assertTrue(self._show()["fingerprint"])

    def test_the_target_must_match_the_kind_the_action_declares(self):
        """C-008 reverses C-004 here, deliberately.

        C-004 allowed ``revert_deploy api`` through on the grounds that
        judging the pairing was correctness.  C-008 draws a narrower line: a
        rollback must reference an actual deployment id.  "api" is a real
        service, and reverting it is not a thing that can happen.
        """
        self._set_action(name="revert_deploy", target="api", params={})
        refused = self._show_expecting_refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertEqual(refused.detail["required_kind"], gate.TARGET_DEPLOY)

    # -- helpers ----------------------------------------------------------

    @staticmethod
    def _snapshot(folder):
        out = {}
        for base, _dirs, files in os.walk(folder):
            for name in files:
                path = os.path.join(base, name)
                with open(path, "rb") as handle:
                    out[os.path.relpath(path, folder)] = hashlib.sha256(
                        handle.read()
                    ).hexdigest()
        return out

    @staticmethod
    def _read_log(root):
        with open(os.path.join(root, gate.GATE_LOG), encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]


class ActionTypeMatchingTests(GateCase):
    """C-008 change 2: the target must be the *kind* the action declares.

    This narrows C-004, which accepted a target found in any inventory.  The
    line C-008 draws is type-matching, not correctness: a rollback must
    reference an actual deployment id.  Whether rolling back *that* deployment
    is the right decision stays with the person at the gate, and
    `test_a_well_typed_but_questionable_action_is_still_allowed` holds that
    line from the other side.
    """

    def _set_action(self, **action):
        self._edit_draft(action=action)

    def _refusal(self):
        with self.assertRaises(gate.GateRefused) as caught:
            self._show()
        return caught.exception

    def test_revert_deploy_pointed_at_a_service_is_refused(self):
        # "api" genuinely exists -- it is in the logs and in a span -- and is
        # still not a thing that can be reverted.
        self.assertIn("api", checker.log_services(self.run))
        self._set_action(name="revert_deploy", target="api", params={})
        refused = self._refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertEqual(refused.detail["required_kind"], gate.TARGET_DEPLOY)
        self.assertIn("api", refused.reason)
        self.assertIn("deploy", refused.reason)

    def test_restart_worker_pointed_at_a_deploy_id_is_refused(self):
        # dp-0042 genuinely exists in deploys.json and is still not a service
        # you can restart.
        self.assertIn("dp-0042", checker.deploy_ids(self.run))
        self._set_action(name="restart_worker", target="dp-0042", params={})
        refused = self._refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertEqual(refused.detail["required_kind"], gate.TARGET_SERVICE)
        self.assertIn("dp-0042", refused.reason)

    def test_revert_deploy_pointed_at_a_real_deploy_id_is_allowed(self):
        self._set_action(name="revert_deploy", target="dp-0042", params={})
        proposal = self._show()
        self.assertEqual(proposal["action"]["target"], "dp-0042")
        self.assertEqual(
            self._log_events()[-1]["action_grounded_in"],
            "deploys/deploys.json (deploy_id)",
        )

    def test_restart_worker_pointed_at_a_real_service_is_allowed(self):
        self._set_action(name="restart_worker", target="worker-1", params={})
        self.assertTrue(self._show()["fingerprint"])

    def test_an_unmapped_action_name_is_refused(self):
        # The deliberate choice: absent from ACTION_TARGET_KIND means denied,
        # the same way policy.ALLOW_LIST denies an undeclared tool.  The
        # target here is a perfectly real service; the action is what is
        # undeclared.
        self.assertNotIn("drain_node", gate.ACTION_TARGET_KIND)
        self._set_action(name="drain_node", target="api", params={})
        refused = self._refusal()
        self.assertEqual(refused.exit_code, gate.EXIT_CHECK_FAILED)
        self.assertIn("drain_node", refused.reason)
        # The refusal names what *is* declared, so the fix is obvious.
        for declared in gate.ACTION_TARGET_KIND:
            self.assertIn(declared, refused.reason)

    def test_the_mapping_is_data_and_covers_the_actions_in_use(self):
        # Small, explicit and checkable by eye, like policy.ALLOW_LIST.
        self.assertEqual(
            gate.ACTION_TARGET_KIND,
            {"revert_deploy": gate.TARGET_DEPLOY, "restart_worker": gate.TARGET_SERVICE},
        )

    def test_a_well_typed_but_questionable_action_is_still_allowed(self):
        # dp-0042 is the deploy that introduced the cache in this fixture.
        # Reverting it may be exactly the wrong move.  The gate still shows
        # it, because that judgement is the human's and C-008 does not take
        # it away.
        self._set_action(name="revert_deploy", target="dp-0042", params={})
        self.assertTrue(self._show()["fingerprint"])


class ReleaseRegroundingTests(GateCase):
    """C-008 change 1: the target is re-validated at release, not only at show.

    C-004 checked only at ``show``.  A deploy target was still covered at
    release because ``world_version`` tracks the deploy list, but a *service*
    that disappears between approval and release moved no version and was
    covered by nothing.
    """

    def _set_action(self, **action):
        self._edit_draft(action=action)

    def test_a_service_that_vanishes_between_approval_and_release_refuses(self):
        self._set_action(name="restart_worker", target="worker-1", params={})
        proposal = self._show()
        self._approve(proposal)

        # worker-1 goes away.  It is not cited by any claim and it is not a
        # deploy, so neither evidence_version nor world_version moves: the
        # fingerprint still matches and only the re-grounding can catch it.
        os.remove(os.path.join(self.run, "logs", "worker-1.log"))

        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        refused = caught.exception

        self.assertEqual(refused.exit_code, gate.EXIT_REFUSED)
        self.assertIn("worker-1", refused.reason)
        self.assertIn("fresh approval is required", refused.reason)
        # Not "try again" -- the approval is void.
        self.assertNotIn("retry", refused.reason.lower())
        self.assertFalse(os.path.exists(os.path.join(self.run, "release.json")))

        event = self._log_events()[-1]
        self.assertEqual(event["reason"], "action_not_grounded")
        self.assertEqual(event["step"], "release")
        self.assertEqual(event["target"], "worker-1")

    def test_the_fingerprint_alone_would_not_have_caught_a_vanished_service(self):
        """The precise gap C-008 closes, demonstrated rather than asserted."""
        self._set_action(name="restart_worker", target="worker-1", params={})
        proposal = self._show()
        self._approve(proposal)
        os.remove(os.path.join(self.run, "logs", "worker-1.log"))

        # Recompute exactly what release compares: both versions are
        # unchanged, so the fingerprint check passes and would have released.
        _folder, draft, _ev, _cl, _cited, version, world = gate._recompute(
            RUN_ID, self.root
        )
        self.assertEqual(version, proposal["evidence_version"])
        self.assertEqual(world, proposal["world_version"])
        from agent.fingerprint import fingerprint as _fp

        self.assertEqual(
            _fp(draft["diagnosis"], draft["action"], version, world),
            proposal["fingerprint"],
        )
        # And yet release refuses, because of the new check.
        with self.assertRaises(gate.GateRefused):
            self._release()

    def test_a_vanished_deploy_is_caught_by_world_version_first(self):
        """Which check fires first for a deploy, recorded deliberately.

        ``world_version`` covers the whole deploy list, so a deploy that
        disappears moves the fingerprint and is refused as drift *before* the
        re-grounding runs.  The re-grounding is a backstop for it, not the
        primary detector -- that is why it sits after the fingerprint
        comparison.
        """
        self._set_action(name="revert_deploy", target="dp-0042", params={})
        proposal = self._show()
        self._approve(proposal)

        path = os.path.join(self.run, "deploys", "deploys.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([], handle)

        with self.assertRaises(gate.GateRefused) as caught:
            self._release()
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

        event = self._log_events()[-1]
        self.assertEqual(event["reason"], "fingerprint_changed")
        self.assertIn("world", event["changed"])

        # The re-grounding would also have caught it, had it got that far.
        with self.assertRaises(gate.GateRefused) as direct:
            gate._check_action_grounded(
                {"name": "revert_deploy", "target": "dp-0042"},
                self.run,
                stage="release",
            )
        self.assertIn("fresh approval is required", direct.exception.reason)

    def test_release_still_succeeds_when_the_target_is_still_there(self):
        self._set_action(name="restart_worker", target="worker-1", params={})
        self._approve(self._show())
        record = self._release()
        self.assertTrue(record["released"])
        self.assertEqual(record["action_grounded_in"], "logs/*.log (service)")

    def test_an_unrelated_service_disappearing_does_not_refuse(self):
        # Only the target is re-validated.  Churn elsewhere in the world is
        # not the gate's business, and refusing on it would be the
        # always-refuses failure mode C-001 rejected.
        self._set_action(name="restart_worker", target="worker-1", params={})
        self._approve(self._show())
        with open(os.path.join(self.run, "logs", "ghost.log"), "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": "2026-12-14T18:30:00Z", "service": "ghost"}) + "\n")
        self.assertTrue(self._release()["released"])


class ClockIndependenceTests(GateCase):
    """CONTRACT 0.5: the suite's verdict must not depend on the day it runs.

    Added 2026-12-16, after a test that passed when it was written went red
    two days later for no reason anyone chose.  Nothing had changed in the
    gate; a fixture's approval window had simply been overtaken by the real
    clock, because ``gate.main`` was the one entry point without a ``now=``
    seam.  The grader runs this suite on a date nobody here picked, and a
    suite that reports a verdict based on the calendar is evidence that has
    silently stopped meaning what it says.

    So the whole show -> approve -> release cycle is run at instants scattered
    across years, including through the CLI, and the outcome must be
    identical every time.
    """

    #: Offsets from the fixture's own built_at, including the grader's likely
    #: window and dates far outside it in both directions.
    OFFSETS = [
        ("the day it was written", timedelta(0)),
        ("four days later, when it is graded", timedelta(days=4)),
        ("ninety days later", timedelta(days=90)),
        ("five years later", timedelta(days=365 * 5)),
        ("a year before the fixture was written", timedelta(days=-365)),
    ]

    def _cycle(self, at, root, run):
        """One full show -> approve -> release, entirely on a simulated clock."""
        proposal = gate.show(RUN_ID, root=root, now=at)
        approval = gate.approve(
            RUN_ID,
            root=root,
            now=at + timedelta(minutes=2),
            stdin=FakeTTY(
                [
                    "A. Thankachan",
                    proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN],
                    "approved in a test, at a stated instant",
                    "APPROVE",
                ]
            ),
            stdout=io.StringIO(),
        )
        record = gate.release(RUN_ID, root=root, now=at + timedelta(minutes=5))
        return proposal, approval, record

    def test_the_whole_cycle_is_unchanged_at_any_simulated_date(self):
        reference = None
        for label, offset in self.OFFSETS:
            with self.subTest(label):
                root, run = self._new_root()
                proposal, approval, record = self._cycle(T0 + offset, root, run)

                self.assertTrue(record["released"])
                self.assertEqual(record["fingerprint"], proposal["fingerprint"])
                self.assertEqual(approval["fingerprint"], proposal["fingerprint"])

                # The fingerprint is a function of the evidence and the
                # action, never of when the cycle ran.  If a timestamp ever
                # leaks into it, every one of these dates produces a
                # different digest and this assertion says so.
                if reference is None:
                    reference = proposal["fingerprint"]
                else:
                    self.assertEqual(proposal["fingerprint"], reference)

    def test_the_cli_cycle_is_unchanged_ninety_days_later(self):
        # The specific hole that was open: the CLI path.  Had this existed on
        # 2026-12-14 it would have failed that same afternoon.
        saved = gate.PROJECT_ROOT
        self.addCleanup(setattr, gate, "PROJECT_ROOT", saved)
        saved_out, saved_err = sys.stdout, sys.stderr
        self.addCleanup(lambda: (setattr(sys, "stdout", saved_out),
                                 setattr(sys, "stderr", saved_err)))

        for label, offset in (("today", timedelta(0)), ("ninety days later", timedelta(days=90))):
            with self.subTest(label):
                root, run = self._new_root()
                gate.PROJECT_ROOT = root
                sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
                at = T0 + offset
                proposal, _approval, _record = self._cycle(at, root, run)
                del proposal
                # release through the CLI, a second time, still inside the
                # window: the command is idempotent and must still return 0.
                self.assertEqual(
                    gate.main(["release", RUN_ID], now=at + timedelta(minutes=6)),
                    gate.EXIT_OK,
                )

    def test_a_window_is_measured_from_the_proposal_not_from_today(self):
        # The window is a duration, not a date.  Thirty-one simulated minutes
        # after a proposal built in 2031 must refuse exactly as it would for
        # one built today.
        far = T0 + timedelta(days=365 * 5)
        root, run = self._new_root()
        proposal = gate.show(RUN_ID, root=root, now=far)
        del proposal
        with self.assertRaises(gate.GateRefused) as caught:
            gate.approve(
                RUN_ID,
                root=root,
                now=far + timedelta(minutes=30, seconds=1),
                stdin=FakeTTY(["A", "0" * 12, "s", "APPROVE"]),
                stdout=io.StringIO(),
            )
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)

    def test_no_gate_function_reads_the_real_clock_when_now_is_given(self):
        # A structural guard rather than a behavioural one: if someone adds a
        # utcnow() call inside show/approve/release, every timestamp they
        # write stops matching the injected instant and this fails.
        at = T0 + timedelta(days=90)
        root, run = self._new_root()
        del run
        proposal, approval, record = self._cycle(at, root, root)
        self.assertEqual(proposal["built_at"], gate.iso(at))
        self.assertEqual(approval["approved_at"], gate.iso(at + timedelta(minutes=2)))
        self.assertEqual(record["released_at"], gate.iso(at + timedelta(minutes=5)))
        for event in self._read_log(root):
            self.assertTrue(
                event["at"].startswith(gate.iso(at)[:8]),
                "gate log entry %r was not written on the simulated clock" % event,
            )

    @staticmethod
    def _read_log(root):
        path = os.path.join(root, gate.GATE_LOG)
        with open(path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]


class TimestampTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(gate.parse_iso(gate.iso(T0)), T0)

    def test_naive_datetimes_are_read_as_utc(self):
        naive = datetime(2026, 12, 14, 18, 31, 0)
        self.assertEqual(gate.iso(naive), "2026-12-14T18:31:00Z")

    def test_non_utc_is_converted(self):
        eastern = T0.astimezone(timezone(timedelta(hours=-5)))
        self.assertEqual(gate.iso(eastern), "2026-12-14T18:31:00Z")

    def test_fractional_seconds_are_accepted(self):
        self.assertEqual(
            gate.parse_iso("2026-12-14T18:31:00.500000Z"),
            T0.replace(microsecond=500000),
        )

    def test_a_timestamp_without_z_is_refused(self):
        with self.assertRaises(ValueError):
            gate.parse_iso("2026-12-14T18:31:00")


if __name__ == "__main__":
    unittest.main()
