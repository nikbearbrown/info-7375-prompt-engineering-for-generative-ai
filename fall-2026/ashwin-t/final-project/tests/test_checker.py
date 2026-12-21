"""Tests for agent/checker.py (CONTRACT 3.3).

The first test class is the one that matters most to the project's central
claim: the checker sets ``citation_status`` and nothing else.  Whether the
evidence actually *supports* the diagnosis is a human judgement scored against
``eval/RUBRIC.md`` (CONTRACT 2.2, 5), and if code could write that field the
"claim support" number in the packet would be the agent grading itself.

Everything else here is the mechanical question the checker does answer: does
the cited locator still resolve to the recorded bytes?

Offline, no clock, no model (CONTRACT 0.5).  Each test copies the fixture run
folder into a temporary directory, so the tests that tamper with evidence never
touch ``tests/fixtures_gate/``.
"""

import copy
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import checker  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures_gate", "sample-run")


class RunFolderCase(unittest.TestCase):
    """Base case: a private, writable copy of the fixture run folder."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tracecase-checker-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.run = os.path.join(self.tmp, "run")
        shutil.copytree(FIXTURE, self.run)
        self.evidence = self._load("evidence.json")
        self.claims = self._load("claims.json")

    def _load(self, name):
        with open(os.path.join(self.run, name), encoding="utf-8") as handle:
            return json.load(handle)

    def _statuses(self, claims=None, evidence=None):
        out = checker.verify(
            self.claims if claims is None else claims,
            self.evidence if evidence is None else evidence,
            root=self.run,
        )
        return {claim["claim_id"]: claim["citation_status"] for claim in out}

    def _rewrite_log_line(self, line_no, replacement):
        path = os.path.join(self.run, "logs", "api.log")
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
        lines[line_no - 1] = replacement
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))


class SupportLabelIsNeverSetByCode(RunFolderCase):
    """CONTRACT 2.2/3.3: support_label is never set by code.

    This is the project's central honesty claim.  If any of these fail, the
    separation between "code checked the citation" and "a person judged the
    support" has collapsed and no number in CONTRACT 5 means what it says.
    """

    def test_support_label_is_left_none_on_verified_claims(self):
        out = checker.verify(self.claims, self.evidence, root=self.run)
        self.assertTrue(out, "fixture should contain claims")
        for claim in out:
            self.assertEqual(claim["citation_status"], checker.VERIFIED)
            self.assertIsNone(
                claim["support_label"],
                "the checker must never decide whether evidence supports a claim",
            )

    def test_support_label_is_left_none_when_the_citation_fails(self):
        # A failing citation is still not a judgement about support.
        os.remove(os.path.join(self.run, "logs", "api.log"))
        for claim in checker.verify(self.claims, self.evidence, root=self.run):
            self.assertIsNone(claim["support_label"])

    def test_a_human_label_is_not_overwritten(self):
        # A person may have scored the claims before the checker re-ran.  The
        # checker updates citation_status and leaves the human column alone.
        scored = copy.deepcopy(self.claims)
        scored[0]["support_label"] = "supported"
        scored[1]["support_label"] = "not_supported"
        out = checker.verify(scored, self.evidence, root=self.run)
        self.assertEqual(out[0]["support_label"], "supported")
        self.assertEqual(out[1]["support_label"], "not_supported")

    def test_the_key_exists_even_when_the_input_omits_it(self):
        # Absent means "nobody has judged this yet", which CONTRACT 2.2 spells
        # as null -- not as an absent key, and never as a label.
        bare = [{"claim_id": "cl-001", "text": "x", "cites": ["ev-0002"]}]
        out = checker.verify(bare, self.evidence, root=self.run)
        self.assertIn("support_label", out[0])
        self.assertIsNone(out[0]["support_label"])


class CitationStatusTests(RunFolderCase):
    def test_untouched_evidence_verifies(self):
        self.assertEqual(
            self._statuses(),
            {"cl-001": checker.VERIFIED, "cl-002": checker.VERIFIED, "cl-003": checker.VERIFIED},
        )

    def test_all_three_evidence_kinds_resolve(self):
        kinds = {record["evidence_id"]: record["kind"] for record in self.evidence}
        self.assertEqual(
            set(kinds.values()), {"log_line", "trace_span", "deploy_event"}
        )
        for record in self.evidence:
            self.assertEqual(
                checker.live_sha256(record, self.run),
                record["sha256"],
                "fixture %s should resolve to its recorded bytes" % record["evidence_id"],
            )

    def test_changed_log_line_is_mismatched(self):
        self._rewrite_log_line(3, json.dumps({"ts": "2026-12-14T18:30:02Z", "msg": "edited"}))
        statuses = self._statuses()
        self.assertEqual(statuses["cl-002"], checker.MISMATCHED)
        # Claims that cite other evidence are unaffected.
        self.assertEqual(statuses["cl-001"], checker.VERIFIED)

    def test_a_single_byte_change_is_enough(self):
        path = os.path.join(self.run, "logs", "api.log")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace('"served":1199', '"served":1198'))
        self.assertEqual(self._statuses()["cl-002"], checker.MISMATCHED)

    def test_deleted_log_file_is_missing(self):
        os.remove(os.path.join(self.run, "logs", "api.log"))
        statuses = self._statuses()
        self.assertEqual(statuses["cl-002"], checker.MISSING)

    def test_truncated_file_is_missing(self):
        # The locator points past the end of the file: it does not resolve at
        # all, which is `missing`, not `mismatched`.
        path = os.path.join(self.run, "logs", "api.log")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{}\n")
        self.assertEqual(self._statuses()["cl-002"], checker.MISSING)

    def test_unknown_evidence_id_is_missing(self):
        claims = [{"claim_id": "cl-009", "text": "x", "cites": ["ev-9999"], "support_label": None}]
        self.assertEqual(self._statuses(claims=claims), {"cl-009": checker.MISSING})

    def test_removed_span_is_missing(self):
        path = os.path.join(self.run, "traces", "7f3a1c2b.json")
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        doc["spans"] = [span for span in doc["spans"] if span["span_id"] != "b2"]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(doc, handle)
        self.assertEqual(self._statuses()["cl-001"], checker.MISSING)

    def test_edited_span_is_mismatched(self):
        path = os.path.join(self.run, "traces", "7f3a1c2b.json")
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        for span in doc["spans"]:
            if span["span_id"] == "b2":
                span["attrs"]["hit"] = False
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(doc, handle)
        self.assertEqual(self._statuses()["cl-001"], checker.MISMATCHED)

    def test_span_is_insensitive_to_reformatting(self):
        # The same span, re-serialised with different whitespace and key
        # order, is the same evidence: the canonical form is what is hashed.
        path = os.path.join(self.run, "traces", "7f3a1c2b.json")
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        reordered = [
            {key: span[key] for key in sorted(span, reverse=True)} for span in doc["spans"]
        ]
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"spans": reordered, "trace_id": doc["trace_id"]}, handle, indent=4)
        self.assertEqual(self._statuses()["cl-001"], checker.VERIFIED)

    def test_edited_deploy_is_mismatched(self):
        path = os.path.join(self.run, "deploys", "deploys.json")
        with open(path, encoding="utf-8") as handle:
            deploys = json.load(handle)
        deploys[0]["version"] = "1.4.1"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(deploys, handle)
        self.assertEqual(self._statuses()["cl-003"], checker.MISMATCHED)

    def test_a_new_deploy_does_not_disturb_the_cited_one(self):
        # Documented behaviour, not an accident: a deploy_event locator names
        # one deploy_id, so appending a different deploy leaves it resolving to
        # the same bytes.  This is exactly why contract change C-001 gave
        # deploys their own `world_version` in the gate: citation checking
        # structurally cannot see a deploy nobody cited, and pretending
        # otherwise here would be the wrong fix in the wrong module.
        path = os.path.join(self.run, "deploys", "deploys.json")
        with open(path, encoding="utf-8") as handle:
            deploys = json.load(handle)
        deploys.append(
            {
                "deploy_id": "dp-0043",
                "ts": "2026-12-14T18:40:00Z",
                "service": "api",
                "change": "unrelated",
                "version": "1.4.1",
            }
        )
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(deploys, handle)
        self.assertEqual(self._statuses()["cl-003"], checker.VERIFIED)

    def test_claim_with_no_citations_is_missing(self):
        claims = [{"claim_id": "cl-010", "text": "trust me", "cites": [], "support_label": None}]
        self.assertEqual(self._statuses(claims=claims), {"cl-010": checker.MISSING})

    def test_missing_outranks_mismatched_on_one_claim(self):
        # cl-004 cites one changed locator and one absent evidence id; the
        # worse of the two is reported (documented precedence in checker.py).
        self._rewrite_log_line(3, "{}")
        claims = [
            {"claim_id": "cl-004", "text": "x", "cites": ["ev-0002", "ev-9999"], "support_label": None}
        ]
        self.assertEqual(self._statuses(claims=claims), {"cl-004": checker.MISSING})

    def test_mismatched_wins_over_verified_on_one_claim(self):
        self._rewrite_log_line(3, "{}")
        claims = [
            {"claim_id": "cl-005", "text": "x", "cites": ["ev-0001", "ev-0002"], "support_label": None}
        ]
        self.assertEqual(self._statuses(claims=claims), {"cl-005": checker.MISMATCHED})


class PurityTests(RunFolderCase):
    def test_inputs_are_not_mutated(self):
        before = copy.deepcopy(self.claims)
        evidence_before = copy.deepcopy(self.evidence)
        checker.verify(self.claims, self.evidence, root=self.run)
        self.assertEqual(self.claims, before, "verify must not mutate the claims it is given")
        self.assertEqual(self.evidence, evidence_before)

    def test_returns_new_objects(self):
        out = checker.verify(self.claims, self.evidence, root=self.run)
        for original, result in zip(self.claims, out):
            self.assertIsNot(original, result)

    def test_is_repeatable(self):
        first = checker.verify(self.claims, self.evidence, root=self.run)
        second = checker.verify(self.claims, self.evidence, root=self.run)
        self.assertEqual(first, second)

    def test_claim_key_order_matches_the_contract(self):
        out = checker.verify(self.claims, self.evidence, root=self.run)
        self.assertEqual(
            list(out[0].keys()),
            ["claim_id", "text", "cites", "citation_status", "support_label"],
        )

    def test_extra_keys_are_preserved(self):
        claims = [
            {"claim_id": "cl-006", "text": "x", "cites": ["ev-0002"], "note": "kept"}
        ]
        out = checker.verify(claims, self.evidence, root=self.run)
        self.assertEqual(out[0]["note"], "kept")


class DeployListTests(RunFolderCase):
    """`deploy_ids` feeds the gate's world_version (CONTRACT 2.3, C-001)."""

    def test_reads_every_deploy_in_file_order(self):
        self.assertEqual(checker.deploy_ids(self.run), ["dp-0042"])

    def test_order_is_preserved_not_sorted(self):
        path = os.path.join(self.run, "deploys", "deploys.json")
        with open(path, encoding="utf-8") as handle:
            deploys = json.load(handle)
        deploys.append(dict(deploys[0], deploy_id="dp-0001"))
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(deploys, handle)
        self.assertEqual(checker.deploy_ids(self.run), ["dp-0042", "dp-0001"])

    def test_missing_file_reads_as_none_not_empty(self):
        # None means "the deploy log is gone"; [] means "nothing was ever
        # deployed".  The gate hashes those differently.
        os.remove(os.path.join(self.run, "deploys", "deploys.json"))
        self.assertIsNone(checker.deploy_ids(self.run))

    def test_unparseable_file_reads_as_none(self):
        with open(os.path.join(self.run, "deploys", "deploys.json"), "w") as handle:
            handle.write("{not json")
        self.assertIsNone(checker.deploy_ids(self.run))

    def test_empty_list_reads_as_empty(self):
        with open(os.path.join(self.run, "deploys", "deploys.json"), "w") as handle:
            handle.write("[]")
        self.assertEqual(checker.deploy_ids(self.run), [])


