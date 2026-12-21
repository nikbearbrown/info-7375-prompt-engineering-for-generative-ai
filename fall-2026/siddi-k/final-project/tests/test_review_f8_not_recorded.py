"""Review finding 8, judged genuine by Siddi (D21); fix decided in D22: "Display missing historical fingerprints as
"not recorded." Missing evidence should never be interpreted as an actual content change." D23: "Distinguish missing
historical evidence from actual changes." D23 also asks that the historical fingerprint incompatibility be documented
clearly; the gate and the checker now say when an approval or a file was made under the earlier 8-field list.

Before this, a posting carried over from JS5 (whose proposals had no `content_sha256`) showed
`content_sha256: None -> <hash>` although its text was the same, and that false change could count as new evidence
(reading 6). After review finding 2, an approval signed under the 8-field fingerprint was reported as if its evidence
had changed. All postings here are synthetic. Written before the fix.  Run: python -m unittest discover -s tests -v"""
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import timedelta
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "check"))
import contract_helpers as h  # noqa: E402
import fingerprint_check as fc  # noqa: E402
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, reconsider, signing  # noqa: E402

# The eight fields signed before 2026-12-20, written out here rather than taken from the code under test.
EIGHT = ("key", "title", "location", "rules_verdict", "claude_verdict", "liveness", "liveness_checked_at",
         "content_sha256")


def eight_field_fingerprint(p: dict) -> str:
    short = [x for x in p["items"] if x["key"] in p["shortlist"]]
    body = {"run_id": p["run_id"], "date": p["date"], "boards": sorted(p["boards"]),
            "postings": sorted(({f: x.get(f) for f in EIGHT} for x in short), key=lambda x: x["key"])}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


class _Out(io.StringIO):
    def reconfigure(self, **kw):
        pass


def old_deferred(**kw):
    """A deferred posting as a JS5 proposal stored it: no content_sha256 key at all."""
    item = {**h.cand("stripe:9", claude_verdict="not_relevant"), "gate_status": "defer",
            "gate_reason": "judges disagree (rules: keep, Claude: not_relevant)"}
    item.pop("content_sha256")
    item.update(kw)
    return item


class AFieldTheEarlierRunDidNotRecordIsNotAChange(unittest.TestCase):

    def carried(self, **fresh_kw):
        prev = {"run_id": "OLD", "items": [old_deferred()]}
        fresh = {**h.cand("stripe:9", claude_verdict="not_relevant"), **fresh_kw}
        return reconsider.carry_forward(prev, {"stripe:9": fresh})[0]

    def test_a_missing_hash_is_not_recorded_not_a_change(self):
        r = self.carried()["reconsidered"]
        self.assertEqual(r["changes"], [], r)
        self.assertIn("content_sha256", r.get("not_recorded", []))

    def test_it_is_therefore_no_new_evidence(self):
        p = gate.build_proposal("NEW", "2026-12-20", h.BOARDS, [self.carried()], h.cfg(),
                                now=gate._now())
        self.assertEqual(p["items"][0]["gate_status"], "defer")
        self.assertIn("no new evidence", p["items"][0]["gate_reason"])

    def test_a_real_change_is_still_a_change(self):
        r = self.carried(title="Data Engineer II")["reconsidered"]
        self.assertEqual([c["field"] for c in r["changes"]], ["title"])


class ShowSaysNotRecordedForAStoredHistoricalProposal(unittest.TestCase):
    """Run A's proposal was built before the fix; `show` reads the earlier run's proposal to tell the difference."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "config").mkdir()
        for f in ("gate.json", "sources.json", "allowed_signers"):
            shutil.copy(PROJECT / "config" / f, self.root / "config" / f)
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        old = {"run_id": "OLD", "items": [old_deferred()]}
        stored = {**h.cand("stripe:9", claude_verdict="not_relevant"),
                  "reconsidered": {"from_run": "OLD", "deferred_reason": "judges disagree", "fresh_evidence": True,
                                   "budget_only": False,
                                   "changes": [{"field": "content_sha256", "before": None, "after": "a" * 64}]}}
        new = gate.build_proposal("NEW", "2026-12-20", h.BOARDS, [stored], h.cfg(), now=gate._now())
        for run, prop in (("OLD", old), ("NEW", new)):
            d = self.root / "runs" / run / "js5"
            d.mkdir(parents=True)
            (d / "proposal.json").write_text(json.dumps(prop), encoding="utf-8")

    def test_show_prints_not_recorded_instead_of_none(self):
        out = _Out()
        with redirect_stdout(out):
            cli.main(["show", "NEW"])
        text = out.getvalue()
        self.assertIn("content_sha256: not recorded", text)
        self.assertNotIn("None…", text)


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class AnEightFieldApprovalIsNamedAsSuchNotAsChangedEvidence(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d)
        self.allowed = h.allowed_signers(self.d, self.key, namespace=signing.NAMESPACE)
        self.cfg = h.cfg(self.allowed)
        self.p = gate.build_proposal("R", "2026-12-20", h.BOARDS, [h.cand("stripe:1")], self.cfg,
                                     now=gate._now() - timedelta(hours=1))
        self.p["fingerprint"] = eight_field_fingerprint(self.p)          # as a proposal built before the change
        rec = {"decision": "approve", "run_id": "R", "fingerprint": self.p["fingerprint"],
               "proposal_created_at": self.p["created_at"], "seeded": False,
               "signed_at": gate._iso(gate._now() - timedelta(minutes=30)),
               "expires_at": gate._iso(gate._now() + timedelta(hours=23)), "approver": h.PRINCIPAL, "note": ""}
        rec["signature"] = h.ssh_sign(self.d, self.key, signing.payload(rec), signing.NAMESPACE)
        self.rec = rec

    def test_the_gate_says_the_evidence_is_unchanged(self):
        counts, why = gate.approval_counts([self.rec], self.p, self.cfg)
        self.assertFalse(counts)
        text = " | ".join(why)
        self.assertIn("8-field", text)
        self.assertIn("unchanged", text)
        self.assertNotIn("evidence changed", text)

    def test_the_checker_says_the_evidence_is_unchanged(self):
        ok, lines = fc.verify(self.p, [self.rec], {self.rec["fingerprint"]: self.p}.get,
                              fc.signature_checker(self.allowed))
        text = "\n".join(lines)
        self.assertFalse(ok)
        self.assertIn("8-field", text)
        self.assertIn("unchanged", text)
        self.assertNotIn("changed:", text)

    def test_the_checker_lists_a_field_the_snapshot_lacks_as_not_recorded(self):
        snap = json.loads(json.dumps(self.p))
        for x in snap["items"]:
            x.pop("url")
        ok, lines = fc.verify(self.p, [self.rec], {self.rec["fingerprint"]: snap}.get,
                              fc.signature_checker(self.allowed))
        text = "\n".join(lines)
        self.assertIn("not recorded", text)
        self.assertNotIn("changed: stripe:1 url", text)


if __name__ == "__main__":
    unittest.main()
