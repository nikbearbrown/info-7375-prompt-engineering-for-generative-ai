"""The gate's contract, APPROVAL.md §2–§6, on CONSTRUCTED fixtures (tests/helpers.py). Offline; no Claude.

python3 -m unittest discover -s tests -t . -v
"""
import copy
import json
import os
import unittest

from js5 import gate as G, proposal as P, store
from tests.helpers import Fixture, fake_get, gh_job, OBS

NOW = "2026-12-12T09:00:00Z"
LATER = "2026-12-12T10:00:00Z"


class GateTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.p = P.build(self.fx.run, now=NOW, base=self.fx.dir)
        self.live = fake_get({str(j["id"]): j for j in self.fx.jobs})

    def tearDown(self):
        self.fx.close()

    # helpers
    def decide(self, decision, who="Omkar Salian", at=NOW, p=None, via="tty"):
        p = p or self.p
        return {"fingerprint": P.fingerprint(p), "fp16": P.fingerprint(p)[:16], "run": p["scope"]["run"],
                "decision": decision, "approver": who, "reason": "test", "decided_utc": at, "via": via}

    def ev(self, decisions, now=LATER, get=None, p=None, rederive=True, cfg=None):
        p = p or self.p
        cfg = cfg or self.fx.cfg
        rc = G.recheck(p, cfg, get or self.live) if get is not False else None
        rd = (lambda: P.build(self.fx.run, now=p["created_utc"], plant=p.get("planted"), base=self.fx.dir)) if rederive else None
        return G.evaluate(p, decisions, cfg, now, rc, rd, {"greenhouse:acme", "lever:zeta"})

    def rules(self, res):
        return {f["rule"] for f in res["fired"]}

    # --- the fingerprint (APPROVAL §3)
    def test_fingerprint_is_stable_through_json(self):
        again = json.loads(json.dumps(self.p))
        self.assertEqual(P.fingerprint(again), self.p["fingerprint"])
        self.assertEqual(len(self.p["fingerprint"]), 64)

    def test_fingerprint_excludes_created_and_waiting(self):
        q = copy.deepcopy(self.p)
        q["created_utc"], q["waiting"] = "2020-01-01T00:00:00Z", ["x"]
        self.assertEqual(P.fingerprint(q), self.p["fingerprint"])

    def test_one_changed_posting_changes_the_fingerprint_and_the_old_yes_does_not_carry(self):
        yes = self.decide("approve")
        self.assertEqual(self.ev([yes])["verdict"], "APPROVED")
        jobs = copy.deepcopy(self.fx.jobs)
        jobs[1]["content"] += "<p>Pay: $120,000 - $150,000</p>"  # the employer edits ONE posting
        self.fx.write_run(jobs)
        p2 = P.build(self.fx.run, now=NOW, base=self.fx.dir)
        self.assertNotEqual(p2["fingerprint"], self.p["fingerprint"])
        changed = [a["key"] for a, b in zip(self.p["items"], p2["items"]) if a["content_sha256"] != b["content_sha256"]]
        self.assertEqual(changed, ["greenhouse:acme:1001"])
        res = self.ev([yes], p=p2, get=fake_get({str(j["id"]): j for j in jobs}))
        self.assertEqual(res["verdict"], "DEFERRED")
        why = " ".join(f["why"] for f in res["fired"])
        self.assertIn("no decision for this proposal", why)
        self.assertIn(self.p["fingerprint"][:16], why)

    def test_old_proposal_with_changed_posting_is_deferred_at_recheck(self):
        jobs = copy.deepcopy(self.fx.jobs)
        jobs[0]["title"] = "Senior Staff Engineer"
        res = self.ev([self.decide("approve")], get=fake_get({str(j["id"]): j for j in jobs}), rederive=False)
        self.assertEqual(res["verdict"], "DEFERRED")
        self.assertTrue(any(f["rule"] == "A7-recheck" and "content differs" in f["why"] for f in res["fired"]))

    # --- the predicate (APPROVAL §2)
    def test_valid_yes_is_approved(self):
        self.assertEqual(self.ev([self.decide("approve")])["verdict"], "APPROVED")

    def test_no_decision_is_deferred_never_approved(self):
        res = self.ev([])
        self.assertEqual(res["verdict"], "DEFERRED")
        self.assertIn("A1-decision", self.rules(res))

    def test_blank_or_agent_approver_never_counts(self):
        for who in ("", "   ", "Claude Code", "claude", "Agent", "Some TA"):
            res = self.ev([self.decide("approve", who=who)])
            self.assertEqual(res["verdict"], "ESCALATED", who)
            self.assertIn("A2-approver", self.rules(res))

    def test_an_agent_wrongly_listed_as_approver_still_never_counts(self):
        cfg = dict(self.fx.cfg, approvers=["Omkar Salian", "Claude Code"])  # a config mistake
        self.assertEqual(self.ev([self.decide("approve", who="Claude Code")], cfg=cfg)["verdict"], "ESCALATED")
        self.assertEqual(self.ev([self.decide("approve")], cfg=cfg)["verdict"], "APPROVED")

    def test_latest_decision_wins(self):
        self.assertEqual(self.ev([self.decide("approve"), self.decide("refuse", at=LATER)])["verdict"], "REFUSED")
        self.assertEqual(self.ev([self.decide("refuse"), self.decide("approve", at=NOW)])["verdict"], "APPROVED")
        self.assertEqual(self.ev([self.decide("approve"), self.decide("revoke")])["verdict"], "DEFERRED")

    def test_refuse_defer_escalate_each_give_their_verdict(self):
        self.assertEqual(self.ev([self.decide("refuse")])["verdict"], "REFUSED")
        self.assertEqual(self.ev([self.decide("defer")])["verdict"], "DEFERRED")
        self.assertEqual(self.ev([self.decide("escalate")])["verdict"], "ESCALATED")

    def test_expired_proposal_is_deferred_even_with_a_yes(self):
        res = self.ev([self.decide("approve")], now="2026-12-13T09:00:01Z")
        self.assertEqual(res["verdict"], "DEFERRED")
        self.assertIn("A4-expiry", self.rules(res))

    def test_expiry_is_bounded_by_the_oldest_observation(self):
        self.fx.cfg["expiry_hours"] = 1000
        p = P.build(self.fx.run, now=NOW, base=self.fx.dir, cfg=self.fx.cfg)
        self.assertEqual(p["expires_utc"], "2026-12-15T08:00:00Z")  # OBS + 72 h

    def test_yes_given_before_the_proposal_existed_does_not_count(self):
        res = self.ev([self.decide("approve", at="2026-12-12T08:59:59Z")])
        self.assertEqual(res["verdict"], "DEFERRED")

    def test_yes_not_typed_at_a_terminal_does_not_count(self):
        self.assertEqual(self.ev([self.decide("approve", via="pipe")])["verdict"], "DEFERRED")

    # --- the recheck (A7)
    def test_gone_posting_refuses_even_with_a_yes_and_an_unauthorised_decision(self):
        get = fake_get({str(j["id"]): j for j in self.fx.jobs}, status_by_id={"1002": 404})
        res = self.ev([self.decide("approve"), self.decide("approve", who="Claude Code", at=NOW)], get=get)
        self.assertEqual(res["verdict"], "REFUSED")  # precedence: REFUSED over ESCALATED
        self.assertTrue(any("1002" in f["why"] and f["rule"] == "A7-recheck" for f in res["fired"]))

    def test_network_failure_or_no_recheck_is_deferred(self):
        get = fake_get({str(j["id"]): j for j in self.fx.jobs}, status_by_id={"1000": "timeout"})
        self.assertEqual(self.ev([self.decide("approve")], get=get)["verdict"], "DEFERRED")
        self.assertEqual(self.ev([self.decide("approve")], get=False)["verdict"], "DEFERRED")

    def test_recheck_asks_the_per_posting_endpoint_not_the_proposal(self):
        calls = []
        G.recheck(self.p, self.fx.cfg, fake_get({str(j["id"]): j for j in self.fx.jobs}, calls=calls))
        self.assertEqual(sorted(calls), sorted(f"https://boards-api.greenhouse.io/v1/boards/acme/jobs/{j['id']}?pay_transparency=true"
                                               for j in self.fx.jobs))

    # --- scope, integrity, owner facts
    def test_item_off_the_allow_list_is_refused(self):
        p = copy.deepcopy(self.p)
        p["items"][0]["key"] = "greenhouse:evilcorp:1000"
        p["fingerprint"] = P.fingerprint(p)
        res = G.evaluate(p, [], self.fx.cfg, LATER, None, None, {"greenhouse:acme"})
        self.assertEqual(res["verdict"], "REFUSED")
        self.assertIn("A6-scope", self.rules(res))

    def test_hand_edited_file_is_refused(self):
        p = copy.deepcopy(self.p)
        p["items"][0]["title"] = "Edited by hand"  # stored fingerprint left as it was
        self.assertIn("A3-file", self.rules(self.ev([self.decide("approve")], p=p)))
        p["fingerprint"] = P.fingerprint(p)  # ...and re-fingerprinted, so only the records can tell
        res = self.ev([self.decide("approve", p=p)], p=p)
        self.assertEqual(res["verdict"], "REFUSED")
        self.assertIn("A3-records", self.rules(res))

    def test_authorisation_text_escalates_until_omkar_sets_the_persona_fact(self):
        fx = Fixture(extra_text={0: "<p>We are unable to sponsor visas for this role.</p>"})
        try:
            p = P.build(fx.run, now=NOW, base=fx.dir)
            self.assertEqual(p["items"][0]["auth_flags"], ["no-sponsorship"])
            get = fake_get({str(j["id"]): j for j in fx.jobs})
            yes = self.decide("approve", p=p)
            res = G.evaluate(p, [yes], fx.cfg, LATER, G.recheck(p, fx.cfg, get), None, {"greenhouse:acme"})
            self.assertEqual(res["verdict"], "ESCALATED")
            fx.cfg["persona_work_authorization"] = "no_sponsorship_needed"
            res = G.evaluate(p, [yes], fx.cfg, LATER, G.recheck(p, fx.cfg, get), None, {"greenhouse:acme"})
            self.assertEqual(res["verdict"], "APPROVED")
        finally:
            fx.close()

    def test_auth_lexicon_positives_and_negatives(self):
        pos = ["Applicants must be U.S. citizens.", "Requires an active Secret clearance.",
               "We will not sponsor employment visas.", "must be able to work without sponsorship",
               "This role is subject to ITAR.", "Visa sponsorship is not available for this position."]
        neg = ["We do not discriminate on the basis of citizenship status.", "You must be authorized to work in the US.",
               "We sponsor H-1B visas.", "Clear communication is required."]
        for s in pos:
            self.assertTrue(P.auth_flags(s), s)
        for s in neg:
            self.assertEqual(P.auth_flags(s), [], s)

    def test_closed_text_refuses_and_ordinary_text_does_not(self):
        for s in ("This position has been filled.", "We are no longer accepting applications for this role.",
                  "Applications are now closed."):
            self.assertTrue(P.closed_text(s), s)
        for s in ("Applications are reviewed on a rolling basis.", "Our offices are closed on Fridays.",
                  "We are accepting applications.", "Close collaboration with the role's manager."):
            self.assertIsNone(P.closed_text(s), s)
        fx = Fixture(extra_text={1: "<p>Update: this role has been filled.</p>"})
        try:
            p = P.build(fx.run, now=NOW, base=fx.dir)
            res = G.evaluate(p, [self.decide("approve", p=p)], fx.cfg, LATER,
                             G.recheck(p, fx.cfg, fake_get({str(j["id"]): j for j in fx.jobs})), None, {"greenhouse:acme"})
            self.assertEqual(res["verdict"], "REFUSED")
            self.assertIn("R-closed-text", self.rules(res))
        finally:
            fx.close()

    def test_closed_text_that_appears_only_at_recheck_refuses(self):
        # Omkar's S6 (APPROVAL §10 item 5): the posting was open when the run saved it, then the employer
        # added a closing line. v1 only read the run's saved text, so this was DEFERRED (content changed).
        jobs = copy.deepcopy(self.fx.jobs)
        jobs[0]["content"] += "<p>This position has been filled.</p>"
        res = self.ev([self.decide("approve")], get=fake_get({str(j["id"]): j for j in jobs}), rederive=False)
        self.assertEqual(res["verdict"], "REFUSED")
        self.assertTrue(any(f["rule"] == "R-closed-text" and "at recheck" in f["why"] for f in res["fired"]))
        jobs[0]["content"] = self.fx.jobs[0]["content"] + "<p>Applications are reviewed on a rolling basis.</p>"
        res = self.ev([self.decide("approve")], get=fake_get({str(j["id"]): j for j in jobs}), rederive=False)
        self.assertNotIn("R-closed-text", self.rules(res))

    # --- attention budget (APPROVAL §6)
    def test_queue_over_budget_is_capped_and_the_rest_waits_outside_the_yes(self):
        fx = Fixture(n=11)
        try:
            p = P.build(fx.run, now=NOW, base=fx.dir)
            self.assertEqual(len(p["items"]), 8)
            self.assertEqual(len(p["waiting"]), 3)
            self.assertTrue(set(p["waiting"]).isdisjoint({i["key"] for i in p["items"]}))
            q = copy.deepcopy(p)
            q["waiting"] = []
            self.assertEqual(P.fingerprint(q), p["fingerprint"])
            res = G.evaluate(p, [], fx.cfg, LATER, None, None, {"greenhouse:acme"})
            self.assertIn("A5-waiting", self.rules(res))
        finally:
            fx.close()

    def test_hand_padded_proposal_over_budget_is_deferred(self):
        p = copy.deepcopy(self.p)
        p["items"] = p["items"] * 3
        p["fingerprint"] = P.fingerprint(p)
        self.assertIn("A5-attention", self.rules(G.evaluate(p, [], self.fx.cfg, LATER, None, None, {"greenhouse:acme"})))

    # --- the planted bug (CONTROLLED-FAILURE.md)
    def test_builder_uses_the_records_times_unless_the_plant_is_on(self):
        honest = P.build(self.fx.run, now="2026-12-20T00:00:00Z", base=self.fx.dir)
        planted = P.build(self.fx.run, now="2026-12-20T00:00:00Z", plant="stale-clock", base=self.fx.dir)
        self.assertTrue(all(i["liveness"]["observed_utc"] == OBS for i in honest["items"]))
        self.assertLess(honest["expires_utc"], honest["created_utc"])  # born expired
        self.assertEqual(planted["planted"], "stale-clock")
        self.assertGreater(planted["expires_utc"], planted["created_utc"])  # the plant fools A4
        self.assertNotEqual(planted["fingerprint"], honest["fingerprint"])


class DecideAndStoreTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        os.makedirs(os.path.join(self.fx.dir, "proposals"))
        self.p = P.build(self.fx.run, now=NOW, base=self.fx.dir)
        self.path = store.write_json(os.path.join("proposals", "p.json"), self.p, self.fx.dir)

    def tearDown(self):
        self.fx.close()

    def test_decide_needs_a_terminal_and_the_typed_prefix(self):
        fp8 = self.p["fingerprint"][:8]
        with self.assertRaises(SystemExit):
            G.record_decision(self.path, "approve", "Omkar Salian", "r", fp8, tty=False, base=self.fx.dir)
        with self.assertRaises(SystemExit):
            G.record_decision(self.path, "approve", "Omkar Salian", "r", "00000000", tty=True, base=self.fx.dir)
        row = G.record_decision(self.path, "approve", "Omkar Salian", "r", fp8, tty=True, base=self.fx.dir, now=NOW)
        self.assertEqual(row["via"], "tty")
        rows = store.read_jsonl(os.path.join(self.fx.dir, G.DECISIONS_FILE))
        self.assertEqual(len(rows), 1)

    def test_release_writes_only_when_approved(self):
        get = fake_get({str(j["id"]): j for j in self.fx.jobs})
        res, out = G.release(self.path, base=self.fx.dir, get=get, now=LATER)
        self.assertEqual((res["verdict"], out), ("DEFERRED", None))
        self.assertFalse(os.path.exists(os.path.join(self.fx.dir, "approved")))
        G.record_decision(self.path, "approve", "Omkar Salian", "r", self.p["fingerprint"][:8], tty=True,
                          base=self.fx.dir, now=NOW)
        res, out = G.release(self.path, base=self.fx.dir, get=get, now=LATER)
        self.assertEqual(res["verdict"], "APPROVED")
        self.assertTrue(os.path.exists(out))

    def test_a_paused_folder_releases_nothing_even_with_a_valid_yes(self):
        get = fake_get({str(j["id"]): j for j in self.fx.jobs})
        G.record_decision(self.path, "approve", "Omkar Salian", "r", self.p["fingerprint"][:8], tty=True,
                          base=self.fx.dir, now=NOW)
        with open(os.path.join(self.fx.dir, "PAUSED"), "w") as f:
            f.write("TA asked to stop while the register is reviewed")
        res, out = G.release(self.path, base=self.fx.dir, get=get, now=LATER)
        self.assertEqual((res["verdict"], out), ("DEFERRED", None))
        self.assertTrue(any(f["rule"] == "R-paused" for f in res["fired"]))
        os.remove(os.path.join(self.fx.dir, "PAUSED"))
        self.assertEqual(G.release(self.path, base=self.fx.dir, get=get, now=LATER)[0]["verdict"], "APPROVED")

    def test_store_refuses_config_outside_and_overwrite(self):
        for bad in ("config/gate.json", "../x.json", "js5/gate.py", "proposals/p.json"):
            with self.assertRaises(store.WriteRefused, msg=bad):
                store.write_json(bad, {}, self.fx.dir)


if __name__ == "__main__":
    unittest.main()
