# Added on 2026-12-03 for my decisions on questions 1-14, before gate code.
"""README.md "Implementation choices (2026-12-03)": decisions 3, 4, 5, 6, 8, 9, 10, 12, 13 and 14.
Written by Claude Code (Opus 5.5) from those decisions; the C3b tests are unchanged."""

import copy
import json
import pathlib
import tempfile
import unittest

from _support import (HOUR, NO_PHRASES, NOV28_REVIEW, SECOND, at, block_network, load_fixture, load_run_record,
                      record_posting, seeded_posting, seeded_run_record, seeded_verdict, unblock_network)
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network

DAY = 24 * HOUR
FIXTURE = "authorization_seeded.json"


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


class Case12:
    def setUp(self):
        self.record = load_run_record()
        self.key = gate.posting_key("stripe", "8128744")
        self.proposal = gate.build_proposal(self.record, [self.key])
        self.fp = gate.fingerprint(self.proposal)
        self.evidence = {self.key: NO_PHRASES}

    def approve(self, when, approver=None):
        return gate.approve(self.proposal, self.record, sim(when), approver or gate.OWNER, self.fp, self.evidence)


class Seeded:
    def setUp(self):
        self.fixture = load_fixture(FIXTURE)
        self.t0 = at(self.fixture["requested_at"])

    def require_shortlisted(self, case, fixture=None):
        verdict = seeded_verdict(fixture or self.fixture, case)
        if verdict["verdict"] != "shortlisted":
            self.fail(f"invalid fixture: {case} is {verdict['verdict']!r}, not shortlisted")

    def seeded(self, cases, fixture=None):
        fixture = fixture or self.fixture
        record = seeded_run_record(fixture, cases)
        keys = [gate.posting_key(fixture["board"], seeded_posting(fixture, c)["id"]) for c in cases]
        evidence = {k: gate.authorization_phrases(seeded_posting(fixture, c)["content"]) for k, c in zip(keys, cases)}
        return gate.build_proposal(record, keys), record, evidence, keys


class Decision3BoundaryTests(Case12, Seeded, unittest.TestCase):
    """Decision 3: an approval is expired at exactly 24 hours; data exactly 48 hours old is still valid."""

    def setUp(self):
        Case12.setUp(self)
        Seeded.setUp(self)

    def test_approval_is_expired_at_exactly_24_hours(self):
        event = self.approve(NOV28_REVIEW)
        result = gate.check_use(event, self.proposal, sim(NOV28_REVIEW + DAY), run_record=self.record)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"], "EXPIRED")

    def test_data_exactly_48_hours_old_is_valid_at_use(self):
        self.require_shortlisted("no_phrase_control")
        proposal, record, evidence, _ = self.seeded(["no_phrase_control"])
        event = gate.approve(proposal, record, sim(self.t0 + 30 * HOUR), gate.OWNER, gate.fingerprint(proposal), evidence)
        self.assertEqual(event["event"], "approval")
        self.assertTrue(gate.check_use(event, proposal, sim(self.t0 + 48 * HOUR), run_record=record)["valid"])
        late = gate.check_use(event, proposal, sim(self.t0 + 48 * HOUR + SECOND), run_record=record)
        self.assertFalse(late["valid"])
        self.assertEqual(late["outcome"], gate.DEFER)


class Decision4OutcomeTests(Case12, unittest.TestCase):
    """Decision 4: EXPIRED, REFUSE, REVOKED and DEFER at use and at approval."""

    def test_use_after_24_hours_is_expired(self):
        event = self.approve(NOV28_REVIEW)
        self.assertEqual(gate.check_use(event, self.proposal, sim(NOV28_REVIEW + DAY + SECOND), run_record=self.record)["outcome"], "EXPIRED")

    def test_non_owner_approver_is_refused(self):
        for approver in ("claude-code", "claude-chat", "agent", ""):
            with self.subTest(approver=approver):
                event = gate.approve(self.proposal, self.record, sim(NOV28_REVIEW), approver, self.fp, self.evidence)
                self.assertEqual(event["outcome"], gate.REFUSE)
                self.assertEqual(event["event"], "refusal")

    def test_missing_information_is_refused(self):
        incomplete = copy.deepcopy(self.proposal)
        del incomplete["postings"][0]["location"]
        event = gate.approve(incomplete, self.record, sim(NOV28_REVIEW), gate.OWNER, gate.fingerprint(incomplete),
                             self.evidence)
        self.assertEqual(event["outcome"], gate.REFUSE)

    def test_new_404_evidence_is_refused(self):
        event = self.approve(NOV28_REVIEW)
        evidence = [{"board": "stripe", "posting_id": "8128744", "http_status": 404, "control_result": "passed",
                     "requested_at": "2026-11-29T10:00:00+00:00"}]
        result = gate.check_use(event, self.proposal, sim(NOV28_REVIEW + 12 * HOUR), new_evidence=evidence, run_record=self.record)
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_use_after_revocation_is_revoked(self):
        event = self.approve(NOV28_REVIEW)
        revocation = gate.revoke(event, sim(NOV28_REVIEW + HOUR), gate.OWNER)
        result = gate.check_use(event, self.proposal, sim(NOV28_REVIEW + 2 * HOUR), events=[revocation], run_record=self.record)
        self.assertEqual(result["outcome"], "REVOKED")

    def test_data_over_48_hours_at_use_is_deferred(self):
        event = self.approve(at("2026-11-30T12:00:00+00:00"))
        result = gate.check_use(event, self.proposal, sim(at("2026-11-30T22:55:00+00:00")), run_record=self.record)
        self.assertEqual(result["outcome"], gate.DEFER)


