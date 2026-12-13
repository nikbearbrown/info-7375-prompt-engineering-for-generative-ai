"""Tests for agent/approval.py (APPROVAL.md as code). Offline, fixed times."""
import copy
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

from agent import approval as A

CFG = {"owner": "Lavanya R", "expiry_hours": 24, "max_items": 8,
       "refuse_phrases": ["U.S. citizen only", "U.S. citizens only",
                          "must be U.S. citizens", "permanent residents only",
                          "no sponsorship", "must not require sponsorship",
                          "will not sponsor", "do not provide visa sponsorship"],
       "yes_phrases": ["will sponsor", "visa sponsorship is available for this role"],
       "escalate_phrases": ["visa sponsorship may be available"],
       "defer_phrases": ["U.S. work authorization required"]}
SCOPE = {"boards": ["greenhouse/databricks", "ashby/notion"],
         "search_date": "2026-12-13", "persona": "Priya Nair (fictional)"}
CREATED = "2026-12-13T15:00:00Z"
APPROVED = "2026-12-13T15:05:00Z"      # expires 2026-12-14T15:05:00Z


def item(n, **kw):
    it = {"company": f"Co{n}", "title": f"Software Engineer, New Grad {n}",
          "url": f"https://example.test/jobs/{n}", "location": "Boston, MA",
          "employment_type": "Full-time", "status": "open",
          "authorization_text": "We will sponsor.",
          "description": f"Build services. Posting {n}. We will sponsor.",
          "reason": "new grad"}
    it.update(kw)
    return it


def proposal(items=None):
    return A.build_proposal(items or [item(1), item(2), item(3)], SCOPE, CREATED,
                            CFG["expiry_hours"], CFG["max_items"])


def auth(text):
    """An item whose only sponsorship wording is `text`."""
    return dict(authorization_text=text, description=f"Build ML systems. {text}")