class WorldInventoryTests(RunFolderCase):
    """`log_services` / `span_services` feed the gate's C-004 check.

    These are inventories of what the run observed, not verification: they
    set nothing on any claim and make no judgement.  The gate decides what to
    refuse; the checker only reports what is there.
    """

    def test_log_services_reads_the_service_field(self):
        self.assertEqual(checker.log_services(self.run), {"api", "worker-1"})

    def test_log_services_ignores_the_file_name(self):
        # CONTRACT 2.6 names log files after their service, but the field is
        # what the service actually wrote, so the field is what is read.
        os.rename(
            os.path.join(self.run, "logs", "worker-1.log"),
            os.path.join(self.run, "logs", "renamed.log"),
        )
        self.assertEqual(checker.log_services(self.run), {"api", "worker-1"})

    def test_a_corrupt_line_does_not_hide_the_rest(self):
        with open(os.path.join(self.run, "logs", "api.log"), "a", encoding="utf-8") as handle:
            handle.write("this is not json\n")
        self.assertIn("api", checker.log_services(self.run))

    def test_missing_logs_directory_is_empty_not_an_error(self):
        shutil.rmtree(os.path.join(self.run, "logs"))
        self.assertEqual(checker.log_services(self.run), set())

    def test_span_services_reads_attrs_service(self):
        path = os.path.join(self.run, "traces", "7f3a1c2b.json")
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
        doc["spans"][0]["attrs"]["service"] = "checkout"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(doc, handle)
        self.assertEqual(checker.span_services(self.run), {"checkout"})

    def test_span_services_is_empty_when_no_span_names_one(self):
        self.assertEqual(checker.span_services(self.run), set())

    def test_inventories_do_not_touch_claims(self):
        # The checker's one job stays its one job: these read the world and
        # return sets, and nothing about a claim changes.
        before = copy.deepcopy(self.claims)
        checker.log_services(self.run)
        checker.span_services(self.run)
        checker.deploy_ids(self.run)
        self.assertEqual(self.claims, before)