class Decision5PhraseEvidenceTests(Case12, unittest.TestCase):
    """Decision 5: phrase evidence is saved in the run record; a posting with none -> DEFER."""

    def test_every_nov28_posting_has_saved_phrase_evidence(self):
        for p in self.record["postings"]:
            ev = p.get("authorization_phrases")
            self.assertIsInstance(ev, dict, p["posting_id"])
            self.assertIsInstance(ev.get("offers"), list)
            self.assertIsInstance(ev.get("restrictions"), list)

    def test_case_12_saved_evidence_is_empty(self):
        self.assertEqual(record_posting(self.record, "stripe", "8128744")["authorization_phrases"], NO_PHRASES)

    def test_saved_evidence_is_used_when_none_is_passed(self):
        result = gate.decide(self.proposal, self.record, sim(NOV28_REVIEW))
        self.assertEqual(result["outcome"], gate.APPROVABLE)

    def test_posting_without_phrase_evidence_is_deferred(self):
        record = copy.deepcopy(self.record)
        del record_posting(record, "stripe", "8128744")["authorization_phrases"]
        result = gate.decide(self.proposal, record, sim(NOV28_REVIEW))
        self.assertEqual(result["outcome"], gate.DEFER)
        self.assertEqual(result["postings"][self.key]["outcome"], gate.DEFER)


class Decision6MatchingTests(unittest.TestCase):
    """Decision 6: case-insensitive, on plain text, whitespace collapsed, curly quotes normalised."""

    def test_case_insensitive(self):
        self.assertEqual(len(gate.authorization_phrases("<p>VISA SPONSORSHIP IS AVAILABLE.</p>")["offers"]), 1)

    def test_whitespace_and_tags_collapsed(self):
        found = gate.authorization_phrases("<p>Sponsorship is <b>not</b>\n   available for\tthis position.</p>")
        self.assertEqual(len(found["restrictions"]), 1)

    def test_escaped_html_is_read_as_plain_text(self):
        found = gate.authorization_phrases("&lt;p&gt;We offer visa&lt;/p&gt;&lt;p&gt;sponsorship&lt;/p&gt;")
        self.assertEqual(len(found["offers"]), 1)

    def test_curly_quotes_normalised(self):
        found = gate.authorization_phrases("<p>“Employer sponsorship is provided” to new hires.</p>")
        self.assertEqual(len(found["offers"]), 1)

    def test_partial_phrase_does_not_match(self):
        self.assertEqual(gate.authorization_phrases("<p>Visa sponsorship may be available.</p>"), NO_PHRASES)


class Decision8OfferOnlyTests(Seeded, unittest.TestCase):
    """Decision 8: an offer phrase only is neither refused nor escalated; the phrase is recorded as evidence."""

    def offer_only_fixture(self):
        fixture = copy.deepcopy(self.fixture)
        posting = copy.deepcopy(fixture["cases"]["no_phrase_control"])
        posting["id"] = 9000099
        posting["content"] = posting["content"].replace("</ul>", "<li>We offer visa sponsorship for this role.</li></ul>", 1)
        fixture["cases"]["offer_only"] = posting
        return fixture

    def test_offer_only_is_approvable_and_recorded(self):
        fixture = self.offer_only_fixture()
        self.require_shortlisted("offer_only", fixture)
        proposal, record, evidence, (key,) = self.seeded(["offer_only"], fixture)
        result = gate.decide(proposal, record, sim(self.t0 + HOUR), evidence)
        self.assertEqual(result["outcome"], gate.APPROVABLE)
        self.assertIn("We offer visa sponsorship", str(result["postings"][key]["evidence"]))


