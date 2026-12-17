"""Tests for tracecase/changedemo.py -- the CONTRACT 6 fault injector.

The tool's whole job is to break one thing on purpose so that the gate's
refusal can be *observed*.  That makes its own correctness unusually load
bearing: a fault injector that quietly changes nothing turns a demonstration
into theatre, and one that cannot put the evidence back destroys the run it
was meant to exercise.  So the tests here check both halves -- that the plant
really moves the fingerprint, and that the restore really returns the original
bytes -- and they check the one thing the tool must never do, which is edit
the stored EvidenceRecord alongside the source file.

Everything runs against a temporary project root.  ``TheToolMustNotTouchTheRealTree``
is the belt-and-braces check: a bug that let ``root`` default to the repository
would write into preserved evidence, and that has already happened once in this
project (C-012), so it is tested rather than trusted.
"""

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
from tests import runfixture  # noqa: E402
from tracecase import changedemo  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
FIXTURE = os.path.join(HERE, "fixtures_gate", "sample-run")
RUN_ID = "2026-12-14T18-30-00Z-live"
T0 = datetime(2026, 12, 14, 18, 31, 0, tzinfo=timezone.utc)

#: The preserved live run.  It cites a trace span and a deploy event and no
#: log line at all, which is exactly why the fallback branch exists.
LIVE_RUN = "dev-stale-cache-01-live-06"
LIVE_FIXTURE = os.path.join(PROJECT_ROOT, "evidence", "runs", LIVE_RUN)


def _snapshot():
    """The real tree as it stands at import time, before any test runs."""
    store = os.path.join(PROJECT_ROOT, "evidence", "controlled-failure")
    return {
        "run_digest": tree_digest(LIVE_FIXTURE) if os.path.isdir(LIVE_FIXTURE) else None,
        "store_digest": tree_digest(store) if os.path.isdir(store) else None,
        "planted": os.path.exists(
            os.path.join(store, LIVE_RUN, "plant.json")
        ),
    }


class FakeTTY(io.StringIO):
    def __init__(self, answers):
        super().__init__("".join(a + "\n" for a in answers))

    def isatty(self):
        return True


def tree_digest(folder):
    """sha256 of every file under a folder, path included.  Byte level."""
    import hashlib

    digest = hashlib.sha256()
    for base, dirs, files in os.walk(folder):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(base, name)
            digest.update(os.path.relpath(path, folder).encode("utf-8"))
            with open(path, "rb") as handle:
                digest.update(handle.read())
    return digest.hexdigest()


_AT_IMPORT = _snapshot()


class DemoCase(unittest.TestCase):
    source = FIXTURE
    run_id = RUN_ID

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-demo-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.run = os.path.join(self.root, "evidence", "runs", self.run_id)
        os.makedirs(os.path.dirname(self.run))
        runfixture.copy_run(self.source, self.run, os.path.basename(self.source))
        self.out = io.StringIO()
        gate.show(self.run_id, root=self.root, now=T0)

    def plant(self, **kw):
        return changedemo.plant(self.run_id, root=self.root, **kw)

    def approve(self, now=None):
        with open(os.path.join(self.run, gate.PROPOSAL_FILE)) as handle:
            proposal = json.load(handle)
        return gate.approve(
            self.run_id,
            root=self.root,
            now=T0 + timedelta(minutes=2) if now is None else now,
            stdin=FakeTTY(
                [
                    "Priya Raman",
                    proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN],
                    "Reviewed the cited lines; accepting as a bounded mitigation.",
                    gate.APPROVE_WORD,
                ]
            ),
            stdout=self.out,
        )


# ---------------------------------------------------------------------------
# reading changes nothing
# ---------------------------------------------------------------------------


class StatusIsReadOnly(DemoCase):
    def test_status_leaves_every_byte_of_the_run_alone(self):
        before = tree_digest(self.run)
        changedemo.status(self.run_id, self.root)
        self.assertEqual(before, tree_digest(self.run))

    def test_status_does_not_create_the_store(self):
        changedemo.status(self.run_id, self.root)
        self.assertFalse(os.path.exists(changedemo._store(self.run_id, self.root)))

    def test_status_reports_a_match_before_anything_is_planted(self):
        data = changedemo.status(self.run_id, self.root)
        self.assertTrue(data["matches"])
        self.assertFalse(data["planted"])
        self.assertEqual(data["approved_fingerprint"], data["live_fingerprint"])

    def test_every_citation_is_verified_before_the_plant(self):
        data = changedemo.status(self.run_id, self.root)
        self.assertTrue(data["citations"])
        for item in data["citations"]:
            self.assertEqual(item["status"], checker.VERIFIED, item)


