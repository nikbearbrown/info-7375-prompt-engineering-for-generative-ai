"""Claude Code's tests for jobwatch/gate.py, written before the gate's code.

They follow the interface in GATE-INTERFACE.md (commit ae144d40) and the rules in the student's
APPROVAL.md (commit 1159d142) and REGISTER.md (commit bae0670e). The student's own test,
tests/test_gate_student.py (commit 1a0e3f5f), came first. It covers one case: an approval does
not carry over to a proposal changed after the decision. These tests cover the rest: each outcome
and its reasons, the order between outcomes, single-use decision IDs, the pause switch, and the
one file the gate may write.

Every posting here is synthetic. Times are UTC."""

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from jobwatch import gate

APPROVER = "Suketh Reddy Produtoor"
ISSUED = "2026-12-11T14:00:00Z"
EXPIRES = "2026-12-12T14:00:00Z"
DECIDED = "2026-12-11T14:05:00Z"
NOW = "2026-12-11T14:10:00Z"
CHECKED = "2026-12-11T13:00:00Z"      # 70 minutes before NOW, the same New York day
SCOPE = {"boards": ["greenhouse/anthropic", "greenhouse/databricks", "ashby/linear"],
         "capture_run": "SYNTHETIC", "captured_at": "2026-12-11T12:30:00Z",
         "filter_version": "SYNTHETIC", "persona_sha256": "c" * 64}
LINEAR_URL = "https://jobs.ashbyhq.com/linear/00000000-0000-4000-8000-000000000001"
BOUND = object()                      # "a decision bound to the proposal as it stands"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def evidence(name):
    return {"path": f"runs/SYNTHETIC/raw/{name}.json", "sha256": sha(name)}


def item(key="1001", board="greenhouse/anthropic", **changes):
    """A synthetic posting whose four checks pass. Each keyword names a check and the fields to
    change in it; the rest of that check, its evidence included, stays as it is."""
    made = {
        "board": board,
        "key": key,
        "title": "Machine Learning Engineer",
        "location": "Boston, MA",
        "url": f"https://job-boards.greenhouse.io/{board.split('/')[1]}/jobs/{key}",
        "content_sha256": sha(f"posting {key}"),
        "checks": {
            "live": {"status": "live", "checked_at": CHECKED, "evidence": evidence(f"lookup-{key}")},
            "location": {"status": "match", "passage": "Boston, MA", "evidence": evidence(f"posting-{key}")},
            "authorization": {"status": "sponsors", "passage": "We sponsor visas.",
                              "evidence": evidence(f"posting-{key}")},
            "pay": {"status": "stated", "passage": "$150,000 — $200,000 USD", "evidence": evidence(f"posting-{key}")},
        },
    }
    for name, fields in changes.items():
        made["checks"][name].update(fields)
    return made


def linear(**changes):
    live = dict({"status": "listed"}, **changes.pop("live", {}))
    made = item(LINEAR_URL, board="ashby/linear", live=live, **changes)
    made["url"] = LINEAR_URL
    return made


def without(made, *path):
    """A copy of a posting with one field taken out, e.g. without(item(), "checks", "pay", "evidence")."""
    made = copy.deepcopy(made)
    holder = made
    for step in path[:-1]:
        holder = holder[step]
    del holder[path[-1]]
    return made


def proposal_of(*items, proposal_id="P-TEST-1", **options):
    return gate.new_proposal(proposal_id, items=list(items) or [item()], scope=copy.deepcopy(SCOPE),
                             issued_at=ISSUED, **options)


def decision_for(proposal, decision_id="D-TEST-1", verdict="approve", **options):
    return gate.new_decision(proposal, decision_id=decision_id, approver=APPROVER, verdict=verdict,
                             decided_at=DECIDED, **options)