class Decision9OrderTests(unittest.TestCase):
    """Decision 9: order by board name, then numeric posting ID, ascending."""

    def item(self, kind, board, pid, score=None):
        return {"board": board, "posting_id": pid, "kind": kind, "score": score,
                "requested_at": "2026-12-03T12:00:00+00:00"}

    def test_cannot_tell_by_board_then_numeric_id(self):
        items = [self.item("I cannot tell", "stripe", "999"), self.item("I cannot tell", "databricks", "1000"),
                 self.item("I cannot tell", "stripe", "1000"), self.item("I cannot tell", "databricks", "999")]
        order = [(i["board"], str(i["posting_id"])) for i in gate.order_queue(items)]
        self.assertEqual(order, [("databricks", "999"), ("databricks", "1000"), ("stripe", "999"), ("stripe", "1000")])

    def test_equal_scores_by_board_then_numeric_id(self):
        items = [self.item("shortlisted", "stripe", "5", 6), self.item("shortlisted", "databricks", "10", 6),
                 self.item("shortlisted", "databricks", "9", 6), self.item("shortlisted", "stripe", "1", 7)]
        order = [(i["board"], str(i["posting_id"])) for i in gate.order_queue(items)]
        self.assertEqual(order, [("stripe", "1"), ("databricks", "9"), ("databricks", "10"), ("stripe", "5")])

    def test_nov28_first_session(self):
        record = load_run_record()
        session = gate.plan_review_session(gate.review_items(record), sim(NOV28_REVIEW))
        self.assertEqual([(i["board"], str(i["posting_id"])) for i in session["presented"]],
                         [("stripe", "8128744"), ("databricks", "6545547002"), ("databricks", "8085877002"),
                          ("databricks", "8231231002"), ("databricks", "8482037002")])


class Decision10RevocationTests(Case12, unittest.TestCase):
    """Decision 10: only the owner can revoke; anyone else -> REFUSE."""

    def test_non_owner_revocation_is_refused(self):
        event = self.approve(NOV28_REVIEW)
        attempt = gate.revoke(event, sim(NOV28_REVIEW + HOUR), "claude-code")
        self.assertEqual(attempt["event"], "refusal")
        self.assertEqual(attempt["outcome"], gate.REFUSE)
        self.assertTrue(gate.check_use(event, self.proposal, sim(NOV28_REVIEW + 2 * HOUR), events=[attempt], run_record=self.record)["valid"])


class Decision12PauseTests(unittest.TestCase):
    """Decision 12: PAUSED in the JS5 folder root; status "started" when not paused."""

    def test_status_started_when_not_paused(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = gate.s0_check(tmp)
        self.assertEqual(result["status"], "started")

    def test_default_folder_is_the_js5_root(self):
        js5_root = pathlib.Path(gate.__file__).resolve().parent.parent
        self.assertFalse((js5_root / "PAUSED").exists(), "a real PAUSED file is present; this test cannot run")
        self.assertEqual(gate.s0_check()["status"], "started")
        self.assertEqual(pathlib.Path(gate.PROJECT_DIR).resolve(), js5_root)


class Decision13AuditLogTests(Case12, unittest.TestCase):
    """Decision 13: JSON lines; expiry is null on non-approval events."""

    def test_json_lines_and_null_expiry(self):
        approval = self.approve(NOV28_REVIEW)
        refusal = self.approve(NOV28_REVIEW, approver="claude-code")
        deferral = self.approve(at("2026-11-30T22:55:00+00:00"))
        revocation = gate.revoke(approval, sim(NOV28_REVIEW + HOUR), gate.OWNER)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "audit-log.jsonl"
            log = gate.AuditLog(path)
            for e in (approval, refusal, deferral, revocation):
                log.append(e)
            lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 4)
        saved = [json.loads(line) for line in lines]
        self.assertEqual([e["event"] for e in saved], ["approval", "refusal", "deferral", "revocation"])
        self.assertIsNotNone(saved[0]["expiry"])
        for e in saved[1:]:
            with self.subTest(event=e["event"]):
                self.assertIsNone(e["expiry"])


class Decision14FieldCheckTests(Case12, unittest.TestCase):
    """Decision 14: posting ID, board, title, location, score and R1-R7 are checked against the run record."""

    def changed(self, mutate):
        proposal = copy.deepcopy(self.proposal)
        mutate(proposal["postings"][0])
        return gate.decide(proposal, self.record, sim(NOV28_REVIEW), self.evidence)

    def test_one_field_changed_is_refused(self):
        changes = {
            "title": lambda p: p.update(title=p["title"] + " (changed)"),
            "location": lambda p: p.update(location="Dublin"),
            "score": lambda p: p.update(score=7),
        }
        for rule in ("R1", "R2", "R3", "R4", "R5", "R6", "R7"):
            changes[rule] = lambda p, r=rule: p["rules"].update({r: "changed"})
        for name, mutate in changes.items():
            with self.subTest(field=name):
                result = self.changed(mutate)
                self.assertEqual(result["outcome"], gate.REFUSE)
                self.assertTrue(any(name in str(r) for r in result["postings"][self.key]["reasons"]),
                                result["postings"][self.key]["reasons"])

    def test_board_changed_is_refused(self):
        result = self.changed(lambda p: p.update(board="databricks"))
        self.assertEqual(result["outcome"], gate.REFUSE)

    def test_unchanged_proposal_passes_the_field_check(self):
        self.assertEqual(gate.decide(self.proposal, self.record, sim(NOV28_REVIEW), self.evidence)["outcome"],
                         gate.APPROVABLE)


if __name__ == "__main__":
    unittest.main()
