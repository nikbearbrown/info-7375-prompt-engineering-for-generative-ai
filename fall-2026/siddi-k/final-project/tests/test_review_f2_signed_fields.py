"""Review finding 2, judged genuine by Siddi (D21); fix decided in D22: "Include the posting URL and other
decision-relevant displayed fields in the fingerprint. Update both the gate and independent checker."

Before this, the fingerprint covered key, title, location, both verdicts, liveness, its check time and the text hash.
The URL a person clicks, the rules score, Claude's source, the work-authorization wording, the liveness reason, the
posting's role (new or remembered), the gate's status and reason, and the reconsideration record shown to Siddi could
all change after approval without voiding the signature. Written before the fix.
Run: python -m unittest discover -s tests -v"""
import copy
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

# The displayed, decision-relevant fields that were outside the fingerprint, and a changed value for each.
NEW_FIELDS = {"url": "https://attacker.example/apply", "rules_score": 99, "claude_source": "edited",
              "escalation_text": "edited", "liveness_reason": "edited", "role": "remembered",
              "gate_status": "defer", "gate_reason": "edited", "reconsidered": {"from_run": "edited"}}


def proposal():
    return gate.build_proposal("R", "2026-12-18", h.BOARDS, [h.cand("stripe:1")], {"attention_budget": 10}, now=h.T0)


class EveryDisplayedFieldIsFingerprinted(unittest.TestCase):
    def test_the_gate_and_the_checker_list_the_same_fields(self):
        self.assertEqual(tuple(gate.FINGERPRINT_FIELDS), tuple(fc.FIELDS))

    def test_changing_any_of_them_changes_the_gates_fingerprint(self):
        p = proposal()
        for field, value in NEW_FIELDS.items():
            with self.subTest(field=field):
                q = copy.deepcopy(p)
                q["items"][0][field] = value
                self.assertNotEqual(gate.current_fingerprint(q), gate.current_fingerprint(p))

    def test_changing_any_of_them_changes_the_checkers_fingerprint(self):
        p = proposal()
        for field, value in NEW_FIELDS.items():
            with self.subTest(field=field):
                q = copy.deepcopy(p)
                q["items"][0][field] = value
                self.assertNotEqual(fc.recompute(q), fc.recompute(p))


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class TheReviewersScenario(unittest.TestCase):
    """Sign an approval, then change the URL: the approval must no longer count."""

    def test_a_changed_url_voids_the_approval(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            key = h.make_key(d)
            cfg = h.cfg(h.allowed_signers(d, key, namespace=signing.NAMESPACE))
            p = proposal()
            rec = signing.unsigned_record("approve", p, h.PRINCIPAL, note="", now=h.T0)
            rec["signature"] = h.ssh_sign(d, key, signing.payload(rec), signing.NAMESPACE)
            now = h.T0 + timedelta(hours=1)
            self.assertTrue(gate.approval_counts([rec], p, cfg, now=now)[0])
            p["items"][0]["url"] = "https://attacker.example/apply"
            counts, why = gate.approval_counts([rec], p, cfg, now=now)
            self.assertFalse(counts, f"the approval still counts after the URL changed: {why}")


if __name__ == "__main__":
    unittest.main()
