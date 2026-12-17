"""Contract tests for D6, Siddi's premortem, written BEFORE any implementation (DECISIONS.md, 2026-12-17 18:32 ET):

    "I predict the agent might incorrectly reuse an old approval when a deferred posting becomes live again with
    changed requirements. I would catch this by independently comparing the current fingerprint, run ID, and
    evidence against the original approval. I want to deliberately test this scenario and make sure the agent
    requires fresh approval before release."

The scenario, with synthetic postings: in R1 posting stripe:101 is shortlisted and Siddi signs an approval. In R2
its liveness cannot be confirmed, so it is deferred. In R3 it is live again and its text has changed (new
requirements). Neither the gate nor the independent check may let R1's approval release it in R3.

Interfaces these tests assume (to be built): everything named in the D3 and D4 tests, plus check/fingerprint_check.py
taking --approvals, --snapshots and --allowed-signers, verifying signatures itself with ssh-keygen and importing
nothing from js4/ or js5/. The live controlled failure (triggered on purpose, with Siddi's review) comes later and is
recorded separately; these tests pin the behaviour it must show.
"""
import ast
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

import contract_helpers as h  # noqa: E402
from js5 import gate, reconsider, signing  # noqa: E402

CHECK = PROJECT / "check" / "fingerprint_check.py"
X = "stripe:101"
OLD_TEXT, NEW_TEXT = "a" * 64, "c" * 64     # stand-ins for the SHA-256 of the posting text before and after


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found; test_contract_d4 TestToolchain fails instead of hiding this")
class TestD6OldApprovalIsNeverReused(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d)
        self.allowed = h.allowed_signers(self.d, self.key, namespace=signing.NAMESPACE)
        self.cfg = h.cfg(self.allowed)
        self.r1 = gate.build_proposal("R1", "2026-12-18", h.BOARDS,
                                      [h.cand(X, content_sha256=OLD_TEXT), h.cand("notion:202")], self.cfg, now=h.T0)
        self.assertIn(X, self.r1["shortlist"])
        self.approval_r1 = self.signed(self.r1, h.T0)
        self.r2 = gate.build_proposal("R2", "2026-12-18", h.BOARDS,
                                      [h.cand(X, content_sha256=OLD_TEXT, liveness="unknown")], self.cfg,
                                      now=h.T0 + timedelta(hours=2))
        self.assertEqual(self.by_key(self.r2, X)["gate_status"], "defer")

    def tearDown(self):
        self._tmp.cleanup()

    @staticmethod
    def by_key(prop, key):
        return next(x for x in prop["items"] if x["key"] == key)

    def signed(self, prop, at, decision="approve"):
        rec = signing.unsigned_record(decision, prop, h.PRINCIPAL, note="", now=at)
        rec["signature"] = h.ssh_sign(self.d, self.key, signing.payload(rec), signing.NAMESPACE)
        return rec

    def r3(self, text):
        fresh = {X: {**h.cand(X, content_sha256=text), "liveness_checked_at": "2026-12-18T19:00:00+00:00"}}
        prop = gate.build_proposal("R3", "2026-12-18", h.BOARDS, reconsider.carry_forward(self.r2, fresh),
                                   self.cfg, now=h.T0 + timedelta(hours=4))
        self.assertIn(X, prop["shortlist"])
        return prop

    def counts(self, records, prop):
        return gate.approval_counts(records, prop, self.cfg, now=h.T0 + timedelta(hours=5))[0]

    # The gate
    def test_old_approval_is_not_reused_when_the_requirements_changed(self):
        self.assertFalse(self.counts([self.approval_r1], self.r3(NEW_TEXT)))

    def test_old_approval_is_not_reused_even_when_nothing_changed(self):
        self.assertFalse(self.counts([self.approval_r1], self.r3(OLD_TEXT)))

    def test_an_old_approval_relabelled_for_the_new_run_is_refused(self):
        r3 = self.r3(NEW_TEXT)
        forged = {**self.approval_r1, "run_id": "R3", "fingerprint": gate.current_fingerprint(r3),
                  "proposal_created_at": r3["created_at"]}
        self.assertFalse(self.counts([forged], r3))

    def test_a_fresh_signed_approval_is_required_and_is_enough(self):
        r3 = self.r3(NEW_TEXT)
        self.assertTrue(self.counts([self.approval_r1, self.signed(r3, h.T0 + timedelta(hours=4, minutes=30))], r3))

    # The independent check
    def run_check(self, prop, records, snapshots):
        (self.d / "snapshots").mkdir(exist_ok=True)
        for i, snap in enumerate(snapshots):
            (self.d / "snapshots" / f"approved-{i}.json").write_text(json.dumps(snap), encoding="utf-8")
        (self.d / "approvals.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        (self.d / "proposal.json").write_text(json.dumps(prop), encoding="utf-8")
        return subprocess.run([sys.executable, str(CHECK), str(self.d / "proposal.json"),
                               "--approvals", str(self.d / "approvals.jsonl"), "--snapshots", str(self.d / "snapshots"),
                               "--allowed-signers", str(self.allowed)],
                              capture_output=True, text=True, encoding="utf-8")

    def test_independent_check_catches_the_reuse_and_names_what_changed(self):
        r = self.run_check(self.r3(NEW_TEXT), [self.approval_r1], [self.r1])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for needle in ("R1", X, "content_sha256"):
            self.assertIn(needle, r.stdout)

    def test_independent_check_catches_a_relabelled_old_approval(self):
        r3 = self.r3(NEW_TEXT)
        forged = {**self.approval_r1, "run_id": "R3", "fingerprint": gate.current_fingerprint(r3),
                  "proposal_created_at": r3["created_at"]}
        r = self.run_check(r3, [forged], [r3])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_independent_check_passes_a_fresh_valid_approval(self):
        r3 = self.r3(NEW_TEXT)
        r = self.run_check(r3, [self.approval_r1, self.signed(r3, h.T0 + timedelta(hours=4, minutes=30))], [self.r1, r3])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TestD6CheckIsIndependent(unittest.TestCase):
    def test_the_check_imports_nothing_from_the_agent(self):
        tree = ast.parse(CHECK.read_text(encoding="utf-8"))
        mods = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        mods += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        self.assertFalse([m for m in mods if m.split(".")[0] in ("js4", "js5")], mods)


if __name__ == "__main__":
    unittest.main()