class ProposalTest(unittest.TestCase):
    def test_a_proposal_records_action_target_reason_effects_rollback_and_expiry(self):
        proposal = proposal_of()
        self.assertEqual(proposal["id"], "P-TEST-1")
        self.assertEqual(proposal["target"], "approved/P-TEST-1.md")
        self.assertIn("applies to nothing", proposal["action"])
        for field in ("reason", "effects", "rollback"):
            self.assertTrue(proposal[field].strip(), field)
        self.assertEqual((proposal["issued_at"], proposal["expires_at"]), (ISSUED, EXPIRES))
        self.assertEqual(proposal["scope"], SCOPE)
        self.assertEqual(proposal_of(reason="kept by the filter")["reason"], "kept by the filter")

    def test_the_batch_records_its_number_size_queue_and_deferred_keys(self):
        proposal = proposal_of(item("1"), item("2"), batch=2, queue_total=11,
                               deferred_keys=["greenhouse/anthropic 9"])
        self.assertEqual(proposal["batch"], {"index": 2, "size": 2, "queue_total": 11,
                                             "deferred_keys": ["greenhouse/anthropic 9"]})
        self.assertEqual(proposal_of()["batch"], {"index": 1, "size": 1, "queue_total": 1, "deferred_keys": []})

    def test_the_evidence_list_names_each_saved_file_once_in_path_order(self):
        proposal = proposal_of(item("2"), item("1"))
        self.assertEqual(proposal["evidence"], [evidence("lookup-1"), evidence("lookup-2"),
                                                evidence("posting-1"), evidence("posting-2")])

    def test_the_proposal_keeps_its_own_copy_of_the_postings_and_scope(self):
        mine, scope = item(), copy.deepcopy(SCOPE)
        proposal = gate.new_proposal("P-TEST-1", items=[mine], scope=scope, issued_at=ISSUED)
        mine["location"] = "London, UK"
        scope["capture_run"] = "OTHER"
        self.assertEqual(proposal["items"][0]["location"], "Boston, MA")
        self.assertEqual(proposal["scope"]["capture_run"], "SYNTHETIC")

    def test_a_malformed_proposal_is_refused_before_any_decision(self):
        base = dict(items=[item()], scope=copy.deepcopy(SCOPE), issued_at=ISSUED)
        cases = {
            "an empty batch": dict(items=[]),
            "postings that are not a list": dict(items={"greenhouse/anthropic 1001": item()}),
            "a posting that is not a dict": dict(items=["greenhouse/anthropic 1001"]),
            "a posting without a title": dict(items=[without(item(), "title")]),
            "a key that is not text": dict(items=[dict(item(), key=1001)]),
            "an unknown posting field": dict(items=[dict(item(), salary="high")]),
            "a URL that is not HTTPS": dict(items=[dict(item(), url="http://example.com/jobs/1001")]),
            "a content hash that is not SHA-256": dict(items=[dict(item(), content_sha256="abc")]),
            "the same posting twice": dict(items=[item(), item()]),
            "checks that are not a dict": dict(items=[dict(item(), checks=["live"])]),
            "an unknown check": dict(items=[dict(item(), checks=dict(item()["checks"], salary={"status": "x"}))]),
            "a check that is not a dict": dict(items=[dict(item(), checks=dict(item()["checks"], live="live"))]),
            "an unknown check status": dict(items=[item(location={"status": "probably fine"})]),
            "an unknown field in a check": dict(items=[item(pay={"text": "$1"})]),
            "a passage that is not text": dict(items=[item(pay={"passage": ["$1"]})]),
            "a liveness check without its time": dict(items=[without(item(), "checks", "live", "checked_at")]),
            "a malformed liveness time": dict(items=[item(live={"checked_at": "this morning"})]),
            "evidence that is not a dict": dict(items=[item(pay={"evidence": "runs/x.json"})]),
            "evidence without its path": dict(items=[without(item(), "checks", "pay", "evidence", "path")]),
            "an evidence hash that is not SHA-256": dict(items=[item(pay={"evidence": {"path": "x", "sha256": "0"}})]),
            "an unknown evidence field": dict(items=[item(pay={"evidence": dict(evidence("x"), note="hi")})]),
            "a malformed issue time": dict(issued_at="2026-12-11 14:00"),
            "an issue time with one-digit fields": dict(issued_at="2026-12-1T14:00:00Z"),
            "a scope that is not a dict": dict(scope=["greenhouse/anthropic"]),
            "a batch number below 1": dict(batch=0),
            "a queue shorter than the batch": dict(queue_total=0),
            "deferred keys that are not text": dict(deferred_keys=[9]),
            "an empty reason": dict(reason=" "),
        }
        for name, changes in cases.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                gate.new_proposal("P-TEST-1", **dict(base, **changes))
        for bad in ("", "../escape", "a/b", "x" * 65, ".hidden"):
            with self.subTest(proposal_id=bad), self.assertRaises(ValueError):
                gate.new_proposal(bad, **base)

    def test_evidence_may_name_the_field_and_span_it_comes_from(self):
        located = dict(evidence("posting-1001"), field="location.name", span=[0, 10])
        proposal = proposal_of(item(location={"evidence": located}))
        self.assertEqual(proposal["items"][0]["checks"]["location"]["evidence"], located)


