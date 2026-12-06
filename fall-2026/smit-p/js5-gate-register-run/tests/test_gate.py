"""Tests for the approval gate (APPROVAL.md v1.0), committed before the gate ran on any real data.
Every posting here is CONSTRUCTED. Offline: lookups are faked.

    python3 -m unittest discover -s tests -v
"""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import gate  # noqa: E402

BOARDS = {"airbnb": {"board": "airbnb", "ats": "greenhouse", "slug": "airbnb", "url": "https://boards-api.greenhouse.io/x"},
          "linear": {"board": "linear", "ats": "ashby", "slug": "linear", "url": "https://api.ashbyhq.com/x"}}
GOOD = ("You will build backend services in Python and Java on AWS. "
        "Requirements: 2+ years of professional software engineering experience.")


def posting(title="Software Engineer, Payments", location="New York, NY", text=GOOD, board="airbnb", pid="c1"):
    return {"board": board, "id": pid, "title": title, "location": location, "country": None, "remote": None,
            "url": "https://example.com", "text": text}


def answer(p, http=200):
    return gate.judge_posting(p, BOARDS, lambda b, i: None if b == "linear" else http)[0]


class Answers(unittest.TestCase):
    def test_propose_when_everything_holds(self):
        self.assertEqual(answer(posting()), "propose")

    def test_refuse_dead(self):
        self.assertEqual(answer(posting(), http=404), "refuse")

    def test_refuse_non_us(self):
        self.assertEqual(answer(posting(location="Sao Paulo, Brazil")), "refuse")

    def test_refuse_no_sponsorship(self):
        self.assertEqual(answer(posting(text=GOOD + " We are unable to provide visa sponsorship for this role.")), "refuse")

    def test_escalate_unclear_authorization(self):
        t = GOOD + " Work authorization in the United States is required (CPT/OPT accepted)."
        self.assertEqual(answer(posting(text=t)), "escalate")

    def test_events_sponsorship_is_not_escalated(self):
        t = GOOD + " You will decide which conferences we sponsor."
        self.assertEqual(answer(posting(text=t)), "propose")

    def test_defer_years_not_stated(self):
        self.assertEqual(answer(posting(text="You will build services in Python and Java on AWS.")), "defer")

    def test_defer_level_decided_later(self):
        self.assertEqual(answer(posting(text=GOOD + " Our job titles may span more than one career level.")), "defer")

    def test_defer_when_liveness_cannot_be_verified(self):
        self.assertEqual(answer(posting(board="linear")), "defer")

    def test_refuse_filter_reject(self):
        self.assertEqual(answer(posting(title="Account Executive")), "refuse")