class LocatorSafetyTests(RunFolderCase):
    def test_absolute_locator_is_refused(self):
        record = {
            "evidence_id": "ev-x",
            "kind": "log_line",
            "locator": {"file": "/etc/hosts", "line": 1},
            "sha256": "0" * 64,
        }
        with self.assertRaises(checker.LocatorError):
            checker.resolve_locator(record, self.run)

    def test_parent_escape_is_refused(self):
        record = {
            "evidence_id": "ev-x",
            "kind": "log_line",
            "locator": {"file": "../../secrets.log", "line": 1},
            "sha256": "0" * 64,
        }
        with self.assertRaises(checker.LocatorError):
            checker.resolve_locator(record, self.run)

    def test_zero_line_is_refused(self):
        # CONTRACT 2.6: line numbers are 1-based.
        record = {
            "evidence_id": "ev-x",
            "kind": "log_line",
            "locator": {"file": "logs/api.log", "line": 0},
            "sha256": "0" * 64,
        }
        with self.assertRaises(checker.LocatorError):
            checker.resolve_locator(record, self.run)

    def test_unknown_kind_is_refused(self):
        record = {"evidence_id": "ev-x", "kind": "screenshot", "locator": {}, "sha256": "0" * 64}
        with self.assertRaises(checker.LocatorError):
            checker.resolve_locator(record, self.run)

    def test_first_and_last_lines_resolve(self):
        path = os.path.join(self.run, "logs", "api.log")
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().rstrip("\n").split("\n")
        for index in (1, len(lines)):
            record = {
                "evidence_id": "ev-x",
                "kind": "log_line",
                "locator": {"file": "logs/api.log", "line": index},
                "sha256": "0" * 64,
            }
            self.assertEqual(
                checker.resolve_locator(record, self.run).decode("utf-8"), lines[index - 1]
            )


if __name__ == "__main__":
    unittest.main()
