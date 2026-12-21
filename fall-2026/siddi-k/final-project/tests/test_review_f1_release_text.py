"""Review finding 1 (evidence/audit/reviewer-findings.md), judged genuine and high priority by Siddi (D21), fix decided in
D22: "I want the agent to compare the current posting's text hash against the approved hash before release. If they
differ or the comparison cannot be completed, block the release and require a fresh proposal and approval."

Before this, the release recheck asked only whether each posting was still live. In the controlled failure, R3b was
approved with the seeded "2+ years" text while the board still said "4+ years", and it was released. Written before the
fix. No network: the board list and the per-posting check are replaced by fakes.
Run: python -m unittest discover -s tests -v"""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, recheck  # noqa: E402

APPROVED_TEXT, CHANGED_TEXT = "2+ years of experience", "4+ years of experience"


def h(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def live(key):
    return {"key": key, "verdict": "live", "reason": None, "at": "2026-12-20T05:00:00+00:00"}


PROP = {"run_id": "R", "date": "2026-12-20", "boards": ["stripe:greenhouse"], "created_at": "2026-12-20T04:00:00+00:00",
        "shortlist": ["stripe:1"],
        "items": [{"key": "stripe:1", "title": "AI Engineer", "location": "Chicago", "rules_verdict": "keep",
                   "claude_verdict": "relevant", "liveness": "live", "liveness_checked_at": "2026-12-20T04:00:00+00:00",
                   "content_sha256": h(APPROVED_TEXT), "url": "https://example.invalid/1", "gate_status": "propose"}]}


class RecheckComparesTheText(unittest.TestCase):
    """The recheck reads the posting's text from the board list it already fetches, and records both hashes."""

    def run_recheck(self, board_text):
        def lister(run, system, board):          # the board list as js4.collect returns it: id -> posting
            return {"1": {"id": "1", "text": board_text}}

        def check(postings, on_list, out_dir, budget, fetch=None):
            return [live(f"{p['board']}:{p['id']}") for p in postings]
        recs, _ = recheck.recheck(PROP, Path("unused"), lister=lister, check=check)
        return recs[0]

    def test_the_record_carries_the_approved_and_the_current_hash(self):
        r = self.run_recheck(CHANGED_TEXT)
        self.assertEqual(r.get("content_sha256_approved"), h(APPROVED_TEXT))
        self.assertEqual(r.get("content_sha256_now"), h(CHANGED_TEXT))

    def test_no_text_on_the_board_list_means_no_current_hash(self):
        self.assertIsNone(self.run_recheck(None).get("content_sha256_now", "missing"))


class ReleaseIsBlocked(unittest.TestCase):
    """The real `release` command, with the approval assumed valid and the recheck replaced."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "config").mkdir()
        for f in ("gate.json", "sources.json", "allowed_signers"):
            shutil.copy(PROJECT / "config" / f, self.root / "config" / f)
        (self.root / "runs" / "R" / "js5").mkdir(parents=True)
        (self.root / "runs" / "R" / "js5" / "proposal.json").write_text(json.dumps(PROP), encoding="utf-8")
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(gate, "approval_counts", lambda *a, **k: (True, ["approved (test fixture)"]))
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def release_with(self, now_hash):
        rec = {**live("stripe:1"), "content_sha256_approved": h(APPROVED_TEXT), "content_sha256_now": now_hash}
        with mock.patch.object(recheck, "recheck", lambda prop, out_dir, **k: ([rec], {})):
            code = cli.main(["release", "R"])
        released = list((self.root / "runs" / "R" / "js5").glob("released-*.json"))
        return code, released

    def test_changed_text_blocks_the_release(self):
        code, released = self.release_with(h(CHANGED_TEXT))
        self.assertEqual(code, 1)
        self.assertEqual(released, [], "a posting whose text changed since approval was released")

    def test_text_that_cannot_be_compared_blocks_the_release(self):
        code, released = self.release_with(None)
        self.assertEqual(code, 1)
        self.assertEqual(released, [])

    def test_unchanged_text_still_releases(self):
        code, released = self.release_with(h(APPROVED_TEXT))
        self.assertEqual(code, 0)
        self.assertEqual(len(released), 1)


if __name__ == "__main__":
    unittest.main()
