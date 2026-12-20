"""Regression from MY approval run (2026-12-14 ~03:00 IST): both Datadog postings were escalated because of 'citizenship' in their
equal-opportunity sentence. My expected answer, scenario #12 (eval/gate_scenarios.md): "APPROVE, mentioning citizenship in an
equal-opportunity statement does not mean there is a work authorization restriction." Written BEFORE the fix."""
import unittest
from datetime import timedelta
from tests.test_gate import RUN, T, proposal, live_all

EEO = ("Datadog is proud to be an equal opportunity employer. We provide equal employment opportunity to everyone regardless of "
       "race, color, ancestry, religion, sex, national origin, sexual orientation, age, citizenship, marital status, disability, "
       "gender identity, veteran status, and other characteristics protected by law.")   # the sentence from greenhouse:datadog:8267437


class TestEqualOpportunityIsNotWorkAuth(unittest.TestCase):
    def test_12_eeo_citizenship_APPROVE(self):        # my answer: "APPROVE, mentioning citizenship in an equal-opportunity statement ..."
        from js5 import gate
        p = proposal(); p["postings"][0]["text"] += " " + EEO
        now = RUN + timedelta(hours=1)
        a = gate.approve(p, "Anisha", T(RUN + timedelta(minutes=50)))
        self.assertEqual(gate.decide(p, a, live_all(p, now - timedelta(minutes=30)), set(), T(now))["decision"], "APPROVE")


if __name__ == "__main__": unittest.main()
