"""A follow-up to review finding 2 (D22), found by Claude on 2026-12-20 while fixing finding 8 (between that fix's
tests, eaf72e9b at 06:43:29 ET, and the fix, 1eb5b076 at 06:46:26 ET; git log times).

Finding 2's fix widened the fingerprint from 8 to 17 fields. The gate matches a revoke to a proposal by the current
fingerprint only, so a signed revoke (or an unsigned hold) made under the 8-field fingerprint no longer matched:
a "permanent" revoke from before the change would stop being permanent. No revoke exists in either register, so no
real decision was affected. The independent checker already matches a revoke by the proposal's creation time too, so
it caught this case. Siddi, reading 8 (D8): a signed revoke is permanent. Written before the fix.
Run: python -m unittest discover -s tests -v"""
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "check"))
import contract_helpers as h  # noqa: E402
import fingerprint_check as fc  # noqa: E402
from js5 import gate, signing  # noqa: E402

EIGHT = ("key", "title", "location", "rules_verdict", "claude_verdict", "liveness", "liveness_checked_at",
         "content_sha256")


def eight_field_fingerprint(p: dict) -> str:
    short = [x for x in p["items"] if x["key"] in p["shortlist"]]
    body = {"run_id": p["run_id"], "date": p["date"], "boards": sorted(p["boards"]),
            "postings": sorted(({f: x.get(f) for f in EIGHT} for x in short), key=lambda x: x["key"])}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class ARevokeMadeUnderTheEightFieldFingerprintStillCounts(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d)
        self.allowed = h.allowed_signers(self.d, self.key, namespace=signing.NAMESPACE)
        self.cfg = h.cfg(self.allowed)
        self.t0 = gate._now() - timedelta(hours=3)
        self.p = gate.build_proposal("R", "2026-12-20", h.BOARDS, [h.cand("stripe:1")], self.cfg, now=self.t0)

    def record(self, decision, minutes, fp, signed=True):
        rec = signing.unsigned_record(decision, self.p, h.PRINCIPAL, "", now=self.t0 + timedelta(minutes=minutes))
        rec["fingerprint"] = fp
        if signed:
            rec["signature"] = h.ssh_sign(self.d, self.key, signing.payload(rec), signing.NAMESPACE)
        return rec

    def test_a_signed_eight_field_revoke_is_still_permanent(self):
        old = eight_field_fingerprint(self.p)
        records = [self.record("revoke", 30, old), self.record("approve", 60, gate.current_fingerprint(self.p))]
        counts, why = gate.approval_counts(records, self.p, self.cfg)
        self.assertFalse(counts, "an approval counted after a signed revoke made under the 8-field fingerprint")
        self.assertIn("permanently revoked", " | ".join(why))

    def test_an_unsigned_eight_field_hold_still_holds(self):
        old = eight_field_fingerprint(self.p)
        records = [self.record("approve", 20, gate.current_fingerprint(self.p)),
                   self.record("revoke", 30, old, signed=False)]
        counts, why = gate.approval_counts(records, self.p, self.cfg)
        self.assertFalse(counts)
        self.assertIn("held", " | ".join(why))

    def test_the_checker_agrees(self):
        old = eight_field_fingerprint(self.p)
        records = [self.record("revoke", 30, old), self.record("approve", 60, gate.current_fingerprint(self.p))]
        ok, lines = fc.verify(self.p, records, {}.get, fc.signature_checker(self.allowed))
        self.assertFalse(ok, "\n".join(lines))

    def test_a_revoke_of_a_different_proposal_still_does_not_apply(self):
        other = gate.build_proposal("R", "2026-12-20", h.BOARDS, [h.cand("stripe:2")], self.cfg, now=self.t0)
        records = [self.record("revoke", 30, eight_field_fingerprint(other)),
                   self.record("approve", 60, gate.current_fingerprint(self.p))]
        self.assertTrue(gate.approval_counts(records, self.p, self.cfg)[0])


if __name__ == "__main__":
    unittest.main()