class Approval(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        created = gate.now()
        self.proposal = {"items": [{"board": "airbnb", "id": "c1", "title": "A", "url": "u", "claims": {"pay": "$1 - $2"}},
                                   {"board": "airbnb", "id": "c2", "title": "B", "url": "u", "claims": {}}],
                         "deferred_for_attention_budget": [], "scope": {"run_id": "t"},
                         "created_at": created.isoformat(), "expires_at": (created + dt.timedelta(hours=72)).isoformat(),
                         "filter_version": "1.1", "agent_version": "test"}
        self.proposal["fingerprint"] = gate.fingerprint(self.proposal)
        self.approval = {"approver": "Smit P.", "decision": "approve", "fingerprint": self.proposal["fingerprint"],
                         "decided_at": created.isoformat(), "items_reviewed": ["airbnb:c1", "airbnb:c2"]}
        self.answers = {}
        self.write()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self):
        ev = {"rows": [{"board": i["board"], "id": i["id"], "answer": self.answers.get(i["id"], "propose")}
                       for i in self.proposal["items"]]}
        for name, obj in (("proposal.json", self.proposal), ("approval.json", self.approval),
                          ("gate-evaluation.json", ev)):
            with open(os.path.join(self.dir, name), "w") as f:
                json.dump(obj, f)

    def check(self, **kw):
        return gate.verify("t", proposal_path=os.path.join(self.dir, "proposal.json"),
                           approval_path=os.path.join(self.dir, "approval.json"), **kw)

    def test_valid_approval_counts(self):
        self.assertTrue(self.check()["counts"])

    def test_one_changed_posting_breaks_the_fingerprint(self):
        self.proposal["items"][0]["claims"]["pay"] = "$1 - $3"
        self.write()
        r = self.check()
        self.assertFalse(r["counts"])
        self.assertTrue(any("fingerprint mismatch" in x for x in r["reasons"]))

    def test_stored_fingerprint_is_not_trusted(self):
        self.proposal["items"][0]["title"] = "changed"   # the old fingerprint field is left in place
        self.write()
        self.assertFalse(self.check()["counts"])

    def test_expired(self):
        r = self.check(at=gate.now() + dt.timedelta(hours=73))
        self.assertTrue(any("expired" in x for x in r["reasons"]))

    def test_only_smit_may_approve(self):
        for who in ("Claude", "agent", "a TA", ""):
            with self.subTest(who=who):
                self.approval["approver"] = who
                self.write()
                self.assertFalse(self.check()["counts"])

    def test_refusal_and_deferral_do_not_count(self):
        for d in ("refuse", "defer", "escalate"):
            with self.subTest(decision=d):
                self.approval["decision"] = d
                self.write()
                self.assertFalse(self.check()["counts"])

    def test_every_item_must_be_reviewed(self):
        self.approval["items_reviewed"] = ["airbnb:c1"]
        self.write()
        self.assertFalse(self.check()["counts"])

    def test_over_the_attention_budget(self):
        self.proposal["items"] = [{"board": "airbnb", "id": f"c{i}", "title": "x", "url": "u", "claims": {}} for i in range(11)]
        self.proposal["fingerprint"] = gate.fingerprint(self.proposal)
        self.approval.update(fingerprint=self.proposal["fingerprint"], items_reviewed=[f"airbnb:c{i}" for i in range(11)])
        self.write()
        self.assertTrue(any("attention budget" in x for x in self.check()["reasons"]))


    def test_an_item_the_gate_did_not_propose_cannot_be_approved(self):
        # APPROVAL.md condition 6 (review finding 6): a hand-built proposal holding a deferred item
        self.answers = {"c2": "defer"}
        self.write()
        r = self.check()
        self.assertFalse(r["counts"])
        self.assertTrue(any("was not proposed by the gate" in x for x in r["reasons"]))

    def test_file_bytes_binding_is_checked_when_recorded(self):
        # a second binding that shares no code with fingerprint() (review finding 10)
        import hashlib
        with open(os.path.join(self.dir, "proposal.json"), "rb") as f:
            self.approval["proposal_file_sha256"] = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(self.dir, "approval.json"), "w") as f:
            json.dump(self.approval, f)
        self.assertTrue(self.check()["counts"])
        with open(os.path.join(self.dir, "proposal.json"), "a") as f:
            f.write(" ")                       # same JSON, different bytes
        r = self.check()
        self.assertTrue(any("bytes changed" in x for x in r["reasons"]))


class Sentences(unittest.TestCase):
    def test_us_abbreviation_does_not_end_a_sentence(self):
        # review finding 3: the "no" was split off at "U.S."
        t = GOOD + "Candidates must be authorized to work in the U.S. without sponsorship."
        self.assertEqual(answer(posting(text=t)), "refuse")


class Pause(unittest.TestCase):
    def test_pause_file_is_seen(self):
        path = os.path.join(gate.ROOT, "config", "PAUSE")
        self.assertFalse(os.path.exists(path), "remove config/PAUSE before running the tests")
        open(path, "w").close()
        try:
            self.assertTrue(gate.paused())
        finally:
            os.remove(path)
        self.assertFalse(gate.paused())


if __name__ == "__main__":
    unittest.main()
