"""Who decided (decision by Nishant U, 2026-12-12): refuse, defer, escalate and revoke record who decided,
as decided_by, and only "Nishant U" is accepted, as for approve. Each record carries both the
whole-proposal fingerprint and the reviewed batch's fingerprint. On the CLI the option is --by; defer's
"by when" date moves to --by-date (its record field stays "by").

Records written before this change (no decided_by) are left exactly as they are.
CONSTRUCTED proposals and SIMULATED decisions; every time is passed in.
"""
import json
import unittest

from tests.js5_helpers import APPROVER, CREATED, gate, mod, proposal, read_lines, tmp
from tests.test_js5_cli import Setup, cli

NOT_HIM = ("Claude", "Claude Code", "automation", "nishant u", " Nishant U", "Nishant U ", "")


def log_lines(root):
    path = root / "approved" / "outcomes.jsonl"
    return read_lines(path) if path.exists() else []


class GateRecordsWho(unittest.TestCase):
    def setUp(self):
        self.root, self.p = tmp(self), proposal(10)

    def test_record_stores_who_decided(self):
        r = gate().record(self.root, "refuse", self.p, CREATED, decided_by=APPROVER, reason="x")
        self.assertEqual(r["decided_by"], APPROVER)
        self.assertEqual(log_lines(self.root)[-1]["decided_by"], APPROVER)

    def test_record_without_who_is_not_recorded(self):
        with self.assertRaises(ValueError):
            gate().record(self.root, "refuse", self.p, CREATED, reason="x")
        self.assertEqual(log_lines(self.root), [])

    def test_only_nishant_u_may_decide(self):
        for who in NOT_HIM:
            for outcome, details in (("refuse", {"reason": "x"}),
                                     ("defer", {"condition": "c", "checker": "Nishant U", "by": "2099-01-02"}),
                                     ("escalate", {"to": "DSO", "question": "q"})):
                with self.subTest(who=who, outcome=outcome):
                    with self.assertRaises(ValueError):
                        gate().record(self.root, outcome, self.p, CREATED, decided_by=who, **details)
        self.assertEqual(log_lines(self.root), [])

    def test_record_carries_both_fingerprints(self):
        r = gate().record(self.root, "defer", self.p, CREATED, decided_by=APPROVER,
                          condition="c", checker="Nishant U", by="2099-01-02")
        batch = mod("attention").batch(self.p)
        self.assertEqual(r["fingerprint"], gate().fingerprint(self.p))
        self.assertEqual(r["batch_fingerprint"], gate().fingerprint(batch))
        self.assertNotEqual(r["fingerprint"], r["batch_fingerprint"])
        self.assertEqual(r["batch_keys"], [e["key"] for e in batch["entries"]])

    def test_revoke_records_who_and_refuses_anyone_else(self):
        for who in NOT_HIM:
            with self.subTest(who=who):
                with self.assertRaises(ValueError):
                    gate().revoke(self.root, "d-0001", by=who, reason="x", now=CREATED)
        self.assertEqual(log_lines(self.root), [])
        r = gate().revoke(self.root, "d-0001", by=APPROVER, reason="x", now=CREATED)
        self.assertEqual(r["decided_by"], APPROVER)

    def test_revoke_carries_the_decisions_fingerprints_when_the_decision_is_recorded(self):
        batch = mod("attention").batch(self.p)
        d = {"decision_id": "d-0001", "fingerprint": gate().fingerprint(batch), "proposal_fingerprint": gate().fingerprint(self.p)}
        (self.root / "approved" / "decisions").mkdir(parents=True)
        (self.root / "approved" / "decisions" / "d-0001.json").write_text(json.dumps(d), encoding="utf-8")
        r = gate().revoke(self.root, "d-0001", by=APPROVER, reason="x", now=CREATED)
        self.assertEqual(r["batch_fingerprint"], d["fingerprint"])

    def test_an_earlier_record_without_who_is_left_as_written(self):
        legacy = ('{"at": "2099-01-01T00:00:00+00:00", "entries": ["k"], "fingerprint": "f", "outcome": "refuse", '
                  '"reason": "Refused by Nishant U: written before decided_by existed"}\n')
        (self.root / "approved").mkdir()
        (self.root / "approved" / "outcomes.jsonl").write_text(legacy, encoding="utf-8")
        gate().record(self.root, "refuse", self.p, CREATED, decided_by=APPROVER, reason="x")
        text = (self.root / "approved" / "outcomes.jsonl").read_text(encoding="utf-8")
        self.assertTrue(text.startswith(legacy))
        self.assertEqual(len(text.splitlines()), 2)


class CliRecordsWho(Setup):
    def run_cli(self, *args):
        return cli(self.root, *args, "--now", CREATED.isoformat())

    def test_refuse_without_by_is_not_recorded(self):
        code, _, _ = self.run_cli("refuse", "--proposal", str(self.proposal), "--reason", "x")
        self.assertNotEqual(code, 0)
        self.assertEqual(log_lines(self.root), [])

    def test_refuse_by_someone_else_is_not_recorded(self):
        code, _, _ = self.run_cli("refuse", "--proposal", str(self.proposal), "--reason", "x", "--by", "Claude")
        self.assertNotEqual(code, 0)
        self.assertEqual(log_lines(self.root), [])

    def test_refuse_by_nishant_u_is_recorded_with_both_fingerprints(self):
        code, _, msg = self.run_cli("refuse", "--proposal", str(self.proposal), "--reason", "x",
                                    "--entries", "greenhouse:faire:9000000101", "--by", "Nishant U")
        self.assertEqual(code, 0, msg)
        rec = log_lines(self.root)[-1]
        p = json.loads(self.proposal.read_text(encoding="utf-8"))
        self.assertEqual(rec["decided_by"], "Nishant U")
        self.assertEqual(rec["fingerprint"], gate().fingerprint(p))
        self.assertEqual(rec["batch_fingerprint"], self.batch_fp)
        self.assertEqual(rec["entries"], ["greenhouse:faire:9000000101"])

    def test_defer_takes_who_from_by_and_the_date_from_by_date(self):
        code, _, msg = self.run_cli("defer", "--proposal", str(self.proposal), "--condition", "per-job checks pending",
                                    "--checker", "Nishant U", "--by-date", "2099-01-02", "--by", "Nishant U")
        self.assertEqual(code, 0, msg)
        rec = log_lines(self.root)[-1]
        self.assertEqual((rec["decided_by"], rec["by"]), ("Nishant U", "2099-01-02"))

    def test_escalate_by_someone_else_is_not_recorded(self):
        code, _, _ = self.run_cli("escalate", "--proposal", str(self.proposal), "--to", "DSO", "--question", "q",
                                  "--by", "automation")
        self.assertNotEqual(code, 0)
        self.assertEqual(log_lines(self.root), [])

    def test_revoke_by_someone_else_is_not_recorded(self):
        code, _, _ = self.run_cli("revoke", "--decision-id", "d-0001", "--by", "Claude", "--reason", "x")
        self.assertNotEqual(code, 0)
        self.assertEqual(log_lines(self.root), [])


if __name__ == "__main__":
    unittest.main()