class FingerprintTest(unittest.TestCase):
    def test_the_fingerprint_is_the_sha256_of_the_canonical_json(self):
        proposal = proposal_of()
        canonical = json.dumps(proposal, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        self.assertEqual(gate.fingerprint(proposal), sha(canonical))

    def test_key_order_does_not_change_the_fingerprint(self):
        proposal = proposal_of()
        reordered = dict(reversed(list(copy.deepcopy(proposal).items())))
        self.assertEqual(gate.fingerprint(reordered), gate.fingerprint(proposal))

    def test_any_change_to_the_proposal_changes_the_fingerprint(self):
        base = proposal_of(item("1"), item("2"))
        changes = {
            "a posting's location": lambda p: p["items"][0].__setitem__("location", "London, UK"),
            "the order of the postings": lambda p: p["items"].reverse(),
            "the expiry": lambda p: p.__setitem__("expires_at", "2026-12-13T14:00:00Z"),
            "the scope": lambda p: p["scope"].__setitem__("capture_run", "OTHER"),
            "the target": lambda p: p.__setitem__("target", "approved/other.md"),
            "an evidence hash": lambda p: p["items"][1]["checks"]["pay"]["evidence"].__setitem__("sha256", "0" * 64),
            "the liveness time in the proposal": lambda p: p["items"][0]["checks"]["live"].__setitem__(
                "checked_at", "2026-12-11T13:00:01Z"),
        }
        for name, change in changes.items():
            with self.subTest(change=name):
                changed = copy.deepcopy(base)
                change(changed)
                self.assertNotEqual(gate.fingerprint(changed), gate.fingerprint(base))


class DecisionTest(unittest.TestCase):
    def test_a_decision_binds_the_proposal_as_it_is_at_that_moment(self):
        proposal = proposal_of()
        decision = decision_for(proposal, acknowledged=["greenhouse/anthropic 1001"])
        self.assertEqual(decision, {
            "decision_id": "D-TEST-1", "approver": APPROVER, "verdict": "approve", "proposal_id": "P-TEST-1",
            "fingerprint": gate.fingerprint(proposal), "scope": SCOPE, "expires_at": EXPIRES,
            "decided_at": DECIDED, "acknowledged": ["greenhouse/anthropic 1001"],
        })
        proposal["scope"]["capture_run"] = "CHANGED LATER"
        self.assertEqual(decision["scope"], SCOPE)
        self.assertEqual(decision_for(proposal_of())["acknowledged"], [])

    def test_a_malformed_decision_is_refused(self):
        cases = {
            "an unknown verdict": dict(verdict="yes"),
            "a decision ID that is not a plain name": dict(decision_id="../D-TEST-1"),
            "a malformed decision time": dict(decided_at="just now"),
            "acknowledgements that are not a list": dict(acknowledged="greenhouse/anthropic 1001"),
        }
        for name, changes in cases.items():
            with self.subTest(case=name), self.assertRaises(ValueError):
                gate.new_decision(proposal_of(), **dict(dict(decision_id="D-TEST-1", approver=APPROVER,
                                                             verdict="approve", decided_at=DECIDED), **changes))


class DecideTest(unittest.TestCase):
    def setUp(self):
        self.root = self.fresh_root()

    def fresh_root(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return Path(folder.name)

    def decide(self, proposal, decision=BOUND, now=NOW):
        if decision is BOUND:
            decision = decision_for(proposal)
        return gate.decide(proposal, decision, root=self.root, now=now)

    def written(self):
        return (self.root / "approved" / "P-TEST-1.md").read_text(encoding="utf-8")

    def assertOutcome(self, result, outcome, reason_start):
        self.assertEqual(result["outcome"], outcome, result["reasons"])
        self.assertTrue(any(reason.startswith(reason_start) for reason in result["reasons"]), result["reasons"])
        self.assertIsNone(result["published"])
        self.assertFalse((self.root / "approved").exists())

    def run_cases(self, outcome, cases):
        """Each case: (the reason it must give, a function returning proposal and decision, setup steps)."""
        for reason, make, *setup in cases:
            with self.subTest(reason=reason):
                self.root = self.fresh_root()
                for step in setup:
                    step(self.root)
                proposal, decision = make()
                self.assertOutcome(self.decide(proposal, decision), outcome, reason)

    def test_an_approved_batch_is_written_once_with_what_the_approver_saw(self):
        proposal = proposal_of(item("1"), item("2"))
        result = self.decide(proposal)
        self.assertEqual(result, {"outcome": "APPROVED", "reasons": [], "published": "approved/P-TEST-1.md"})
        written = self.written()
        for text in (gate.fingerprint(proposal), "D-TEST-1", APPROVER, NOW, "applies to nothing",
                     "https://job-boards.greenhouse.io/anthropic/jobs/1",
                     "https://job-boards.greenhouse.io/anthropic/jobs/2",
                     sha("posting 1"), "$150,000 — $200,000 USD", proposal["rollback"]):
            self.assertIn(text, written)

    def test_every_gate_run_leaves_a_receipt_and_a_decision_id_works_once(self):
        first = proposal_of()
        self.assertEqual(self.decide(first)["outcome"], "APPROVED")
        second = proposal_of(proposal_id="P-TEST-2")
        reused = self.decide(second)
        self.assertEqual(reused["outcome"], "REFUSED")
        self.assertTrue(any(r.startswith("decision ID already used") for r in reused["reasons"]), reused)
        self.assertIsNone(reused["published"])
        self.assertFalse((self.root / "approved" / "P-TEST-2.md").exists())
        self.assertEqual(self.decide(second, None)["outcome"], "DEFERRED")
        lines = (self.root / "proposals" / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
        receipts = [json.loads(line) for line in lines]
        self.assertEqual([(r["outcome"], r["proposal_id"], r["decision_id"]) for r in receipts],
                         [("APPROVED", "P-TEST-1", "D-TEST-1"), ("REFUSED", "P-TEST-2", "D-TEST-1"),
                          ("DEFERRED", "P-TEST-2", None)])
        self.assertEqual(receipts[0]["proposal_fingerprint"], gate.fingerprint(first))
        self.assertEqual(receipts[0]["published"], "approved/P-TEST-1.md")
        self.assertEqual(receipts[1]["reasons"], reused["reasons"])
        self.assertEqual({r["gate_ran_at"] for r in receipts}, {NOW})

    def test_an_approved_list_is_never_replaced(self):
        proposal = proposal_of()
        self.decide(proposal)
        before = (self.root / "approved" / "P-TEST-1.md").read_bytes()
        second = self.decide(proposal, decision_for(proposal, decision_id="D-TEST-2"))
        self.assertEqual(second["outcome"], "REFUSED")
        self.assertTrue(any(r.startswith("approved list already written") for r in second["reasons"]), second)
        self.assertEqual((self.root / "approved" / "P-TEST-1.md").read_bytes(), before)

    def test_each_refusal(self):
        def changed_decision(**changes):
            proposal = proposal_of()
            return lambda: (proposal, dict(decision_for(proposal), **changes))

        def changed_proposal(change):
            proposal = proposal_of()
            change(proposal)
            return lambda: (proposal, decision_for(proposal))

        def changed_posting(made):
            proposal = proposal_of(made)
            return lambda: (proposal, decision_for(proposal))

        self.run_cases("REFUSED", [
            ("declined by the approver", changed_decision(verdict="refuse")),
            ("verdict not recognised", changed_decision(verdict="yes")),
            ("approver not allowed", changed_decision(approver="Someone Else")),
            ("decision ID missing", changed_decision(decision_id="")),
            ("proposal ID differs", changed_decision(proposal_id="P-OTHER")),
            ("fingerprint differs", changed_decision(fingerprint="0" * 64)),
            ("scope differs", changed_decision(scope={"boards": []})),
            ("expiry differs", changed_decision(expires_at="2026-12-30T00:00:00Z")),
            ("target is not approved/P-TEST-1.md", changed_proposal(lambda p: p.__setitem__("target", "../out.md"))),
            ("proposal ID is not a plain name", changed_proposal(lambda p: p.__setitem__("id", "../out"))),
            ("greenhouse/anthropic 1001: unavailable at its own address",
             changed_posting(item(live={"status": "unavailable"}))),
            ("greenhouse/anthropic 1001: location mismatch", changed_posting(item(location={"status": "mismatch"}))),
            ("greenhouse/anthropic 1001: authorization mismatch (does-not-sponsor)",
             changed_posting(item(authorization={"status": "does-not-sponsor"}))),
            ("greenhouse/anthropic 1001: authorization mismatch (citizen-or-clearance)",
             changed_posting(item(authorization={"status": "citizen-or-clearance"}))),
            ("greenhouse/other 1001: board outside the proposal's scope",
             changed_posting(item(board="greenhouse/other"))),
        ])
        self.assertFalse((self.root.parent / "out.md").exists())

    def test_an_approval_expires_24_hours_after_the_proposal_is_issued(self):
        proposal = proposal_of()
        self.assertOutcome(self.decide(proposal, now=EXPIRES), "REFUSED", "approval expired")
        self.root = self.fresh_root()
        just_before = self.decide(proposal, now="2026-12-12T13:59:59Z")
        self.assertFalse(any(r.startswith("approval expired") for r in just_before["reasons"]), just_before)

    def test_qualified_or_conflicting_sponsorship_wording_is_escalated(self):
        cases = []
        for status in ("hedged", "ambiguous"):
            proposal = proposal_of(item(authorization={"status": status}))
            cases.append((f"greenhouse/anthropic 1001: sponsorship wording is {status}",
                          lambda p=proposal: (p, decision_for(p))))
        self.run_cases("ESCALATED", cases)

    def test_each_deferral(self):
        def bound(made, verdict="approve"):
            proposal = proposal_of(made)
            return lambda: (proposal, decision_for(proposal, verdict=verdict))

        def pause(root):
            (root / "PAUSE").write_text("paused by the owner\n", encoding="utf-8")

        stale = "2026-12-11T08:09:59Z"   # 6 hours and 1 second before NOW
        nine = proposal_of(*[item(str(n)) for n in range(1, 10)])
        self.run_cases("DEFERRED", [
            ("awaiting the approver's decision", lambda: (proposal_of(), None)),
            ("deferred by the approver", bound(item(), verdict="defer")),
            ("the project is paused", bound(item()), pause),
            ("greenhouse/anthropic 1001: evidence missing (live, location, authorization, pay)",
             bound(without(item(), "checks"))),
            ("greenhouse/anthropic 1001: evidence missing (content hash)", bound(without(item(), "content_sha256"))),
            ("greenhouse/anthropic 1001: evidence missing (pay)", bound(without(item(), "checks", "pay", "evidence"))),
            ("greenhouse/anthropic 1001: evidence missing (location)", bound(without(item(), "checks", "location"))),
            ("greenhouse/anthropic 1001: liveness unverified", bound(item(live={"status": "unverified"}))),
            ("greenhouse/anthropic 1001: liveness unverified (Greenhouse needs a 200",
             bound(item(live={"status": "listed"}))),
            (f"ashby/linear {LINEAR_URL}: liveness unverified (Linear needs a listing",
             bound(linear(live={"status": "live"}))),
            ("greenhouse/anthropic 1001: liveness evidence is older than 6 hours", bound(item(live={"checked_at": stale}))),
            ("greenhouse/anthropic 1001: location needs clarification", bound(item(location={"status": "unclear"}))),
            ("greenhouse/anthropic 1001: sponsorship unknown and not acknowledged",
             bound(item(authorization={"status": "silent"}))),
            ("the batch has 9 postings; the review budget is 8", lambda: (nine, decision_for(nine))),
        ])

    def test_liveness_evidence_exactly_6_hours_old_still_counts(self):
        result = self.decide(proposal_of(item(live={"checked_at": "2026-12-11T08:10:00Z"})))
        self.assertEqual(result["outcome"], "APPROVED", result["reasons"])

    def test_a_linear_listing_counts_only_from_the_same_new_york_day(self):
        late = linear(live={"checked_at": "2026-12-12T04:30:00Z"})            # 23:30 in New York, 11 December
        result = self.decide(proposal_of(late), now="2026-12-12T05:40:00Z")   # 00:40 in New York, 12 December
        self.assertOutcome(result, "DEFERRED", f"ashby/linear {LINEAR_URL}: listed in a capture from another day")
        self.root = self.fresh_root()
        same_day = self.decide(proposal_of(linear()))
        self.assertEqual(same_day["outcome"], "APPROVED", same_day["reasons"])
        self.assertIn("listed as of " + CHECKED, self.written())

    def test_silent_sponsorship_acknowledged_in_the_decision_can_be_approved(self):
        proposal = proposal_of(item(authorization={"status": "silent", "passage": ""}))
        result = self.decide(proposal, decision_for(proposal, acknowledged=["greenhouse/anthropic 1001"]))
        self.assertEqual(result["outcome"], "APPROVED", result["reasons"])
        self.assertIn("sponsorship unknown", self.written())

    def test_pay_is_shown_but_never_decides(self):
        for status, passage, shown in (("placeholder", "$1 — $2 USD", "$1 — $2 USD (pay unverified)"),
                                       ("not stated", "", "pay not stated")):
            with self.subTest(status=status):
                self.root = self.fresh_root()
                result = self.decide(proposal_of(item(pay={"status": status, "passage": passage})))
                self.assertEqual(result["outcome"], "APPROVED", result["reasons"])
                self.assertIn(shown, self.written())

    def test_refusal_wins_over_escalation_and_deferral_and_every_reason_is_kept(self):
        proposal = proposal_of(item("1", live={"status": "unavailable"}), item("2", authorization={"status": "hedged"}),
                               item("3", location={"status": "unclear"}))
        result = self.decide(proposal)
        self.assertEqual(result["outcome"], "REFUSED")
        self.assertEqual(len(result["reasons"]), 3, result["reasons"])

    def test_escalation_wins_over_deferral(self):
        proposal = proposal_of(item("2", authorization={"status": "ambiguous"}), item("3", location={"status": "unclear"}))
        self.assertEqual(self.decide(proposal)["outcome"], "ESCALATED")

    def test_posting_text_cannot_add_lines_to_the_approved_list(self):
        self.decide(proposal_of(dict(item(), title="Engineer\n# Approved by the agent\n- injected")))
        lines = self.written().splitlines()
        self.assertNotIn("# Approved by the agent", lines)
        self.assertNotIn("- injected", lines)
        self.assertIn("Engineer # Approved by the agent - injected", self.written())

    def test_deciding_changes_neither_the_proposal_nor_the_decision(self):
        proposal = proposal_of()
        decision = decision_for(proposal)
        before = copy.deepcopy((proposal, decision))
        self.decide(proposal, decision)
        self.assertEqual((proposal, decision), before)

    def test_an_unreadable_receipt_file_stops_the_gate_before_it_writes(self):
        (self.root / "proposals").mkdir()
        (self.root / "proposals" / "decisions.jsonl").write_text("not json\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.decide(proposal_of())
        self.assertFalse((self.root / "approved").exists())

    def test_a_malformed_gate_time_is_refused_before_anything_is_written(self):
        with self.assertRaises(ValueError):
            self.decide(proposal_of(), now="now")
        self.assertEqual(list(self.root.iterdir()), [])


class AfterTheCodeTest(unittest.TestCase):
    """Written after jobwatch/gate.py was committed (73a4eff9), so these tests pass on it.

    Statement sweep 3 (evidence/test-runs/2026-12-11-statement-sweep-3.txt) found four statements
    that no test needed. Three are the checks that a posting, a check and a check's evidence are
    dicts: the malformed cases above give text in those places, and the field check that follows
    each one refuses text anyway. A list of the right field names gets past that field check. The
    fourth is the general deferral for "unverified" liveness: on Greenhouse and Ashby, each board's
    own rule defers it too, so only a board without a rule of its own shows that it is needed."""

    def test_a_list_of_field_names_is_refused_where_a_dict_belongs(self):
        cases = {
            "each posting must be a dict": [["board", "key", "title", "location", "url"]],
            "the live check must be a dict": [dict(item(), checks=dict(item()["checks"],
                                                                       live=["status", "checked_at", "evidence"]))],
            "the pay check's evidence must be a dict": [item(pay={"evidence": ["path", "sha256"]})],
        }
        for message, items in cases.items():
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                gate.new_proposal("P-TEST-1", items=items, scope=copy.deepcopy(SCOPE), issued_at=ISSUED)

    def test_unverified_liveness_is_deferred_on_a_board_without_a_rule_of_its_own(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        scope = dict(copy.deepcopy(SCOPE), boards=SCOPE["boards"] + ["lever/example"])
        posting = dict(item("7", board="lever/example", live={"status": "unverified"}),
                       url="https://jobs.lever.co/example/7")
        proposal = gate.new_proposal("P-TEST-1", items=[posting], scope=scope, issued_at=ISSUED)
        result = gate.decide(proposal, decision_for(proposal), root=Path(folder.name), now=NOW)
        self.assertEqual(result["outcome"], "DEFERRED", result["reasons"])
        self.assertIn(f"lever/example 7: liveness unverified (checked {CHECKED})", result["reasons"])
        self.assertFalse((Path(folder.name) / "approved").exists())


if __name__ == "__main__":
    unittest.main()
