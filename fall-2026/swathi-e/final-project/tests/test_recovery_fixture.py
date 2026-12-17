# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md section 7.10, packet/PREMORTEM.md section 4,
# evaluation/SELECTION-RULE.md section 5 (failure case 1) and the owner's recovery decision (option b), before
# fixtures/synthetic-recovery/ exists. The implementation stays frozen (evaluation/IMPLEMENTATION-FREEZE.md).
"""Corrected SEEDED fixture for the controlled-failure recovery (RECOVERY-1).

fixtures/synthetic-recovery/ holds only the two Northstar inputs of the SEEDED set (FAILCASES-1 inputs 002 and
003). The frozen loop numbers inputs by row, so in this fixture Northstar Analytics Inc. is input 001 and
Northstar Analytics Group LLC is input 002; these tests identify them by employer name. Expected files:
    inputs.csv, slim_synthetic.csv (only rows copied unchanged from fixtures/synthetic/slim_synthetic.csv),
    responses/<id>-1.json (FIXTURE, not Claude output) + responses/MANIFEST.json, seeded_expectations.json,
    manifest.json (same keys as fixtures/synthetic/manifest.json), README.md (SEEDED, recovery fixture).
A SEEDED replay of it with the frozen code must pass the independent check for both inputs, with no conflicts,
no blocked results and no referrals; Northstar Analytics Inc. cites only its own SYN-NSI-* filings and
Northstar Analytics Group LLC only SYN-NSG-* filings.

SEEDED data only; every socket and subprocess call fails these tests. Standard library only.
"""

import csv
import hashlib
import json
import pathlib
import tempfile
import unittest

from _support import FIXTURE_PROVENANCE, PROJECT_ROOT, SLIM, load, no_network_or_subprocess

loop, IMPORT_ERROR = load("loop")

RECOVERY = PROJECT_ROOT / "fixtures" / "synthetic-recovery"
INC, GROUP = "Northstar Analytics Inc.", "Northstar Analytics Group LLC"
INC_ENTITY, GROUP_ENTITY = "NORTHSTAR ANALYTICS INC", "NORTHSTAR ANALYTICS GROUP LLC"


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


class RecoveryCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.runs_root = pathlib.Path(cls._tmp.name) / "runs"
        cls.summary = cls.error = None
        if loop is None or not (RECOVERY / "manifest.json").exists():
            return
        m = json.loads((RECOVERY / "manifest.json").read_text(encoding="utf-8"))
        config = {"run_id": "SEEDED-RECOVERY", "runs_root": str(cls.runs_root), "mode": "replay",
                  "inputs_path": str(RECOVERY / "inputs.csv"), "inputs_sha256": m["inputs_sha256"],
                  "slim_path": str(RECOVERY / "slim_synthetic.csv"), "slim_sha256": m["slim_sha256"],
                  "responses_dir": str(RECOVERY / "responses"),
                  "responses_manifest_sha256": m["responses_manifest_sha256"],
                  "seeded_expectations_path": str(RECOVERY / "seeded_expectations.json"),
                  "seeded_expectations_sha256": m["seeded_expectations_sha256"]}
        try:
            with no_network_or_subprocess():
                cls.summary = loop.run(config)
        except Exception as error:  # reported by every run test
            cls.error = error

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        if loop is None:
            self.fail(f"agent.loop is not importable: {IMPORT_ERROR}")
        self.assertTrue(RECOVERY.is_dir(), "fixtures/synthetic-recovery/ does not exist yet")

    def evidence_by_employer(self):
        run_dir = self.runs_root / "SEEDED-RECOVERY"
        records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((run_dir / "evidence").glob("*.json"))]
        return {r["input"]["employer"]: r for r in records}

    def cited_entities(self, record):
        sent = {f["CASE_NUMBER"]: f["EMPLOYER_NAME"] for c in record["retrieve"]["candidates"]
                for f in c["certified_filings"]}
        return {sent.get(case) for case in record["decide"]["case_numbers"]}


