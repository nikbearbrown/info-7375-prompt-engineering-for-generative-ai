"""Gate tests, written 2026-12-11 BEFORE jsagent5/gate.py existed (first run fails: evidence/logs/02-gate-tests-before-code.txt).
Each test names the APPROVAL.md section it holds the code to. Fixtures are SYNTHETIC; no network."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jsagent5 import gate

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
PAY = "Pay: $120,000 - $150,000."


def item(i, rank=3, title="Software Engineer", loc="New York, NY"):
    return {"id": f"stripe:{i}", "title": title, "location": loc, "url": f"https://stripe.com/jobs/search?gh_jid={i}",
            "filter_reason": "kept", "rank": rank, "topics": ["java"],
            "evidence": [{"posting": f"stripe:{i}", "check": "C-PAY", "verdict": "pass", "detail": "x"}]}


def build(n=3):
    return {"scope": {"boards": ["figma", "notion", "stripe"], "board_status": {}, "snapshot_date": "2026-12-11",
                      "seeded": True, "filter_version": "v1.1", "persona": "persona/x.json"},
            "items": [item(i, rank=10 - i) for i in range(1, n + 1)], "skipped": [],
            "counts": {"evaluated": n, "kept": n, "skipped": 0, "skip_reasons": {}}}


def bodies(b, text="Build Java services. " + PAY):  # == TEXT
    return {i["id"]: text for i in b["items"]}


TEXT = "Build Java services. " + PAY


def live_all(pid, text=TEXT):
    return {"posting": pid, "check": "C-LIVE", "verdict": "pass", "detail": "fake 200", "text": text}


def dead(gone):
    def f(pid):
        v = "fail" if pid in gone else "pass"
        return {"posting": pid, "check": "C-LIVE", "verdict": v, "detail": "fake 404" if v == "fail" else "fake 200",
                "text": None if v == "fail" else TEXT}
    return f


class Base(unittest.TestCase):
    def setUp(self):
        self.log = Path(tempfile.mkdtemp()) / "approvals.jsonl"
        self.b = build()
        self.p = gate.make_proposal(self.b, bodies(self.b), NOW)

    def approve(self, p=None, who=gate.OWNER, at=NOW):
        p = p or self.p
        return gate.record_decision(p, "approve", who, p["fingerprint"][:8], at, self.log)


class Fingerprint(Base):  # APPROVAL §3: everything shown
    def test_same_proposal_same_fingerprint(self):
        again = gate.make_proposal(self.b, bodies(self.b), NOW)
        self.assertEqual(again["fingerprint"], self.p["fingerprint"])

    def test_one_title_change_changes_fingerprint(self):
        b2 = copy.deepcopy(self.b)
        b2["items"][1]["title"] = "Software Engineer II"
        self.assertNotEqual(gate.make_proposal(b2, bodies(b2), NOW)["fingerprint"], self.p["fingerprint"])

    def test_posting_text_change_changes_fingerprint(self):
        t = bodies(self.b)
        t["stripe:2"] += " Now requires 5+ years."
        self.assertNotEqual(gate.make_proposal(self.b, t, NOW)["fingerprint"], self.p["fingerprint"])

    def test_expiry_and_scope_are_inside_fingerprint(self):
        later = gate.make_proposal(self.b, bodies(self.b), NOW + timedelta(minutes=1))
        self.assertNotEqual(later["fingerprint"], self.p["fingerprint"])
        b2 = copy.deepcopy(self.b)
        b2["scope"]["snapshot_date"] = "2026-11-30"
        self.assertNotEqual(gate.make_proposal(b2, bodies(b2), NOW)["fingerprint"], self.p["fingerprint"])


class Predicate(Base):  # APPROVAL §1, §2
    def test_expiry_is_24_hours(self):
        self.assertEqual(self.p["expires_at"], (NOW + timedelta(hours=24)).isoformat())

    def test_only_owner_can_approve(self):
        with self.assertRaises(gate.GateError):
            gate.record_decision(self.p, "approve", "a-ta", self.p["fingerprint"][:8], NOW, self.log)
        self.assertFalse(self.log.exists())

    def test_must_type_fingerprint_prefix(self):
        with self.assertRaises(gate.GateError):
            gate.record_decision(self.p, "approve", gate.OWNER, "00000000", NOW, self.log)

    def test_cannot_approve_expired_proposal(self):
        with self.assertRaises(gate.GateError):
            self.approve(at=NOW + timedelta(hours=25))

    def test_valid_yes_allows_opening(self):
        self.approve()
        r = gate.authorize(self.p, self.log, NOW + timedelta(hours=1), live_all)
        self.assertEqual(r["status"], "allowed")
        self.assertEqual(r["open"], [i["url"] for i in self.p["items"]])

    def test_old_yes_does_not_cover_changed_proposal(self):
        self.approve()
        t = bodies(self.b)
        t["stripe:2"] += " Now requires 5+ years."
        changed = gate.make_proposal(self.b, t, NOW)
        r = gate.authorize(changed, self.log, NOW + timedelta(hours=1), live_all)
        self.assertEqual(r["status"], "blocked")
        self.assertIn("no approval for this fingerprint", " ".join(r["reasons"]))

    def test_edited_proposal_file_is_caught(self):
        self.approve()
        tampered = copy.deepcopy(self.p)
        tampered["items"][0]["url"] = "https://stripe.com/jobs/search?gh_jid=999"   # fingerprint field left as it was
        r = gate.authorize(tampered, self.log, NOW, live_all)
        self.assertEqual(r["status"], "blocked")
        self.assertIn("fingerprint does not match contents", " ".join(r["reasons"]))

    def test_yes_stops_counting_after_expiry(self):
        self.approve()
        r = gate.authorize(self.p, self.log, NOW + timedelta(hours=24, seconds=1), live_all)
        self.assertEqual(r["status"], "blocked")
        self.assertIn("expired", " ".join(r["reasons"]))

    def test_latest_decision_wins(self):
        self.approve()
        gate.record_decision(self.p, "refuse", gate.OWNER, self.p["fingerprint"][:8], NOW, self.log, note="changed mind")
        self.assertEqual(gate.authorize(self.p, self.log, NOW, live_all)["status"], "blocked")

    def test_log_is_append_only_jsonl(self):
        self.approve()
        gate.record_decision(self.p, "defer", gate.OWNER, self.p["fingerprint"][:8], NOW, self.log)
        lines = [json.loads(x) for x in self.log.read_text().splitlines()]
        self.assertEqual([x["decision"] for x in lines], ["approve", "defer"])


class LiveAtActTime(Base):  # CONTROLLED-FAILURE prediction: approved but gone
    def test_one_dead_posting_blocks_whole_action(self):
        self.approve()
        r = gate.authorize(self.p, self.log, NOW, dead({"stripe:2"}))
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(r["open"], [])
        self.assertIn("stripe:2", " ".join(r["reasons"]))

    def test_unknown_live_status_fails_closed(self):
        self.approve()

        def broken(pid):
            return {"posting": pid, "check": "C-LIVE", "verdict": "unknown", "detail": "timeout"}
        self.assertEqual(gate.authorize(self.p, self.log, NOW, broken)["status"], "blocked")

    def test_live_check_not_run_without_valid_approval(self):
        calls = []
        gate.authorize(self.p, self.log, NOW, lambda pid: calls.append(pid) or live_all(pid))
        self.assertEqual(calls, [])


class Triage(unittest.TestCase):  # APPROVAL §4
    def t(self, text):
        return gate.triage(item(1), text)[0]

    def test_clearance_is_refused(self):
        self.assertEqual(self.t("Must hold an active US security clearance. " + PAY), "refuse")

    def test_citizenship_required_is_refused(self):
        self.assertEqual(self.t("U.S. citizenship is required for this role. " + PAY), "refuse")

    def test_sponsorship_language_is_escalated_to_ogs(self):
        d, why = gate.triage(item(1), "We are unable to sponsor visas for this role. " + PAY)
        self.assertEqual(d, "escalate")
        self.assertIn("OGS", why)

    def test_executive_sponsor_is_not_escalated(self):
        self.assertEqual(self.t("Partner with an executive sponsor on the roadmap. " + PAY), "ready")

    def test_visa_the_card_network_is_not_escalated(self):
        self.assertEqual(self.t("Build payment rails with Visa and Mastercard. " + PAY), "ready")

    def test_visa_in_an_immigration_sentence_is_escalated(self):
        self.assertEqual(self.t("Applicants must not require a visa now or in the future. " + PAY), "escalate")

    def test_no_pay_is_deferred(self):
        self.assertEqual(self.t("Build Java services."), "defer")

    def test_refuse_beats_escalate_and_defer(self):
        self.assertEqual(self.t("Active security clearance required. We do not sponsor visas."), "refuse")

    def test_proposal_routes_items(self):
        b = build(3)
        t = {"stripe:1": "Java. " + PAY, "stripe:2": "Active secret clearance required. " + PAY,
             "stripe:3": "Java, no pay listed."}
        p = gate.make_proposal(b, t, NOW)
        self.assertEqual([i["id"] for i in p["items"]], ["stripe:1"])
        self.assertEqual([i["id"] for i in p["refused"]], ["stripe:2"])
        self.assertEqual([i["id"] for i in p["deferred"]], ["stripe:3"])


class Budget(unittest.TestCase):  # APPROVAL §6: 10 per sitting
    def test_over_budget_goes_to_next_batch_by_rank(self):
        b = build(13)
        p = gate.make_proposal(b, bodies(b), NOW)
        self.assertEqual(len(p["items"]), 10)
        self.assertEqual(len(p["next_batch"]), 3)
        self.assertEqual(p["items"][0]["id"], "stripe:1")           # highest rank first
        self.assertEqual({i["id"] for i in p["next_batch"]}, {"stripe:11", "stripe:12", "stripe:13"})


class MarkersGate(unittest.TestCase):  # Mode Build lesson: the gate runs in code
    def test_open_marker_blocks(self):
        d = Path(tempfile.mkdtemp())
        (d / "APPROVAL.md").write_text("## 2\n**Answer:** x\nWhy: [ARUNDHATI — one line]\n")
        self.assertTrue(gate.open_markers([d / "APPROVAL.md"]))

    def test_answered_file_passes(self):
        d = Path(tempfile.mkdtemp())
        (d / "APPROVAL.md").write_text("## 2 [ARUNDHATI]\n**Answer:** Only me.\n")
        self.assertEqual(gate.open_markers([d / "APPROVAL.md"]), [])


class AfterReview(Base):
    """Review findings F1, F2, F8(b) (evidence/review/01), reproduced by Arundhati (evidence/review/02).
    Written 2026-12-11 BEFORE the fix; log 08 shows them failing."""
    def test_F1_text_changed_on_board_blocks(self):
        self.approve()
        r = gate.authorize(self.p, self.log, NOW, lambda pid: live_all(pid, text=TEXT + " Now requires 8+ years."))
        self.assertEqual(r["status"], "blocked")
        self.assertIn("text changed since approval", " ".join(r["reasons"]))

    def test_F1_same_text_still_allowed(self):
        self.approve()
        self.assertEqual(gate.authorize(self.p, self.log, NOW, live_all)["status"], "allowed")

    def test_F1_live_check_without_text_fails_closed(self):
        self.approve()
        r = gate.authorize(self.p, self.log, NOW, lambda pid: dict(live_all(pid), text=None))
        self.assertEqual(r["status"], "blocked")
        self.assertIn("cannot confirm text", " ".join(r["reasons"]))

    def test_F2_unofficial_url_blocks(self):
        b = copy.deepcopy(self.b)
        b["items"][0]["url"] = "https://stripe-careers.example.test/jobs/1"
        p = gate.make_proposal(b, bodies(b), NOW)
        gate.record_decision(p, "approve", gate.OWNER, p["fingerprint"][:8], NOW, self.log)
        r = gate.authorize(p, self.log, NOW, live_all)
        self.assertEqual(r["status"], "blocked")
        self.assertIn("not an official job-page host", " ".join(r["reasons"]))
        self.assertEqual(r["open"], [])

    def test_F2_official_hosts_for_each_board(self):
        for board, url in (("stripe", "https://stripe.com/jobs/search?gh_jid=1"),
                           ("figma", "https://boards.greenhouse.io/figma/jobs/1?gh_jid=1"),
                           ("notion", "https://jobs.ashbyhq.com/notion/abc")):
            self.assertTrue(gate.official_url(f"{board}:1", url), url)
        self.assertFalse(gate.official_url("stripe:1", "https://jobs.ashbyhq.com/notion/abc"))  # right host, wrong board
        self.assertFalse(gate.official_url("stripe:1", "http://stripe.com/jobs/1"))             # not https


class AfterReviewTriage(unittest.TestCase):
    def test_F8b_opt_in_is_not_work_authorization(self):
        for t in ("You can opt in to our newsletter.", "Employees may opt out of the plan.", "We opt for simple designs."):
            self.assertEqual(gate.triage(item(1), t + " " + PAY)[0], "ready", t)

    def test_F8b_upper_case_OPT_and_STEM_OPT_still_escalate(self):
        for t in ("Candidates on OPT are welcome to apply.", "We support STEM OPT extensions."):
            self.assertEqual(gate.triage(item(1), t + " " + PAY)[0], "escalate", t)


if __name__ == "__main__":
    unittest.main()
