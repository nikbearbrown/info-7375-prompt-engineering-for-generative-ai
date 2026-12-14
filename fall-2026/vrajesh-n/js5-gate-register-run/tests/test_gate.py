"""The approval gate (APPROVAL.md v1). Written before gate/ existed. Fictional postings, a fake network, a throwaway root."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tests.fixtures import GH_ONE, FakeNet, gh_board, gh_job

from gate import approval, proposal, recheck

T0 = datetime(2026, 12, 13, 15, 0, tzinfo=timezone.utc)
ME = "Vrajesh Mathurbhai Nasit"
DAY = "2026-12-13"
PROJECT = Path(__file__).resolve().parent.parent


def world(tmp, n=3, extra_boards=None):
    root = Path(tmp)
    (root / "config").mkdir(parents=True)
    (root / "config" / "approvers.json").write_text(json.dumps({"approvers": [ME]}), encoding="utf-8")
    boards = [{"key": "greenhouse:acme", "platform": "greenhouse", "name": "acme"}] + (extra_boards or [])
    (root / "config" / "boards.json").write_text(json.dumps(boards), encoding="utf-8")
    (root / "data" / "resume").mkdir(parents=True)
    (root / "data" / "resume" / "rohan-desai.example.json").write_text(
        (PROJECT / "data" / "resume" / "rohan-desai.example.json").read_text(encoding="utf-8"), encoding="utf-8")
    raw = root / "data" / "raw" / DAY
    raw.mkdir(parents=True)
    (raw / "greenhouse_acme.json").write_bytes(gh_board([gh_job(i) for i in range(1, n + 1)]))
    return root


def one_ok(root, jid):
    return {GH_ONE.format("acme", jid): json.dumps({"id": int(jid), "title": "Software Engineer"}).encode()}


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = world(self._t.name)

    def build(self, limit=10, now=T0):
        return proposal.build(self.root, DAY, now, limit=limit)

    def live_ok(self, p):
        routes = {}
        for it in p["items"]:
            routes.update(one_ok(self.root, it["id"]))
        return FakeNet(routes)

    def check(self, p, net, now=T0):
        return recheck.recheck(self.root, p["items"], net, DAY)


class Fingerprint(Base):
    def test_same_proposal_same_fingerprint_and_it_is_a_sha256(self):
        p = self.build()["proposal"]
        self.assertEqual(proposal.fingerprint(p), proposal.fingerprint(copy.deepcopy(p)))
        self.assertRegex(proposal.fingerprint(p), r"^[0-9a-f]{64}$")

    def test_changing_one_posting_changes_the_fingerprint(self):
        p = self.build()["proposal"]
        q = copy.deepcopy(p)
        q["items"][0]["title"] += " (edited)"
        self.assertNotEqual(proposal.fingerprint(p), proposal.fingerprint(q))

    def test_dropping_or_adding_one_posting_changes_it(self):
        p = self.build()["proposal"]
        fewer, more = copy.deepcopy(p), copy.deepcopy(p)
        fewer["items"].pop()
        more["items"].append(dict(more["items"][0], id="999"))
        self.assertEqual(len({proposal.fingerprint(x) for x in (p, fewer, more)}), 3)

    def test_item_order_does_not_matter_but_expiry_does(self):
        p = self.build()["proposal"]
        rev = copy.deepcopy(p)
        rev["items"].reverse()
        self.assertEqual(proposal.fingerprint(p), proposal.fingerprint(rev))
        later = copy.deepcopy(p)
        later["expires_at"] = "2027-01-01T00:00:00Z"
        self.assertNotEqual(proposal.fingerprint(p), proposal.fingerprint(later))


class Predicate(Base):
    def go(self, p=None, approver=ME, net=True, now=T0, accept=(), edit=None):
        p = p or self.build()["proposal"]
        rec = approval.approve(self.root, p, approver, now=T0, accept_unrechecked=list(accept)) if approver else None
        if edit:
            edit(p, rec)
        rc = self.check(p, self.live_ok(p)) if net is True else net
        return p, rec, approval.decide(self.root, p, rec, rc, now)

    def test_everything_true_is_approved(self):
        _, _, d = self.go()
        self.assertEqual(d["answer"], "APPROVED", d)

    def test_only_listed_approvers_can_approve(self):
        p = self.build()["proposal"]
        for who in ("Claude", "earlybird-agent", "worker-A", ""):
            with self.assertRaises(approval.NotAnApprover):
                approval.approve(self.root, p, who, now=T0)

    def test_a_forged_approval_record_from_someone_else_is_refused(self):
        _, _, d = self.go(edit=lambda p, rec: rec.update(approver="Claude"))
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("approver" in r for r in d["reasons"]))

    def test_an_approval_record_edited_after_it_was_written_is_refused(self):
        p = self.build()["proposal"]
        rec = approval.approve(self.root, p, ME, now=T0)
        rec["accepted_unrechecked"] = [proposal.item_key(p["items"][0])]       # widen what the yes covers
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("edited" in r for r in d["reasons"]))

    def test_the_approve_command_needs_a_person_at_a_terminal(self):
        import io, contextlib
        from gate import __main__ as cli
        p = self.build()["proposal"]
        f = self.root / "p.json"
        f.write_text(json.dumps({"proposal": p}), encoding="utf-8")
        cli.ROOT = self.root
        err = io.StringIO()
        with contextlib.redirect_stdout(err), contextlib.redirect_stderr(err):
            code = cli.main(["approve", "--proposal", str(f), "--approver", ME])      # stdin is not a terminal under the test runner
        self.assertEqual(code, 5)
        self.assertFalse((self.root / "approvals").exists())

    def test_approve_refuses_when_stdin_is_the_null_device(self):
        """On Windows the NUL device answers isatty() True; a real console check is needed."""
        import subprocess, sys
        p = self.build()["proposal"]
        f = self.root / "p.json"
        f.write_text(json.dumps({"proposal": p}), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "gate", "approve", "--proposal", str(f), "--approver", ME], cwd=PROJECT,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_one_posting_changed_after_the_yes_is_refused(self):
        def change(p, rec):
            p["items"][0]["title"] = "Software Engineer, Quietly Different"
        _, _, d = self.go(edit=change)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("fingerprint" in r for r in d["reasons"]))

    def test_expired_is_refused(self):
        _, _, d = self.go(now=T0 + timedelta(hours=24, seconds=1))
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("expired" in r for r in d["reasons"]))

    def test_expiry_edited_in_the_approval_record_does_not_extend_it(self):
        def extend(p, rec):
            rec["expires_at"] = "2099-01-01T00:00:00Z"
        _, _, d = self.go(now=T0 + timedelta(days=2), edit=extend)
        self.assertEqual(d["answer"], "REFUSED")

    def test_expiry_edited_in_the_proposal_breaks_the_fingerprint(self):
        def extend(p, rec):
            p["expires_at"] = "2099-01-01T00:00:00Z"
        _, _, d = self.go(now=T0 + timedelta(days=2), edit=extend)
        self.assertEqual(d["answer"], "REFUSED")

    def test_out_of_scope_item_is_refused(self):
        p = self.build()["proposal"]
        p["items"][0]["board"] = "greenhouse:other"      # not in scope.boards; fingerprint recomputed so only scope can object
        _, _, d = self.go(p=p)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("scope" in r for r in d["reasons"]))

    def test_pause_file_stops_a_standing_approval(self):
        p, rec, d = self.go()
        self.assertEqual(d["answer"], "APPROVED")
        (self.root / "PAUSE").write_text("paused by Vrajesh", encoding="utf-8")
        d2 = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d2["answer"], "REFUSED")
        self.assertTrue(any("pause" in r.lower() for r in d2["reasons"]))

    def test_revoked_approval_stops_counting(self):
        p, rec, d = self.go()
        approval.revoke(self.root, rec["fingerprint"], ME, now=T0)
        d2 = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d2["answer"], "REFUSED")

    def test_no_approval_yet_is_deferred_not_approved(self):
        p = self.build()["proposal"]
        d = approval.decide(self.root, p, None, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "DEFERRED")

    def test_a_proposal_over_the_attention_budget_is_refused(self):
        p = self.build()["proposal"]
        big = copy.deepcopy(p)
        big["items"] = [dict(p["items"][0], id=str(i)) for i in range(11)]
        _, _, d = self.go(p=big, net={})
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("attention" in r for r in d["reasons"]))


class Staleness(Base):
    """Added after the independent review (audit finding 8): APPROVAL.md promised a day check the first build did not make."""
    go = Predicate.go

    def test_a_snapshot_older_than_the_limit_is_refused_even_when_the_proposal_is_new(self):
        import shutil
        old = "2026-10-20"
        shutil.copytree(self.root / "data" / "raw" / DAY, self.root / "data" / "raw" / old)
        p = proposal.build(self.root, old, T0)["proposal"]       # a new proposal over a 54-day-old listing
        _, _, d = self.go(p=p)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("stale" in r for r in d["reasons"]), d["reasons"])

    def test_scope_day_must_match_the_day_of_every_source_file(self):
        p = self.build()["proposal"]
        p["scope"]["day"] = "2026-12-12"
        _, _, d = self.go(p=p)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("scope.day" in r for r in d["reasons"]), d["reasons"])

    def test_a_source_path_that_only_contains_the_day_but_points_elsewhere_is_refused(self):
        import shutil
        old = "2026-10-20"
        shutil.copytree(self.root / "data" / "raw" / DAY, self.root / "data" / "raw" / old)
        p = self.build()["proposal"]
        for it in p["items"]:        # still names today's folder first, then walks into the old one
            it["source"]["path"] = f"data/raw/{DAY}/../{old}/greenhouse_acme.json"
        _, _, d = self.go(p=p)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("scope.day" in r for r in d["reasons"]), d["reasons"])

    def test_an_expiry_further_out_than_the_limit_is_refused(self):
        p = self.build()["proposal"]
        p["expires_at"] = "2026-12-23T15:00:00Z"
        _, _, d = self.go(p=p)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("expiry" in r for r in d["reasons"]), d["reasons"])

    def test_a_record_that_is_not_an_approve_decision_is_refused_even_with_a_valid_hash(self):
        def change(p, rec):
            rec["decision"] = "deny"
            rec["record_sha256"] = approval.record_hash(rec)
        _, _, d = self.go(edit=change)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("decision" in r for r in d["reasons"]), d["reasons"])

    def test_a_record_with_an_unknown_schema_is_refused(self):
        def change(p, rec):
            rec["schema"] = "something-else/9"
            rec["record_sha256"] = approval.record_hash(rec)
        _, _, d = self.go(edit=change)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("schema" in r for r in d["reasons"]), d["reasons"])


class Recheck(Base):
    def test_a_dead_posting_is_refused(self):
        p = self.build()["proposal"]
        routes = {}
        for it in p["items"]:
            routes.update(one_ok(self.root, it["id"]))
        dead = p["items"][1]["id"]
        routes[GH_ONE.format("acme", dead)] = 404
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, FakeNet(routes)), T0)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any(dead in r and "gone" in r for r in d["reasons"]))

    def test_a_lookup_that_fails_is_deferred_never_a_pass(self):
        p = self.build()["proposal"]
        routes = {GH_ONE.format("acme", it["id"]): 503 for it in p["items"]}
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, FakeNet(routes)), T0)
        self.assertEqual(d["answer"], "DEFERRED")

    def test_a_200_for_a_different_id_is_not_live(self):
        p = self.build()["proposal"]
        routes = {GH_ONE.format("acme", it["id"]): json.dumps({"id": 424242}).encode() for it in p["items"]}
        res = self.check(p, FakeNet(routes))
        self.assertTrue(all(r["status"] == "failed" for r in res.values()))

    def test_lookups_are_get_only_to_the_allow_list_and_never_follow_redirects(self):
        p = self.build()["proposal"]
        net = self.live_ok(p)
        self.check(p, net)
        self.assertTrue(all(u.startswith("https://boards-api.greenhouse.io/") for u in net.calls))
        from earlybird import tools
        self.assertIs(recheck.DEFAULT_OPENER, tools.open_no_redirect)

    def test_no_endpoint_board_is_not_rechecked_and_defers_unless_accepted_by_name(self):
        ashby = [{"key": "ashby:solo", "platform": "ashby", "name": "solo"}]
        root = world(tempfile.mkdtemp(), extra_boards=ashby)
        self.addCleanup(__import__("shutil").rmtree, root, True)
        (root / "data" / "raw" / DAY / "ashby_solo.json").write_text(json.dumps({"jobs": [{
            "id": "a1", "title": "Software Engineer", "location": "Boston, MA", "isRemote": False,
            "descriptionPlain": "Entry level welcome. No security clearance is required.",
            "address": {"postalAddress": {"addressCountry": "USA"}}, "jobUrl": "https://x.example/a1"}]}), encoding="utf-8")
        p = proposal.build(root, DAY, T0, limit=10)["proposal"]
        key = "ashby:solo#a1"
        self.assertIn(key, [proposal.item_key(i) for i in p["items"]])
        net = FakeNet({GH_ONE.format("acme", i["id"]): json.dumps({"id": int(i["id"])}).encode()
                       for i in p["items"] if i["board"] == "greenhouse:acme"})
        rc = recheck.recheck(root, p["items"], net, DAY)
        self.assertEqual(rc[key]["status"], "not-rechecked")
        d = approval.decide(root, p, approval.approve(root, p, ME, now=T0), rc, T0)
        self.assertEqual(d["answer"], "DEFERRED")
        rec2 = approval.approve(root, p, ME, now=T0, accept_unrechecked=[key])
        self.assertEqual(approval.decide(root, p, rec2, rc, T0)["answer"], "APPROVED")
        with self.assertRaises(approval.UnknownItem):
            approval.approve(root, p, ME, now=T0, accept_unrechecked=["ashby:solo#nope"])


class Escalation(Base):
    def test_a_real_cannot_tell_posting_is_escalated_not_decided(self):
        raw = self.root / "data" / "raw" / DAY / "greenhouse_acme.json"
        raw.write_bytes(gh_board([gh_job(1, text=""), gh_job(2), gh_job(3)]))
        p = self.build()["proposal"]
        self.assertIn("cannot_tell", [i["verdict"] for i in p["items"]])
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "ESCALATED")
        self.assertIn("hand_off", d)

    def test_a_verdict_that_does_not_match_re_judging_the_source_is_refused(self):
        p = self.build()["proposal"]
        p["items"][0]["verdict"] = "cannot_tell"          # self-reported field edited to force or dodge an escalation
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("re-judg" in r for r in d["reasons"]))

    def test_a_claim_label_or_url_that_does_not_match_the_source_is_refused(self):
        for edit in (lambda it: it["claims"][0].update(label="contradicted" if it["claims"][0]["label"] != "contradicted" else "supported"),
                     lambda it: it.update(url="https://evil.example/apply")):
            p = self.build()["proposal"]
            edit(p["items"][0])
            rec = approval.approve(self.root, p, ME, now=T0)
            d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
            self.assertEqual(d["answer"], "REFUSED", d)

    def test_a_source_file_that_changed_since_the_proposal_is_refused(self):
        p = self.build()["proposal"]
        rec = approval.approve(self.root, p, ME, now=T0)
        f = self.root / "data" / "raw" / DAY / "greenhouse_acme.json"
        f.write_bytes(f.read_bytes() + b" ")
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("source" in r for r in d["reasons"]))

    def test_a_quote_that_is_not_in_the_source_is_escalated(self):
        p = self.build()["proposal"]
        for c in p["items"][0]["claims"]:
            if c["quote"]:
                c["quote"] = "Visa sponsorship is guaranteed for everyone"
                break
        else:
            self.skipTest("fixture has no quoted claim")
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "ESCALATED")

    def test_personal_data_in_the_proposal_is_escalated(self):
        raw = self.root / "data" / "raw" / DAY / "greenhouse_acme.json"
        raw.write_bytes(gh_board([gh_job(1, title="Software Engineer jane.doe@realmail.com"), gh_job(2), gh_job(3)]))
        p = self.build()["proposal"]
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "ESCALATED")

    def test_precedence_a_dead_posting_beats_a_deferral(self):
        p = self.build()["proposal"]
        routes = {GH_ONE.format("acme", it["id"]): 503 for it in p["items"]}
        routes[GH_ONE.format("acme", p["items"][0]["id"])] = 404
        rec = approval.approve(self.root, p, ME, now=T0)
        self.assertEqual(approval.decide(self.root, p, rec, self.check(p, FakeNet(routes)), T0)["answer"], "REFUSED")


class Precedence(Base):
    """Dedicated precedence tests (audit finding 9: M5 was only caught incidentally). REFUSED > ESCALATED > DEFERRED."""

    def cannot_tell_world(self):
        raw = self.root / "data" / "raw" / DAY / "greenhouse_acme.json"
        raw.write_bytes(gh_board([gh_job(1, text=""), gh_job(2), gh_job(3)]))
        return self.build()["proposal"]

    def test_a_dead_posting_beats_an_escalation(self):
        p = self.cannot_tell_world()
        routes = {}
        for it in p["items"]:
            routes.update(one_ok(self.root, it["id"]))
        routes[GH_ONE.format("acme", p["items"][1]["id"])] = 404
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, FakeNet(routes)), T0)
        self.assertEqual(d["answer"], "REFUSED")
        self.assertTrue(any("cannot_tell" in r for r in d["reasons"]), "the escalation is still listed")

    def test_an_escalation_beats_a_deferral(self):
        p = self.cannot_tell_world()
        d = approval.decide(self.root, p, None, self.check(p, self.live_ok(p)), T0)    # no approval yet = a deferral too
        self.assertEqual(d["answer"], "ESCALATED")

    def test_an_email_in_the_title_is_escalated_even_when_everything_else_passes(self):
        raw = self.root / "data" / "raw" / DAY / "greenhouse_acme.json"
        raw.write_bytes(gh_board([gh_job(1, title="Software Engineer jane.doe@realmail.com"), gh_job(2), gh_job(3)]))
        p = self.build()["proposal"]
        rec = approval.approve(self.root, p, ME, now=T0)
        d = approval.decide(self.root, p, rec, self.check(p, self.live_ok(p)), T0)
        self.assertEqual(d["answer"], "ESCALATED")
        self.assertTrue(any("personal contact data" in r for r in d["reasons"]))


class AttentionBudget(Base):
    def test_a_longer_queue_is_cut_and_the_rest_is_listed_never_approved(self):
        root = world(tempfile.mkdtemp(), n=25)
        self.addCleanup(__import__("shutil").rmtree, root, True)
        out = proposal.build(root, DAY, T0, limit=10)
        self.assertEqual(len(out["proposal"]["items"]), 10)
        self.assertEqual(len(out["report"]["not_reviewed"]), 15)
        self.assertEqual(out["report"]["evaluated"], 25)
        keys = {proposal.item_key(i) for i in out["proposal"]["items"]}
        self.assertFalse(keys & set(out["report"]["not_reviewed"]))

    def test_cut_is_deterministic(self):
        root = world(tempfile.mkdtemp(), n=25)
        self.addCleanup(__import__("shutil").rmtree, root, True)
        a = proposal.build(root, DAY, T0, limit=10)["proposal"]
        b = proposal.build(root, DAY, T0, limit=10)["proposal"]
        self.assertEqual(proposal.fingerprint(a), proposal.fingerprint(b))

    def test_expiry_is_24_hours_after_creation(self):
        p = self.build()["proposal"]
        self.assertEqual(p["created_at"], "2026-12-13T15:00:00Z")
        self.assertEqual(p["expires_at"], "2026-12-14T15:00:00Z")

    def test_skip_rate_counts_every_evaluated_posting(self):
        root = world(tempfile.mkdtemp(), n=2)
        self.addCleanup(__import__("shutil").rmtree, root, True)
        raw = root / "data" / "raw" / DAY / "greenhouse_acme.json"
        raw.write_bytes(gh_board([gh_job(1), gh_job(2, title="Senior Staff Software Engineer"),
                                  gh_job(3, loc="Toronto, ON, Canada"), gh_job(4, title="Account Executive")]))
        rep = proposal.build(root, DAY, T0, limit=10)["report"]
        self.assertEqual((rep["evaluated"], rep["kept"], rep["skipped"]), (4, 1, 3))
        self.assertAlmostEqual(rep["skip_rate"], 0.75)


class QuoteMatching(unittest.TestCase):
    def test_contiguous_quote_with_whitespace_differences_matches(self):
        self.assertTrue(approval.quote_ok("no security   clearance is required", "We say: no security clearance\nis required."))

    def test_removing_all_spaces_no_longer_makes_a_false_match(self):
        self.assertFalse(approval.quote_ok("no security clearance is required", "nosecurity clearanceisrequired"))

    def test_empty_or_tiny_quotes_are_not_found(self):
        for q in ("", "   ", "...", "a | b", "short"):
            self.assertFalse(approval.quote_ok(q, "short a b ... everything is here"), q)

    def test_a_labelled_field_quote_must_equal_the_source_field_exactly_even_when_short(self):
        fields = {"title": "Backend Engineer", "location": "US"}
        self.assertTrue(approval.quote_ok('location: "US"', "anything", fields))
        self.assertFalse(approval.quote_ok('location: "S"', "US is in the text", fields))        # a substring is not the field
        self.assertFalse(approval.quote_ok('location: "United States"', "United States", fields))   # not what the field says
        self.assertTrue(approval.quote_ok('title: "Backend Engineer"', "x", fields))

    def test_pieces_must_appear_in_order(self):
        hay = "alpha beta gamma delta epsilon zeta"
        self.assertTrue(approval.quote_ok("alpha beta gamma | epsilon zeta", hay))
        self.assertFalse(approval.quote_ok("epsilon zeta | alpha beta gamma", hay))


if __name__ == "__main__":
    unittest.main()