# ---------------------------------------------------------------------------
# the plant
# ---------------------------------------------------------------------------


class PlantingMovesTheFingerprint(DemoCase):
    def test_the_fingerprint_changes(self):
        record = self.plant()
        self.assertNotEqual(record["fingerprint_before"], record["fingerprint_after"])

    def test_the_evidence_version_is_what_moved(self):
        record = self.plant()
        self.assertNotEqual(
            record["evidence_version_before"], record["evidence_version_after"]
        )

    def test_the_file_on_disk_really_changed(self):
        record = self.plant()
        self.assertNotEqual(record["file_sha256_before"], record["file_sha256_after"])
        path = os.path.join(self.run, *record["file"].split("/"))
        with open(path, encoding="utf-8") as handle:
            self.assertIn(changedemo.MARKER, handle.read())

    def test_the_target_is_a_cited_log_line_when_the_run_has_one(self):
        record = self.plant()
        self.assertEqual(record["target"]["kind"], "log_line")
        self.assertEqual(record["target"]["selection_rule"], "cited log_line")

    def test_the_stored_evidence_record_is_not_edited(self):
        """The frozen sha256 must stay frozen, or the gate sees nothing."""
        path = os.path.join(self.run, "evidence.json")
        with open(path, "rb") as handle:
            before = handle.read()
        self.plant()
        with open(path, "rb") as handle:
            self.assertEqual(before, handle.read())

    def test_the_citation_goes_mismatched(self):
        record = self.plant()
        target = record["target"]["evidence_id"]
        data = changedemo.status(self.run_id, self.root)
        statuses = {c["evidence_id"]: c["status"] for c in data["citations"]}
        self.assertEqual(statuses[target], checker.MISMATCHED)

    def test_the_other_citations_are_untouched(self):
        record = self.plant()
        target = record["target"]["evidence_id"]
        data = changedemo.status(self.run_id, self.root)
        for item in data["citations"]:
            if item["evidence_id"] != target:
                self.assertEqual(item["status"], checker.VERIFIED, item)

    def test_the_proposal_is_not_rewritten(self):
        path = os.path.join(self.run, gate.PROPOSAL_FILE)
        with open(path, "rb") as handle:
            before = handle.read()
        self.plant()
        with open(path, "rb") as handle:
            self.assertEqual(before, handle.read())

    def test_planting_twice_is_refused(self):
        self.plant()
        with self.assertRaises(changedemo.ChangeDemoError) as caught:
            self.plant()
        self.assertIn("already planted", str(caught.exception))

    def test_a_pristine_copy_of_every_source_is_kept(self):
        record = self.plant()
        before = os.path.join(changedemo._store(self.run_id, self.root), changedemo.BEFORE_DIR)
        for item in record["copied"]:
            self.assertTrue(os.path.exists(os.path.join(before, *item["path"].split("/"))))

    def test_the_copy_predates_the_change(self):
        record = self.plant()
        before = os.path.join(changedemo._store(self.run_id, self.root), changedemo.BEFORE_DIR)
        path = os.path.join(before, *record["file"].split("/"))
        with open(path, encoding="utf-8") as handle:
            self.assertNotIn(changedemo.MARKER, handle.read())


class ChoosingTheTarget(DemoCase):
    def test_an_explicit_evidence_id_is_honoured(self):
        record = self.plant(evidence_id="ev-0002")
        self.assertEqual(record["target"]["evidence_id"], "ev-0002")
        self.assertEqual(record["target"]["selection_rule"], "explicit --evidence")

    def test_an_uncited_evidence_id_is_refused(self):
        with self.assertRaises(changedemo.ChangeDemoError) as caught:
            self.plant(evidence_id="ev-9999")
        self.assertIn("not cited", str(caught.exception))

    def test_a_proposal_that_cites_nothing_is_refused(self):
        path = os.path.join(self.run, "claims.json")
        with open(path) as handle:
            claims = json.load(handle)
        for claim in claims:
            claim["cites"] = []
        with open(path, "w") as handle:
            json.dump(claims, handle)
        with self.assertRaises(changedemo.ChangeDemoError) as caught:
            self.plant()
        self.assertIn("cites no evidence", str(caught.exception))


# ---------------------------------------------------------------------------
# the restore
# ---------------------------------------------------------------------------