class TestGate(unittest.TestCase):
    def setUp(self):
        self.p = proposal()
        self.ap = A.make_approval(self.p, "Lavanya R", APPROVED, 24)

    def check(self, now="2026-12-13T16:00:00Z", **kw):
        return A.decide(kw.pop("p", self.p), kw.pop("ap", self.ap), now,
                        kw.pop("current", None), CFG)

    def one(self, it):
        p = proposal([it])
        return self.check(p=p, ap=A.make_approval(p, "Lavanya R", APPROVED))

    def test_approve_happy_path(self):
        r = self.check()
        self.assertEqual(r["decision"], "approve", r)
        self.assertEqual(r["reasons"], [])

    # --- section 3 + section 4 last paragraph: a changed posting is "not yet"
    def test_one_word_change_defers_and_names_item_and_field(self):
        cur = copy.deepcopy(self.p["shortlist"])
        cur[1]["description"] = cur[1]["description"].replace("Build", "Maintain")
        r = self.check(current=cur)
        self.assertEqual(r["decision"], "defer")
        self.assertEqual(r["changed"], [{"index": 1, "url": "https://example.test/jobs/2",
                                         "fields": ["description"]}])
        self.assertIn("https://example.test/jobs/2", " ".join(r["reasons"]))

    def test_reorder_defers(self):
        cur = copy.deepcopy(self.p["shortlist"])
        cur[0], cur[1] = cur[1], cur[0]
        r = self.check(current=cur)
        self.assertEqual(r["decision"], "defer")
        self.assertEqual([c["index"] for c in r["changed"]], [0, 1])

    def test_reason_change_only_still_approves(self):
        cur = copy.deepcopy(self.p["shortlist"])
        cur[0]["reason"] = "a different explanation"
        self.assertEqual(self.check(current=cur)["decision"], "approve")

    def test_unchanged_current_items_approve(self):
        r = self.check(current=copy.deepcopy(self.p["shortlist"]))
        self.assertEqual(r["decision"], "approve", r)

    def test_queue_change_does_not_affect_fingerprint(self):
        items = [item(n) for n in range(1, 10)]
        p1 = proposal(items)
        items2 = copy.deepcopy(items)
        items2[8]["description"] = "completely different"
        p2 = proposal(items2)
        self.assertEqual(A.fingerprint(p1), A.fingerprint(p2))

    def test_nine_items_eight_shortlisted_one_queued(self):
        p = proposal([item(n) for n in range(1, 10)])
        self.assertEqual(len(p["shortlist"]), 8)
        self.assertEqual([q["url"] for q in p["queue"]], ["https://example.test/jobs/9"])

    def test_expiry_boundary_defers(self):
        self.assertEqual(self.ap["expires_at"], "2026-12-14T15:05:00Z")
        self.assertEqual(self.check(now="2026-12-14T15:04:59Z")["decision"], "approve")
        r = self.check(now="2026-12-14T15:05:00Z")
        self.assertEqual(r["decision"], "defer")
        self.assertIn("expired", " ".join(r["reasons"]))

    def test_wrong_approver_refuses(self):
        ap = A.make_approval(self.p, "Claude", APPROVED, 24)
        r = self.check(ap=ap)
        self.assertEqual(r["decision"], "refuse")
        self.assertIn("not the owner", " ".join(r["reasons"]))

    def test_no_approval_defers(self):
        self.assertEqual(self.check(ap=None)["decision"], "defer")

    def test_unapproved_proposal_past_expiry_says_refresh(self):
        r = self.check(ap=None, now="2026-12-14T15:00:00Z")
        self.assertEqual(r["decision"], "defer")
        self.assertIn("refresh the proposal", " ".join(r["reasons"]))

    def test_withdrawn_defers(self):
        self.ap["withdrawn"] = True
        self.assertEqual(self.check()["decision"], "defer")

    def test_scope_date_differs_defers(self):
        p2 = copy.deepcopy(self.p)
        p2["scope"]["search_date"] = "2026-12-12"
        r = self.check(p=p2)
        self.assertEqual(r["decision"], "defer")
        self.assertIn("scope", " ".join(r["reasons"]))

    # --- item level, sections 4-5
    def test_status_unknown_defers(self):
        self.assertEqual(self.one(item(1, status="unknown"))["decision"], "defer")

    def test_empty_location_defers(self):
        r = self.one(item(1, location="  "))
        self.assertEqual(r["decision"], "defer")
        self.assertIn("location is missing", r["reasons"][0])

    def test_closed_posting_refuses(self):
        self.assertEqual(self.one(item(1, status="closed"))["decision"], "refuse")

    def test_citizens_only_refuses(self):
        r = self.one(item(1, **auth("Open to U.S. citizens only.")))
        self.assertEqual(r["decision"], "refuse")

    def test_will_not_sponsor_refuses_and_is_not_read_as_yes(self):
        self.assertIsNone(A._phrase_hit("We will not sponsor visas.", CFG["yes_phrases"]))
        self.assertEqual(self.one(item(1, **auth("We will not sponsor visas.")))["decision"],
                         "refuse")

    def test_case_is_ignored(self):
        r = self.one(item(1, **auth("WE DO NOT PROVIDE VISA SPONSORSHIP.")))
        self.assertEqual(r["decision"], "refuse")

    def test_clear_yes_phrases_approve(self):
        for t in ("We will sponsor.", "Visa sponsorship is available for this role."):
            self.assertEqual(self.one(item(1, **auth(t)))["decision"], "approve", t)

    def test_may_be_available_escalates_to_recruiter(self):
        r = self.one(item(1, **auth("Visa sponsorship may be available.")))
        self.assertEqual(r["decision"], "escalate")
        self.assertIn("asks the recruiter", r["reasons"][0])

    def test_work_authorization_required_defers(self):
        r = self.one(item(1, **auth("U.S. work authorization required.")))
        self.assertEqual(r["decision"], "defer")

    def test_no_sponsorship_mention_escalates(self):
        r = self.one(item(1, authorization_text="", description="Build ML systems."))
        self.assertEqual(r["decision"], "escalate")
        self.assertIn("does not mention sponsorship", r["reasons"][0])

    def test_yes_phrase_in_description_only_counts(self):
        r = self.one(item(1, authorization_text="",
                          description="Build ML. Visa sponsorship is available for this role."))
        self.assertEqual(r["decision"], "approve", r)

    def test_refused_posting_is_dropped_not_the_whole_list(self):
        # review finding 9: "no for that posting", not for the whole list
        p = proposal([item(1, **auth("Visa sponsorship may be available.")),
                      item(2, status="unknown"),
                      item(3, **auth("Permanent residents only."))])
        r = self.check(p=p, ap=A.make_approval(p, "Lavanya R", APPROVED))
        self.assertEqual(r["decision"], "escalate")
        self.assertEqual(r["refused_items"], ["https://example.test/jobs/3"])
        self.assertEqual([i["decision"] for i in r["items"]],
                         ["escalate", "defer", "refuse"])
        p = proposal([item(1, **auth("Visa sponsorship may be available.")),
                      item(2, status="unknown")])
        r = self.check(p=p, ap=A.make_approval(p, "Lavanya R", APPROVED))
        self.assertEqual(r["decision"], "escalate")

    def test_eight_items_one_citizens_only_refuses_only_that_one(self):
        items = [item(n) for n in range(1, 9)]
        items[4] = item(5, **auth("U.S. citizens only."))
        p = proposal(items)
        r = self.check(p=p, ap=A.make_approval(p, "Lavanya R", APPROVED))
        self.assertEqual(r["decision"], "approve", r)
        self.assertEqual(r["refused_items"], ["https://example.test/jobs/5"])
        self.assertEqual(sum(i["decision"] == "approve" for i in r["items"]), 7)

    def test_every_item_refused_refuses(self):
        p = proposal([item(1, status="closed"), item(2, **auth("No sponsorship."))])
        r = self.check(p=p, ap=A.make_approval(p, "Lavanya R", APPROVED))
        self.assertEqual(r["decision"], "refuse")

    def test_expired_approval_with_clean_items_defers(self):
        r = self.check(now="2026-12-15T00:00:00Z")
        self.assertEqual(r["decision"], "defer")
        self.assertEqual({i["decision"] for i in r["items"]}, {"approve"})

    def test_expired_approval_with_escalating_item_keeps_both_reasons(self):
        p = proposal([item(1, authorization_text="", description="Build ML.")])
        ap = A.make_approval(p, "Lavanya R", APPROVED)
        r = self.check(p=p, ap=ap, now="2026-12-15T00:00:00Z")
        self.assertEqual(r["decision"], "escalate")
        joined = " ".join(r["reasons"])
        self.assertIn("expired", joined)
        self.assertIn("does not mention sponsorship", joined)

    def test_proposal_level_defer_reason_kept_under_refuse(self):
        p = proposal([item(1, status="closed")])
        ap = A.make_approval(p, "Lavanya R", APPROVED)
        r = self.check(p=p, ap=ap, now="2026-12-15T00:00:00Z")
        self.assertEqual(r["decision"], "refuse")
        self.assertIn("expired", " ".join(r["reasons"]))


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.pfile = self.tmp / "proposal.json"
        self.pfile.write_text(json.dumps(A.build_proposal(
            [item(1)], SCOPE, "2099-01-01T00:00:00Z")))   # not expired for the CLI clock

    def run_approve(self, isatty, typed=None, approver="Lavanya R"):
        stdin, out = mock.Mock(), io.StringIO()
        stdin.isatty.return_value = isatty
        args = mock.Mock(proposal=str(self.pfile), approver=approver,
                         dir=str(self.tmp / "approvals"))
        with mock.patch("builtins.input", return_value=typed or ""):
            code = A.cmd_approve(args, CFG, stdin=stdin, out=out)
        return code, out.getvalue()

    def test_non_tty_approve_refused(self):
        code, msg = self.run_approve(isatty=False)
        self.assertEqual(code, 3)
        self.assertIn("not a TTY", msg)
        self.assertFalse((self.tmp / "approvals").exists())

    def test_wrong_confirmation_refused(self):
        code, _ = self.run_approve(isatty=True, typed="00000000")
        self.assertEqual(code, 3)
        self.assertFalse((self.tmp / "approvals").exists())

    def test_tty_with_fingerprint_prefix_approves(self):
        fp = json.loads(self.pfile.read_text())["fingerprint"]
        code, _ = self.run_approve(isatty=True, typed=fp[:8])
        self.assertEqual(code, 0)
        rec = json.loads((self.tmp / "approvals" / f"{fp[:12]}.json").read_text())
        self.assertEqual(rec["fingerprint"], fp)
        self.assertEqual(rec["approver"], "Lavanya R")

    def test_edited_proposal_file_refused(self):
        p = json.loads(self.pfile.read_text())
        p["shortlist"][0]["title"] = "Staff Engineer"       # stored fingerprint now stale
        self.pfile.write_text(json.dumps(p))
        code, msg = self.run_approve(isatty=True, typed=p["fingerprint"][:8])
        self.assertEqual(code, 3)
        self.assertIn("edited", msg)


