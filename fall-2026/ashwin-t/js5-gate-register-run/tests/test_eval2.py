"""Evaluation v2 (rulings F8, F13) on a SEEDED fixture run. No network."""
import hashlib
import json
import unittest
from unittest import mock

from agent5 import evalset2
from agent5.run import run
from tests.helpers import cleanup, job, make_root, standard_jobs, transport

PAY = ("<p>Build backend services in Python with PostgreSQL and Docker.</p>"
       "<p>Base pay range for US locations: $116,000 - $174,000 USD per year.</p>")
REAL = {"E1": ("klaviyo", "8000"), "E5": ("klaviyo", "100"), "E6": ("klaviyo", "101"), "E7": ("klaviyo", "102"),
        "E8": ("klaviyo", "103"), "E9": ("hubspotjobs", "500"), "E10": ("klaviyo", "104"),
        "E11": ("hubspotjobs", "501")}
LABELS = ("```text\nID\tDecision\tReason\n" + "".join(f"{e}\tSKIP\tx\n" for e in REAL if e != "E1")
          + "E1\tKEEP\tx\nE2\tSKIP\tx\nE3\tSKIP\tx\nE4\tSKIP\tx\nP1\tSKIP\tx\nP2\tSKIP\tx\nP3\tSKIP\tx\n```\n")


class Eval2(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        k, h = standard_jobs()
        k = [j for j in k if j["id"] != 8000] + [job(8000, "Software Engineer", PAY)]
        self.assertEqual(run(self.root, mode="seeded", transport=transport(k, h), run_id="v-seeded",
                             sleep=lambda s: None), 0)
        rd = self.root / "runs/v-seeded"
        c = json.loads((rd / "checks.json").read_text())
        c["_absence"] = [{"board": "hubspotjobs", "id": i, "http_status": 404, "checked_utc": "2026-12-13T00:00:00Z"}
                         for i in ("5986215", "5986216")]
        (rd / "checks.json").write_text(json.dumps(c))
        raw = '{"status":404,"error":"Job not found"}'
        (self.root / "eval/inputs").mkdir(parents=True)
        (self.root / evalset2.E4_INPUT).write_text(json.dumps({"check": {
            "http_status": 404, "checked_utc": "2026-12-06T18:57:30Z",
            "response_sha256": hashlib.sha256(raw.encode()).hexdigest()}, "raw_response_text": raw}))
        (self.root / "eval/LABELS.md").write_text(LABELS)
        (self.root / "eval/RESULT.json").write_text(json.dumps({"items": {"P2": {"verdict": "KEEP"}}}))

    def tearDown(self):
        cleanup(self.root)

    def test_refuses_without_ashwins_p4_label(self):
        self.assertEqual(evalset2.run_eval2(self.root, "v-seeded"), 2)
        self.assertFalse((self.root / "eval/RESULT-v2.json").exists())

    def test_mechanisms_apart_p2_refused_by_the_gate_p4_planted(self):
        (self.root / "eval/LABELS-P4.md").write_text("```text\nP4\tSKIP\tx\n```\n")
        with mock.patch.object(evalset2, "REAL", REAL):
            self.assertEqual(evalset2.run_eval2(self.root, "v-seeded"), 0)
        res = json.loads((self.root / "eval/RESULT-v2.json").read_text())
        it = res["items"]
        self.assertEqual((it["P2"]["verdict"], it["P2"]["mechanism"]), ("SKIP", "gate"))       # F3 applies
        self.assertEqual(it["P4"]["pay"], [{"min": 1160000, "max": 1740000, "currency": "USD", "unit": "year"}])
        self.assertTrue(it["P4"]["planted"])
        self.assertEqual((res["judged"]["n"], res["excluded_before_judgment"]["skips"]), (12, 3))
        self.assertEqual(it["E4"]["mechanism"], "excluded before judgment")
        self.assertEqual(res["changed_since_v1"], [{"id": "P2", "v1": "KEEP", "v2": "SKIP"}])
        self.assertIn("PLANTED", (self.root / "eval/RESULT-v2.md").read_text())

    def test_p4_needs_the_real_pay_text(self):
        with self.assertRaises(ValueError):
            evalset2.planted_p4(job(1, "Software Engineer", "<p>No pay here.</p>"))


if __name__ == "__main__":
    unittest.main()