class RestoringPutsItBack(DemoCase):
    def test_the_bytes_come_back_exactly(self):
        before = tree_digest(self.run)
        self.plant()
        self.assertNotEqual(before, tree_digest(self.run))
        changedemo.restore(self.run_id, root=self.root)
        self.assertEqual(before, tree_digest(self.run))

    def test_the_fingerprint_comes_back(self):
        approved = changedemo.status(self.run_id, self.root)["live_fingerprint"]
        self.plant()
        entry = changedemo.restore(self.run_id, root=self.root)
        self.assertEqual(entry["fingerprint_after_restore"], approved)
        self.assertTrue(entry["back_to_approved"])

    def test_restoring_nothing_is_refused(self):
        with self.assertRaises(changedemo.ChangeDemoError) as caught:
            changedemo.restore(self.run_id, root=self.root)
        self.assertIn("nothing is planted", str(caught.exception))

    def test_a_second_plant_is_allowed_after_a_restore(self):
        self.plant()
        changedemo.restore(self.run_id, root=self.root)
        self.plant()  # must not raise

    def test_the_history_keeps_both_events(self):
        self.plant()
        changedemo.restore(self.run_id, root=self.root)
        path = os.path.join(
            changedemo._store(self.run_id, self.root), changedemo.HISTORY_FILE
        )
        with open(path) as handle:
            events = [json.loads(line)["event"] for line in handle]
        self.assertEqual(events, ["planted", "restored"])

    def test_the_history_is_appended_not_rewritten(self):
        self.plant()
        changedemo.restore(self.run_id, root=self.root)
        self.plant()
        changedemo.restore(self.run_id, root=self.root)
        path = os.path.join(
            changedemo._store(self.run_id, self.root), changedemo.HISTORY_FILE
        )
        with open(path) as handle:
            events = [json.loads(line)["event"] for line in handle]
        self.assertEqual(events, ["planted", "restored", "planted", "restored"])


# ---------------------------------------------------------------------------
# the thing CONTRACT 6 actually predicts
# ---------------------------------------------------------------------------


class TheGateRefusesAfterTheChange(DemoCase):
    def test_release_is_refused_and_names_both_fingerprints(self):
        """The refusal has to be legible: which one was approved, which is live."""
        approved = self.approve()["fingerprint"]
        record = self.plant()
        with self.assertRaises(gate.GateRefused) as caught:
            gate.release(self.run_id, root=self.root, now=T0 + timedelta(minutes=5))
        message = str(caught.exception)
        self.assertIn(approved[: gate.FINGERPRINT_PREFIX_LEN], message)
        self.assertIn(record["fingerprint_after"][: gate.FINGERPRINT_PREFIX_LEN], message)
        self.assertIn("Nothing released", message)

    def test_restoring_the_evidence_does_not_revive_the_approval(self):
        """C-015. This test used to assert the opposite, and was wrong.

        As first written it read "release succeeds once the evidence is
        back", which is precisely the hole C-015 closes: the signature was
        given against a fingerprint, the fingerprint moved, and putting the
        bytes back was treated as putting the approval back. Nobody looked at
        anything in between. The full reproduction lives in
        tests/test_spent_approvals.py.
        """
        self.approve()
        self.plant()
        with self.assertRaises(gate.GateRefused):
            gate.release(self.run_id, root=self.root, now=T0 + timedelta(minutes=5))
        changedemo.restore(self.run_id, root=self.root)

        # The bytes match the approved fingerprint again.
        self.assertTrue(changedemo.status(self.run_id, self.root)["matches"])

        with self.assertRaises(gate.GateRefused) as caught:
            gate.release(self.run_id, root=self.root, now=T0 + timedelta(minutes=6))
        self.assertIn("cannot be used again", str(caught.exception))

    def test_release_succeeds_on_a_fresh_approval_after_the_restore(self):
        self.approve()
        self.plant()
        with self.assertRaises(gate.GateRefused):
            gate.release(self.run_id, root=self.root, now=T0 + timedelta(minutes=5))
        changedemo.restore(self.run_id, root=self.root)
        gate.show(self.run_id, root=self.root, now=T0 + timedelta(minutes=6))
        self.approve(now=T0 + timedelta(minutes=7))
        self.assertTrue(
            gate.release(self.run_id, root=self.root, now=T0 + timedelta(minutes=8))
        )

    def test_the_refusal_is_recorded_in_the_gate_log(self):
        self.approve()
        self.plant()
        with self.assertRaises(gate.GateRefused):
            gate.release(self.run_id, root=self.root, now=T0 + timedelta(minutes=5))
        log = os.path.join(self.root, gate.GATE_LOG)
        with open(log) as handle:
            events = [json.loads(line) for line in handle]
        self.assertTrue(
            any(e.get("event") == "refused" and e.get("step") == "release" for e in events),
            events,
        )

    def test_change_demo_itself_writes_nothing_to_the_gate_log(self):
        self.approve()
        log = os.path.join(self.root, gate.GATE_LOG)
        with open(log, "rb") as handle:
            before = handle.read()
        self.plant()
        changedemo.restore(self.run_id, root=self.root)
        with open(log, "rb") as handle:
            self.assertEqual(before, handle.read())


