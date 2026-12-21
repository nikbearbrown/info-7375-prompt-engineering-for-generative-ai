"""Seeded evidence is kept apart from real proposals and approval records (Siddi, D17, 2026-12-19 23:04 ET):
"Keep all seeded evidence separate from the real proposals and approval records. ... No seeded approval should
authorize a real release."

Before this, `python -m js5 sign` appended every record, seeded or real, to evidence/approvals/approvals.jsonl, and
`release` wrote into runs/<run>/js5/. A proposal carrying the `_seeded_change` label now has its own register,
evidence/controlled-failure/approvals/, and its own release folder under evidence/controlled-failure/; the gate reads
only the register of the proposal's kind. Written before the change (it fails on the code as it was).
Run: python -m unittest discover -s tests -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402

REAL = {"run_id": "R1", "created_at": "2026-12-20T00:00:00+00:00", "items": [], "shortlist": []}
SEEDED = {"_seeded_change": {"what": "test fixture"}, **REAL}


def rec(fingerprint: str, seeded: bool) -> dict:
    return {"decision": "approve", "run_id": "R1", "fingerprint": fingerprint, "seeded": seeded,
            "proposal_created_at": REAL["created_at"], "approver": "siddi-kommuri", "signature": "fixture"}


class SeededEvidenceIsSeparate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.real_log = self.root / "evidence" / "approvals" / "approvals.jsonl"
        self.seeded_log = self.root / "evidence" / "controlled-failure" / "approvals" / "approvals.jsonl"

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_seeded_record_goes_to_the_controlled_failure_register_only(self):
        cli._record(rec("a" * 64, True), SEEDED, "evidence/controlled-failure/R1-proposal.json")
        self.assertFalse(self.real_log.exists(), "a seeded record reached the real approval log")
        self.assertEqual(len(self.seeded_log.read_text(encoding="utf-8").splitlines()), 1)
        self.assertTrue((self.seeded_log.parent / f"{'a' * 64}.json").exists())

    def test_a_real_record_stays_in_the_real_register(self):
        cli._record(rec("b" * 64, False), REAL, "runs/R1/js5/proposal.json")
        self.assertFalse(self.seeded_log.exists())
        self.assertEqual(len(self.real_log.read_text(encoding="utf-8").splitlines()), 1)
        self.assertTrue((self.real_log.parent / f"{'b' * 64}.json").exists())

    def test_the_gate_reads_only_the_register_of_the_proposals_kind(self):
        cli._record(rec("a" * 64, True), SEEDED, "seeded.json")
        cli._record(rec("b" * 64, False), REAL, "real.json")
        self.assertEqual([r["fingerprint"] for r in cli._records(SEEDED)], ["a" * 64])
        self.assertEqual([r["fingerprint"] for r in cli._records(REAL)], ["b" * 64])

    def test_a_seeded_release_is_written_outside_the_real_run_folder(self):
        self.assertEqual(cli._release_base(SEEDED, "R1"), Path("evidence") / "controlled-failure" / "R1")
        self.assertEqual(cli._release_base(REAL, "R1"), Path("runs") / "R1" / "js5")


if __name__ == "__main__":
    unittest.main()
