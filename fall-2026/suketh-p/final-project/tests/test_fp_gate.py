"""The gate (plan Task 11; the student's rule 11), written before fineprint/gate.py existed.

Every posting, result, open status and verdict here is SIMULATED: CONSTRUCTED for the test, not a
real posting, not Claude output and not a decision by the student. The approver's name is the one
rule 11 names; no test stands for the student deciding anything."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from fineprint import gate

APPROVER = "Suketh Reddy Produtoor"
ISSUED = "2026-12-15T12:00:00Z"
NOW = "2026-12-15T13:00:00Z"
CHECKED = "2026-12-15T12:30:00Z"
GH_KEY = "greenhouse/simulated 101"
ASHBY_URL = "https://jobs.ashbyhq.com/simulated/6f1e2d3c-4b5a-4c6d-8e7f-0a1b2c3d4e5f"
SILENT = "sponsorship: I cannot tell whether this role offers sponsorship."


def citizen_record():
    return {"kind": "record", "category": "citizenship", "claim": "SIMULATED claim.",
            "quote": "Applicants must be US citizens.", "source_field": "description", "strength": "required",
            "alternatives": [], "value": {"requires": "us_citizen"}, "flags": []}


def result(n=101, outcome="worth a look", *, board="greenhouse/simulated", key=None, flags=(), open_state="open",
           checked_at=CHECKED, title=None):
    """One SIMULATED read_posting result with its posting and an open status (Task 12's shape)."""
    key = key or str(n)
    resolved = {"sponsorship": {"kind": "abstain", "category": "sponsorship",
                                "reason": "I cannot tell whether this role offers sponsorship."}}
    reasons = []
    if outcome == "ruled out":
        resolved["citizenship"] = citizen_record()
        reasons = ["citizenship: does not meet: requires US citizenship; Alex holds neither (rule 8) "
                   "(quote: \"Applicants must be US citizens.\")"]
    found = {"posting": {"board": board, "key": key, "title": title or f"SIMULATED Engineer {n}",
                         "location": "Boston, MA", "captured_at": "2026-12-13T16:00:00Z",
                         "text_sha256": f"{n:064d}"},
             "exit": "resolved", "decision": {"outcome": outcome, "reasons": reasons, "flags": list(flags)},
             "resolved": resolved, "unresolved": [], "refusals": [], "turns": 1, "reason": "SIMULATED"}
    if open_state is not None:
        found["open_status"] = {"state": open_state, "checked_at": checked_at, "source": "own-address",
                                "evidence": {"path": "runs/SIMULATED-open/raw/x.body.gz", "sha256": "a" * 64}}
    return found


class GateTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def proposal(self, *results, proposal_id="P1", issued_at=ISSUED):
        return gate.new_proposal(proposal_id, list(results) or [result()], issued_at=issued_at)

    def decide(self, proposal, verdicts=None, *, fingerprint=None, acknowledged=(), approver=APPROVER, now=NOW):
        if fingerprint is None:
            fingerprint = gate.review_page(proposal)[1]
        return gate.decide(proposal, fingerprint=fingerprint, verdicts=verdicts if verdicts is not None else {},
                           acknowledged=acknowledged, approver=approver, now=now, root=self.root)

    def shortlist(self):
        path = self.root / "shortlist" / "shortlist.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def log(self):
        path = self.root / "proposals" / "decisions.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


class ProposalTest(GateTestCase):
    def test_more_than_eight_refused(self):
        eight = [result(100 + n) for n in range(8)]
        self.assertEqual(len(gate.new_proposal("P1", eight, issued_at=ISSUED)["postings"]), 8)
        with self.assertRaises(ValueError):
            gate.new_proposal("P1", eight + [result(200)], issued_at=ISSUED)
        for bad in ({"proposal_id": "P1", "results": []},
                    {"proposal_id": "../P1", "results": [result()]},
                    {"proposal_id": "P1", "results": [result()], "issued_at": "2026-12-15 12:00"},
                    {"proposal_id": "P1", "results": [result(), result()]}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    gate.new_proposal(bad["proposal_id"], bad["results"], issued_at=bad.get("issued_at", ISSUED))
        self.assertEqual(gate.new_proposal("P1", [result()], issued_at=ISSUED)["expires_at"], "2026-12-16T12:00:00Z")

    def test_page_is_deterministic_and_hash_is_of_its_bytes(self):
        import hashlib
        proposal = self.proposal(result(101), result(102, "ruled out"))
        page, fingerprint = gate.review_page(proposal)
        self.assertEqual(gate.review_page(copy.deepcopy(proposal)), (page, fingerprint))
        self.assertEqual(fingerprint, hashlib.sha256(page.encode("utf-8")).hexdigest())
        self.assertNotIn(fingerprint, page)

    def test_any_change_to_the_proposal_changes_the_fingerprint(self):
        proposal = self.proposal(result(101))
        _page, fingerprint = gate.review_page(proposal)
        for change in (lambda p: p["postings"][0]["result"]["decision"]["reasons"].append("SIMULATED reason"),
                       lambda p: p["postings"][0]["result"]["open_status"].update(checked_at="2026-12-15T12:31:00Z"),
                       lambda p: p["postings"][0]["result"]["posting"].update(location="London, UK"),
                       lambda p: p["postings"][0]["result"].update(refusals=[{"rule": "SIMULATED"}])):
            changed = copy.deepcopy(proposal)
            change(changed)
            with self.subTest(change=change):
                self.assertNotEqual(gate.review_page(changed)[1], fingerprint)

    def test_page_shows_what_the_decision_rests_on(self):
        worth = result(101, flags=[SILENT])
        worth["decision"]["reasons"] = ["location: meets: SIMULATED comparison (quote: \"Boston, MA\")"]
        worth["resolved"]["location"] = {"kind": "record", "category": "location", "claim": "SIMULATED claim.",
                                         "quote": "Boston, MA", "source_field": "location", "strength": "required",
                                         "alternatives": [], "value": {"country": "US", "setting": "onsite"},
                                         "flags": []}
        ashby_result = result(7, board="ashby/simulated", key=ASHBY_URL, open_state=None)
        page, fingerprint = gate.review_page(self.proposal(worth, result(102, "ruled out"), ashby_result))
        for words in ("SIMULATED Engineer 101", "greenhouse/simulated 101", "Boston, MA", "2026-12-13T16:00:00Z",
                      "https://boards-api.greenhouse.io/v1/boards/simulated/jobs/101", f"{101:064d}",
                      "worth a look", "location: meets: SIMULATED comparison", "\"Boston, MA\"", "required",
                      SILENT, "I cannot tell whether this role offers sponsorship.", "open", CHECKED,
                      "ruled out", "no verdict needed", "Applicants must be US citizens.",
                      f"ashby/simulated {ASHBY_URL}", "not checked", "Suketh Reddy Produtoor", "2026-12-16T12:00:00Z"):
            with self.subTest(words=words):
                self.assertIn(words, page)


class ProposalLevelTest(GateTestCase):
    def test_wrong_approver_not_accepted(self):
        verdict = self.decide(self.proposal(), {GH_KEY: "approve"}, approver="Someone Else")
        self.assertFalse(verdict["accepted"])
        self.assertEqual((verdict["shortlisted"], verdict["deferred"], verdict["refused"]), ([], [], []))
        self.assertTrue(any("approver" in reason for reason in verdict["reasons"]), verdict["reasons"])
        self.assertIsNone(self.shortlist())

    def test_exactly_24_hours_is_not_expired(self):
        proposal = self.proposal(result(checked_at="2026-12-16T11:00:00Z"))
        verdict = self.decide(proposal, {GH_KEY: "approve"}, now="2026-12-16T12:00:00Z")
        self.assertTrue(verdict["accepted"], verdict["reasons"])
        self.assertEqual(verdict["shortlisted"], [GH_KEY])
        late = self.proposal(result(checked_at="2026-12-16T11:00:00Z"), proposal_id="P2")
        verdict = self.decide(late, {GH_KEY: "approve"}, now="2026-12-16T12:00:01Z")
        self.assertFalse(verdict["accepted"])
        self.assertTrue(any(reason.startswith("proposal expired") for reason in verdict["reasons"]))

    # Added on 2026-12-17, after the code: it pins a refusal packet/gates.md lists and no test covered.
    # It passed on its first run.
    def test_unreadable_decision_time_is_not_accepted(self):
        verdict = self.decide(self.proposal(), {GH_KEY: "approve"}, now="not a time")
        self.assertFalse(verdict["accepted"])
        self.assertEqual((verdict["shortlisted"], verdict["deferred"], verdict["refused"]), ([], [], []))
        self.assertTrue(any(reason.startswith("the decision time cannot be read") for reason in verdict["reasons"]),
                        verdict["reasons"])
        self.assertIsNone(self.shortlist())
        self.assertEqual(len(self.log()), 1)

    def test_fingerprint_differs(self):
        verdict = self.decide(self.proposal(), {GH_KEY: "approve"}, fingerprint="0" * 64)
        self.assertFalse(verdict["accepted"])
        self.assertTrue(any(reason.startswith("fingerprint differs") for reason in verdict["reasons"]))

    def test_unknown_verdict_or_key_is_not_accepted(self):
        for verdicts, acknowledged in (({GH_KEY: "yes"}, ()), ({"greenhouse/simulated 999": "approve"}, ()),
                                       ({GH_KEY: "approve"}, ("greenhouse/simulated 999",))):
            with self.subTest(verdicts=verdicts, acknowledged=acknowledged):
                verdict = self.decide(self.proposal(), verdicts, acknowledged=acknowledged)
                self.assertFalse(verdict["accepted"])
                self.assertEqual(verdict["shortlisted"], [])
        self.assertIsNone(self.shortlist())


class PerPostingTest(GateTestCase):
    def test_open_status_exactly_6_hours_is_fresh(self):
        fresh = self.decide(self.proposal(result(checked_at="2026-12-15T07:00:00Z")), {GH_KEY: "approve"})
        self.assertEqual(fresh["shortlisted"], [GH_KEY], fresh["reasons"])
        stale = self.decide(self.proposal(result(checked_at="2026-12-15T06:59:59Z"), proposal_id="P2"),
                            {GH_KEY: "approve"})
        self.assertEqual((stale["shortlisted"], stale["deferred"]), ([], [GH_KEY]))
        self.assertTrue(any("open-status check too old" in reason for reason in stale["reasons"]))

    def test_open_status_missing_unverified_or_gone(self):
        for n, (state, bucket) in enumerate(((None, "deferred"), ("unverified", "deferred"), ("gone", "refused"))):
            with self.subTest(state=state):
                verdict = self.decide(self.proposal(result(open_state=state), proposal_id=f"P{n}"),
                                      {GH_KEY: "approve"})
                self.assertTrue(verdict["accepted"])
                self.assertEqual(verdict[bucket], [GH_KEY])
                self.assertEqual(verdict["shortlisted"], [])

    def test_unacknowledged_sponsorship_unknown_is_deferred(self):
        verdict = self.decide(self.proposal(result(flags=[SILENT])), {GH_KEY: "approve"})
        self.assertEqual((verdict["shortlisted"], verdict["deferred"]), ([], [GH_KEY]))
        later = "sponsorship: no sponsorship at hire; sponsorship for later employment is unknown"
        verdict = self.decide(self.proposal(result(flags=[later]), proposal_id="P2"), {GH_KEY: "approve"},
                              acknowledged=[GH_KEY])
        self.assertEqual(verdict["shortlisted"], [GH_KEY], verdict["reasons"])

    def test_approving_a_ruled_out_posting_is_refused(self):
        verdict = self.decide(self.proposal(result(outcome="ruled out")), {GH_KEY: "approve"})
        self.assertEqual((verdict["refused"], verdict["shortlisted"]), ([GH_KEY], []))
        self.assertTrue(any("ruled out" in reason for reason in verdict["reasons"]))

    def test_a_ruled_out_posting_needs_no_verdict(self):
        verdict = self.decide(self.proposal(result(outcome="ruled out")), {})
        self.assertEqual(verdict["ruled_out"], [GH_KEY])
        self.assertEqual((verdict["deferred"], verdict["refused"], verdict["shortlisted"]), ([], [], []))
        moved = self.decide(self.proposal(result(outcome="ruled out"), proposal_id="P2"), {GH_KEY: "defer"})
        self.assertEqual(moved["deferred"], [GH_KEY])

    def test_refusal_wins_over_deferral(self):
        cases = ((result(open_state="unverified"), "refuse"),
                 (result(open_state="gone", flags=[SILENT]), "approve"),
                 (result(outcome="ruled out", checked_at="2026-12-14T00:00:00Z"), "approve"))
        for n, (found, said) in enumerate(cases):
            with self.subTest(case=n):
                verdict = self.decide(self.proposal(found, proposal_id=f"P{n}"), {GH_KEY: said})
                self.assertEqual((verdict["refused"], verdict["deferred"]), ([GH_KEY], []))

    def test_missing_verdict_is_deferred(self):
        verdict = self.decide(self.proposal(result(101), result(102, outcome="needs a person")),
                              {GH_KEY: "approve"})
        self.assertEqual(verdict["shortlisted"], [GH_KEY])
        self.assertEqual(verdict["deferred"], ["greenhouse/simulated 102"])


class WritesTest(GateTestCase):
    def test_only_an_accepted_decision_writes_the_shortlist(self):
        self.decide(self.proposal(), {GH_KEY: "approve"}, fingerprint="0" * 64)
        self.assertIsNone(self.shortlist())
        proposal = self.proposal()
        fingerprint = gate.review_page(proposal)[1]
        verdict = self.decide(proposal, {GH_KEY: "approve"})
        self.assertTrue(verdict["accepted"])
        entries = self.shortlist()["entries"]
        self.assertEqual(entries, [{"board": "greenhouse/simulated", "key": "101", "title": "SIMULATED Engineer 101",
                                    "proposal_id": "P1", "fingerprint": fingerprint, "decided_at": NOW}])
        self.assertEqual([p.name for p in (self.root / "shortlist").iterdir()], ["shortlist.json"])
        # A second proposal adds its own; a posting already listed is not listed twice.
        self.decide(self.proposal(result(101), result(103), proposal_id="P2"),
                    {GH_KEY: "approve", "greenhouse/simulated 103": "approve"})
        self.assertEqual([(e["key"], e["proposal_id"]) for e in self.shortlist()["entries"]],
                         [("101", "P1"), ("103", "P2")])

    def test_every_decision_is_logged_never_rewritten(self):
        self.decide(self.proposal(), {GH_KEY: "approve"}, approver="Someone Else")
        first = (self.root / "proposals" / "decisions.jsonl").read_bytes()
        self.decide(self.proposal(), {GH_KEY: "approve"})
        after = (self.root / "proposals" / "decisions.jsonl").read_bytes()
        self.assertTrue(after.startswith(first))
        log = self.log()
        self.assertEqual([(entry["proposal_id"], entry["accepted"]) for entry in log], [("P1", False), ("P1", True)])
        self.assertEqual(log[1]["shortlisted"], [GH_KEY])
        self.assertEqual(log[1]["approver"], APPROVER)

    def test_a_decided_proposal_cannot_be_decided_again(self):
        proposal = self.proposal()
        self.assertTrue(self.decide(proposal, {GH_KEY: "defer"})["accepted"])
        again = self.decide(proposal, {GH_KEY: "approve"})
        self.assertFalse(again["accepted"])
        self.assertTrue(any(reason.startswith("already decided") for reason in again["reasons"]))
        self.assertIsNone(self.shortlist())
        self.assertEqual(len(self.log()), 2)


if __name__ == "__main__":
    unittest.main()