# ---------------------------------------------------------------------------
# the preserved live run: no cited log line, so the fallback has to work
# ---------------------------------------------------------------------------


@unittest.skipUnless(os.path.isdir(LIVE_FIXTURE), "preserved live run not present")
class TheLiveRunHasNoCitedLogLine(DemoCase):
    source = LIVE_FIXTURE
    run_id = LIVE_RUN

    def test_the_fallback_fires_and_says_so(self):
        record = self.plant()
        self.assertEqual(record["target"]["kind"], "trace_span")
        self.assertIn("no log_line", record["target"]["selection_rule"])

    def test_the_round_trip_is_byte_exact(self):
        before = tree_digest(self.run)
        self.plant()
        changedemo.restore(self.run_id, root=self.root)
        self.assertEqual(before, tree_digest(self.run))

    def test_the_deploy_event_can_be_targeted_too(self):
        record = self.plant(evidence_id="ev-0052")
        self.assertEqual(record["target"]["kind"], "deploy_event")
        self.assertNotEqual(record["fingerprint_before"], record["fingerprint_after"])


# ---------------------------------------------------------------------------
# the guard C-012 bought
# ---------------------------------------------------------------------------


class TheToolMustNotTouchTheRealTree(unittest.TestCase):
    """The suite must not change the repository, planted or not.

    The earlier version of this guard asserted an absolute state: no plant in
    the tree, live-06's fingerprint matching. That was wrong, and the
    controlled failure proved it -- a *deliberate* plant made by a person at a
    terminal failed a test whose actual subject is whether the test suite
    misbehaves. An absolute assertion about shared state cannot tell "the
    suite did this" from "this was already true".

    So the property is differential: whatever the tree looked like when this
    module was imported, which is before any test in the run has executed, it
    must look the same now.
    """

    def test_the_repository_run_folder_is_unchanged_by_the_suite(self):
        if _AT_IMPORT["run_digest"] is None:
            self.skipTest("preserved live run not present")
        self.assertEqual(
            _AT_IMPORT["run_digest"],
            tree_digest(LIVE_FIXTURE),
            "the suite changed evidence/runs/%s" % LIVE_RUN,
        )

    def test_the_suite_neither_plants_nor_restores_in_the_repository(self):
        self.assertEqual(
            _AT_IMPORT["planted"],
            changedemo.is_planted(LIVE_RUN, None),
            "the suite planted or restored a change in the real tree",
        )

    def test_the_pristine_store_is_unchanged_by_the_suite(self):
        store = os.path.join(PROJECT_ROOT, changedemo.STORE_DIR)
        current = tree_digest(store) if os.path.isdir(store) else None
        self.assertEqual(_AT_IMPORT["store_digest"], current)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


class TheCommandLine(DemoCase):
    def run_cli(self, argv):
        import tracecase.__main__ as entry

        out, err = io.StringIO(), io.StringIO()
        old = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            code = entry.main(argv)
        finally:
            sys.stdout, sys.stderr = old
        return code, out.getvalue(), err.getvalue()

    def test_status_exits_zero(self):
        code, out, _ = self.run_cli(["change-demo", self.run_id, "--root", self.root, "--status"])
        self.assertEqual(code, 0)
        self.assertIn("match", out)

    def test_plant_then_restore_through_the_cli(self):
        code, out, _ = self.run_cli(["change-demo", self.run_id, "--root", self.root])
        self.assertEqual(code, 0)
        self.assertIn("planted a change", out)
        code, out, _ = self.run_cli(
            ["change-demo", self.run_id, "--root", self.root, "--restore"]
        )
        self.assertEqual(code, 0)
        self.assertIn("back to approved     : yes", out)

    def test_an_error_exits_one_and_says_why(self):
        code, _, err = self.run_cli(
            ["change-demo", self.run_id, "--root", self.root, "--restore"]
        )
        self.assertEqual(code, 1)
        self.assertIn("nothing is planted", err)

    def test_an_unknown_command_exits_two(self):
        code, _, err = self.run_cli(["release-everything"])
        self.assertEqual(code, 2)
        self.assertIn("unknown command", err)

    def test_the_contract_invocation_is_the_one_that_works(self):
        """CONTRACT 6 names `python3 -m tracecase change-demo <run_id>`."""
        code, _, _ = self.run_cli(["change-demo", self.run_id, "--root", self.root])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