class FixtureTests(RecoveryCase):
    def test_only_the_two_northstar_inputs(self):
        with open(RECOVERY / "inputs.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r["company"], r["title"]) for r in rows],
                         [(INC, "Data Analyst"), (GROUP, "Marketing Data Analyst")])

    def test_slim_rows_are_copied_unchanged_from_the_seeded_slim(self):
        original = SLIM.read_text(encoding="utf-8").splitlines()
        recovery = (RECOVERY / "slim_synthetic.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(recovery[0], original[0])
        self.assertTrue(set(recovery[1:]) <= set(original[1:]))
        employers = {row.split(",")[9] for row in recovery[1:]}
        self.assertEqual(employers, {INC_ENTITY, GROUP_ENTITY})

    def test_manifest_hashes_match_the_files(self):
        m = json.loads((RECOVERY / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["slim_sha256"], sha(RECOVERY / "slim_synthetic.csv"))
        self.assertEqual(m["inputs_sha256"], sha(RECOVERY / "inputs.csv"))
        self.assertEqual(m["responses_manifest_sha256"], sha(RECOVERY / "responses" / "MANIFEST.json"))
        self.assertEqual(m["seeded_expectations_sha256"], sha(RECOVERY / "seeded_expectations.json"))
        files = json.loads((RECOVERY / "responses" / "MANIFEST.json").read_text(encoding="utf-8"))["files"]
        for name, digest in files.items():
            self.assertEqual(sha(RECOVERY / "responses" / name), digest, name)

    def test_responses_are_labelled_fixture_and_expectations_match(self):
        for path in sorted((RECOVERY / "responses").glob("0*.json")):
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["provenance"], FIXTURE_PROVENANCE)
        expected = json.loads((RECOVERY / "seeded_expectations.json").read_text(encoding="utf-8"))["expected_entities"]
        self.assertEqual(expected, {"001": [INC_ENTITY], "002": [GROUP_ENTITY]})
        readme = (RECOVERY / "README.md").read_text(encoding="utf-8")
        self.assertIn("SEEDED", readme)
        self.assertIn("recovery", readme.casefold())


class RecoveryRunTests(RecoveryCase):
    def setUp(self):
        super().setUp()
        if self.error is not None or self.summary is None:
            self.fail(f"recovery replay did not run: {self.error!r}")

    def test_both_inputs_processed_without_referrals_or_conflicts(self):
        self.assertEqual(self.summary["stop_reason"], "all_processed")
        self.assertEqual(self.summary["processed"], ["001", "002"])
        self.assertEqual((self.summary["referred"], self.summary["conflicts"], self.summary["blocked"]), ([], [], []))

    def test_both_inputs_pass_the_independent_check(self):
        for employer, record in self.evidence_by_employer().items():
            with self.subTest(employer=employer):
                self.assertTrue(record["check"]["passed"], record["check"]["errors"])
                self.assertEqual((record["pre_gate_classification"], record["referred"]), ("match", False))
                self.assertEqual(record["decide"]["provenance"], FIXTURE_PROVENANCE)

    def test_each_input_cites_only_its_own_legal_entity(self):
        """Failure case 1 recovered: no filing is linked to the other Northstar entity."""
        records = self.evidence_by_employer()
        inc_cases, group_cases = records[INC]["decide"]["case_numbers"], records[GROUP]["decide"]["case_numbers"]
        self.assertTrue(inc_cases and all(c.startswith("SYN-NSI-") for c in inc_cases), inc_cases)
        self.assertTrue(group_cases and all(c.startswith("SYN-NSG-") for c in group_cases), group_cases)
        self.assertEqual(self.cited_entities(records[INC]), {INC_ENTITY})
        self.assertEqual(self.cited_entities(records[GROUP]), {GROUP_ENTITY})
        self.assertFalse(set(inc_cases) & set(group_cases))