if __name__ == "__main__":
    unittest.main()


CFG2 = dict(CFG, refuse_phrases=CFG["refuse_phrases"] + [
    "U.S. citizenship", "US citizenship", "must be a U.S. citizen"],
    target_locations=["Boston"],
    remote_country_markers=["United States", "USA", "US", "U.S."])


class TestReviewFixes(unittest.TestCase):
    """Review findings 2 and 4 (packet/review/review-2026-12-13.md)."""

    def kinds(self, **kw):
        return [k for k, _ in A.item_findings(item(1, **kw), CFG2)]

    def test_seattle_sponsoring_posting_is_refused_for_location(self):
        f = A.item_findings(item(1, location="Seattle, WA"), CFG2)
        self.assertEqual([k for k, _ in f], ["refuse"])
        self.assertIn("outside Boston", f[0][1])

    def test_boston_passes(self):
        self.assertEqual(self.kinds(location="Boston, MA"), [])

    def test_remote_united_states_passes(self):
        self.assertEqual(self.kinds(location="Remote - United States"), [])

    def test_remote_outside_us_refused(self):
        self.assertEqual(self.kinds(location="Remote - Canada"), ["refuse"])

    def test_workplace_type_remote_with_us_city_passes(self):
        self.assertEqual(self.kinds(location="Seattle, WA",
                                    workplace_type="Remote"), [])

    def test_hybrid_mountain_view_is_refused(self):
        self.assertEqual(self.kinds(location="Mountain View; San Francisco",
                                    workplace_type="Hybrid"), ["refuse"])

    def test_us_citizenship_required_refuses(self):
        t = ("U.S. citizenship and eligibility for a U.S. government secret "
             "clearance are required.")
        self.assertEqual(self.kinds(**auth(t)), ["refuse"])
        self.assertEqual(self.kinds(**auth("Must be a U.S. citizen.")), ["refuse"])

    def test_negated_yes_phrase_is_not_a_yes(self):
        k = self.kinds(**auth("We cannot promise we will sponsor; this role is not eligible."))
        self.assertEqual(k, ["escalate"])

    def test_plain_yes_still_a_yes(self):
        self.assertEqual(self.kinds(**auth("We will sponsor.")), [])

    def test_no_targets_in_config_means_no_location_rule(self):
        self.assertEqual([k for k, _ in A.item_findings(
            item(1, location="Seattle, WA"), CFG)], [])
