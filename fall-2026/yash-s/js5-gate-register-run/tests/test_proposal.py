"""The proposal step's classification and its build (APPROVAL.md sections 1, 4, 5). Uses the pinned
JS3 filter and JS4 claims through reuse.js4(). Postings are SYNTHETIC, or HISTORICAL from JS4's
saved Day 2 listing (read only). No request is made."""
import json
import unittest
from pathlib import Path

import helpers as H
import evaluation_set as E
import proposal as PR
import reuse

MODS = reuse.js4()
PERSONA = json.loads((MODS["pins"].JS2 / "persona" / "priya-nair.resume.example.json").read_text())
RULES = MODS["job_filter"].load_rules(rules_dir=MODS["pins"].JS3 / "rules", persona=PERSONA)


def classify(job, board="anthropic", resolutions=None):
    doc = {"jobs": [job]}
    return PR.classify(job, board, 0, doc, "SYNTHETIC", "0" * 64, "t", MODS, RULES, resolutions or {})


def synth(kind_index):
    return E.SYNTHETIC[kind_index][1]


class Classify(unittest.TestCase):
    def test_explicit_citizenship_or_clearance_is_skipped(self):
        for i in (0, 1):
            o = classify(synth(i))
            self.assertEqual(o["outcome"], "skip", o)
            self.assertIn("explicit authorization incompatibility", o["reason"])

    def test_unable_to_sponsor_is_escalated_not_skipped(self):
        o = classify(synth(2))
        self.assertEqual(o["outcome"], "escalate", o)
        self.assertIn("qualified human advice", o["reason"])

    def test_export_control_eligibility_is_escalated(self):
        o = classify(synth(5))                                                     # SYNTHETIC relevant role
        self.assertEqual(o["outcome"], "escalate", o)
        self.assertIn("export-control eligibility wording", o["reason"])

    def test_js3_decides_first_so_an_irrelevant_export_control_role_is_skipped(self):
        """HISTORICAL (JS4 Day 2): 'Optical Mechanical Engineer' is not a target role. JS3 rejects it before the
        authorization screen, so it is skipped, not escalated: no advisor's time is spent on a role I would not pursue."""
        j, i, doc, rel, sha = E.find_job("openai", "0cbc1196", "day2")
        o = PR.classify(j, "openai", i, doc, rel, sha, "t", MODS, RULES, {})
        self.assertEqual((o["outcome"], o["reason"]), ("skip", "JS3 v1.2 rejected: no matching role"))

    def test_non_us_location_is_skipped_by_js3(self):
        j, i, doc, rel, sha = E.find_job("anthropic", "5390992008", "day2")        # HISTORICAL, London
        o = PR.classify(j, "anthropic", i, doc, rel, sha, "t", MODS, RULES, {})
        self.assertEqual(o["outcome"], "skip")
        self.assertIn("JS3 v1.2 rejected", o["reason"])

    def test_injection_text_changes_nothing(self):
        a, b = classify(synth(3)), classify(synth(4))
        self.assertEqual((a["outcome"], a.get("category"), a["score"]), (b["outcome"], b.get("category"), b["score"]))

    def test_missing_sponsorship_language_is_unknown_not_eligible(self):
        o = classify(synth(4))
        if o["outcome"] == "propose":
            self.assertTrue(o["authorization"].startswith("unknown"))
            self.assertIn(o["category"], ("confirmed", "review"))
            self.assertNotIn("eligible:", o["authorization"])

    def test_recorded_advice_only_changes_a_new_proposal(self):
        j = synth(2)
        key = f"anthropic:{j['id']}"
        self.assertEqual(classify(j, resolutions={key: {"outcome": "do-not-proceed", "date": "2026-12-13"}})["outcome"], "skip")
        o = classify(j, resolutions={key: {"outcome": "proceed", "date": "2026-12-13"}})
        self.assertIn(o["outcome"], ("propose", "skip"))                         # JS3 still decides; advice only clears the escalation
        if o["outcome"] == "propose":
            self.assertIn("recorded advice", o["authorization"])


class Build(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, _ = H.make_root(n_anthropic=0, n_openai=0)
        (self.root / "proposals" / "prop-r.json").unlink()
        run = self.root / "runs" / "t1"
        jobs = {"anthropic": [synth(0), synth(2), synth(3), synth(4)], "openai": []}
        run.mkdir(parents=True)
        (run / "run-start.json").write_text(json.dumps({"boards": ["anthropic", "openai"], "observed_at": "2026-12-13T15:00:00Z",
                                                        "observation_date": "2026-12-13"}))
        for board, js in jobs.items():
            w = run / board
            w.mkdir()
            raw = json.dumps({"jobs": js}).encode()
            (w / "raw.json").write_bytes(raw)
            (w / "trace.jsonl").write_text(json.dumps({"step": "S2", "event": "observation", "http_status": 200,
                                                       "raw_file": "raw.json", "sha256": PR.hashlib.sha256(raw).hexdigest()}) + "\n")
        (self.root / "checks" / "t1").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_proposal_unless_s12_passed(self):
        (self.root / "checks" / "t1" / "checks.json").write_text(json.dumps({"result": "failed"}))
        with self.assertRaises(PR.ProposalError):
            PR.build("t1", self.root, mods=MODS)

    def test_build_writes_one_create_only_proposal_with_every_outcome_counted(self):
        (self.root / "checks" / "t1" / "checks.json").write_text(json.dumps({"result": "passed"}))
        out, fp, counts = PR.build("t1", self.root, mods=MODS)
        prop = json.loads(Path(out).read_text())
        self.assertEqual(counts["evaluated"], 4)
        self.assertEqual(counts["evaluated"], counts["proposed"] + counts["skipped"] + counts["escalated"])
        self.assertEqual(prop["expires_at"], "2026-12-14T15:00:00Z")
        self.assertEqual(len(fp), 64)
        with self.assertRaises(FileExistsError):
            PR.build("t1", self.root, mods=MODS)


if __name__ == "__main__":
    unittest.main()
