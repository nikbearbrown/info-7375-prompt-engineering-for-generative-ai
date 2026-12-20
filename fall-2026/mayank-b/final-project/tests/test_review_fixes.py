"""Fixes for the independent review (review/claude-review.md), tested from Mayank's verdicts D14
(notes/decisions-mayank.md), written BEFORE any fix code.

Written by Claude Code from his words; each test quotes the D14 line it checks. MECHANISM = Claude Code's way of
carrying out his rule. Where a test needs a control (the same input done right must still be fine), it has one, so a
test cannot pass for the wrong reason (his #14: "a test that passes for the wrong reason is the same mistake as my F6
note"). The held-out set is not touched here (D14: "The held-out set doesn't get re-run").
Every approval here is made by a synthetic reviewer id (helpers.REVIEWER), not a person.
"""
from __future__ import annotations

import hashlib
import json
import unittest
from datetime import timedelta
from unittest import mock

from tests.helpers import (NOW, POLICIES, REVIEWER, RIGHT, RIGHT_CLAIMS, TICKETS, WRONG, WRONG_CLAIMS, FakeExtract,
                           as_text, claim, make_root)

import sourcecheck
from source_check import checker, coverage, gate, loop
from source_check.store import Store, utc

CXL = {"topic": "free cancellation", "version": "CXL-2025-09", "effective": "2025-09-01", "relation": "within",
       "amount": 24, "unit": "hours", "anchor": "booking", "line": "Cancellation is free within 24 hours of booking."}
DV1 = "You can request a refund within 90 days of purchase."
DV1_CLAIM = claim("refund request", "within", 90, "days", "purchase", DV1)


class Base(unittest.TestCase):
    policies = POLICIES + [CXL]

    def setUp(self):
        self.root = make_root(policies=self.policies)
        self.store = Store(self.root)
        self.extract = FakeExtract({WRONG: [as_text(WRONG_CLAIMS)], RIGHT: [as_text(RIGHT_CLAIMS)],
                                    DV1: [as_text([DV1_CLAIM])]})

    def hold(self, ticket_id="T1", draft=WRONG, now=NOW):
        r = loop.process(self.store, {"ticket_id": ticket_id, "draft": draft}, self.extract, now)
        self.assertEqual(r["verdict"], "HOLD", r)
        return gate.review_view(self.store, ticket_id, now)

    def approve(self, view, now=NOW):
        return gate.decide(self.store, view["ticket_id"], "approve", REVIEWER, "checked by hand", now, code=gate.code(view))

    def outbox(self):
        return [json.loads(p.read_text()) for p in sorted(self.store.outbox.glob("*.json"))]

    def problems(self, draft, claims):
        return coverage.check(draft, claims).problems

    def write_policies(self, pols):
        (self.root / "data/policies.json").write_text(json.dumps(pols))


# --- #1 ticket ids ----------------------------------------------------------------------------------
class TicketIds(Base):
    """D14 #1: 'only allow ids made of letters, digits and hyphens, and refuse any path that resolves outside the
    run folder.'"""

    def test_crafted_id_cannot_reach_the_outbox(self):
        """D14 #1: 'A held draft goes to the customer with no check and no approval. It needs a crafted id, but ids
        come in with the inbox items, so I can't assume they're clean.'"""
        bad = "x/../../outbox/000001-T1"
        with self.assertRaises(ValueError):
            self.store.add_inbox({"ticket_id": bad, "draft": WRONG})
        with self.assertRaises(ValueError):
            self.store.write_queue_entry({"ticket_id": bad, "status": "held"})
        self.assertEqual(self.outbox(), [])

    def test_only_letters_digits_hyphens(self):
        for bad in ("T_1", "T 1", "T.1", "", "T1/..", "..", "Tü1", "T1\n", 5, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                self.store.add_inbox({"ticket_id": bad, "draft": RIGHT})
        for good in ("T1", "DV2", "h-10"):
            self.store.add_inbox({"ticket_id": good, "draft": RIGHT})
        self.assertEqual(len(list(self.store.inbox.glob("*.json"))), 3)

    def test_bad_id_in_the_inbox_is_quarantined_and_the_run_moves_on(self):
        """D14 #1 (from the summary of his verdicts): bad-id items are quarantined with a log event; the run moves on.
        MECHANISM: an item dropped straight into state/inbox/ (not through load) is moved to state/quarantine/."""
        (self.store.inbox / "000001-x.json").write_text(json.dumps({"ticket_id": "x/../../STOPPED", "draft": WRONG}))
        self.store.add_inbox({"ticket_id": "T1", "draft": RIGHT})
        r = loop.run(self.store, self.extract, NOW)
        self.assertEqual(r["stopped_by"], "inbox empty", r)
        self.assertEqual([x["ticket_id"] for x in r["results"]], ["T1"])
        self.assertIsNone(self.store.stopped())
        self.assertEqual(len(list((self.store.state / "quarantine").glob("*.json"))), 1)
        self.assertTrue(any(e["event"] == "quarantined" for e in self.store.read_log()))
        self.assertEqual(self.extract.calls, [RIGHT])                     # Claude never saw the bad item

    def test_load_refuses_bad_ids(self):
        f = self.root / "drafts.json"
        f.write_text(json.dumps([{"ticket_id": "T1", "draft": RIGHT}, {"ticket_id": "../x", "draft": WRONG}]))
        with self.assertRaises(ValueError):
            sourcecheck.main(["--root", str(self.root), "load", str(f)])
        self.assertEqual(list(self.store.inbox.glob("*.json")), [])      # nothing half-loaded

    def test_release_refuses_a_path_like_decision_id(self):
        """A real approval copied outside state/decisions/ must not be reachable through a path-like decision id.
        (The first version of this test passed before the fix only because no file was there; now one is.)"""
        d = self.approve(self.hold())
        src = self.store.decisions / f"{d['decision_id']}.json"
        (self.store.human_replies / "copy.json").write_text(src.read_text())
        with self.assertRaises(gate.GateError):
            gate.release(self.store, "../human_replies/copy", NOW)
        self.assertEqual(self.outbox(), [])


# --- #2 coverage step 3 ------------------------------------------------------------------------------
class StepThree(Base):
    """D14 #2: 'compare unit, anchor and topic. Every number and unit in a quote has to map to a field. A quote with
    more promise words or numbers than one claim can hold is a HOLD. Every change goes in the HOLD direction.'"""

    def test_controls_still_clean(self):
        """The dev PASS (DV1) and the helper drafts must stay clean, or every new rule is just a false HOLD."""
        self.assertEqual(self.problems(DV1, [DV1_CLAIM]), [])
        self.assertEqual(self.problems(RIGHT, RIGHT_CLAIMS), [])
        d = "Cancellation is free within 24 hours of booking."
        self.assertEqual(self.problems(d, [claim("free cancellation", "within", 24, "hours", "booking", d)]), [])

    def test_24_days_is_not_24_hours(self):
        """D14 #2: '"24 days" passing as 24 hours is exactly the dropped word problem with a unit instead of "after".'"""
        d = "Cancellation is free within 24 days of booking."
        p = self.problems(d, [claim("free cancellation", "within", 24, "hours", "booking", d)])
        self.assertTrue(any("but the claim says 24 hours" in x for x in p), p)

    def test_24_days_end_to_end_was_a_pass(self):
        """The same case through the whole system: the checker alone says PASS (CXL is 24 hours), so only the coverage
        check can stop it."""
        d = "Cancellation is free within 24 days of booking."
        c = claim("free cancellation", "within", 24, "hours", "booking", d)
        bare = [{k: c[k] for k in checker.CLAIM_FIELDS}]
        self.assertEqual(checker.check_answer(bare, self.policies, TICKETS["T1"], "2026-12-20").verdict, "PASS")
        self.extract.script[d] = [as_text([c])]
        r = loop.process(self.store, {"ticket_id": "T1", "draft": d}, self.extract, NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertEqual(self.outbox(), [])

    def test_90_weeks_is_not_90_days(self):
        d = "You can request a refund within 90 weeks of purchase."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("but the claim says 90 days" in x for x in p), p)

    def test_anchor_compared(self):
        """D14 #2 / D3.3: 'I said anchors get compared and they don't.'"""
        d = "You can request a refund within 90 days of travel."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("anchor" in x for x in p), p)
        self.assertEqual(self.problems(d, [claim("refund request", "within", 90, "days", "travel", d)]), [])

    def test_topic_compared(self):
        p = self.problems(DV1, [claim("bereavement fare", "within", 90, "days", "purchase", DV1)])
        self.assertTrue(any("topic" in x for x in p), p)

    def test_second_promise_in_one_quote(self):
        """Reviewer's example: '... and we will waive the change fee'."""
        d = "You can request a refund within 90 days of purchase and we will waive the change fee."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("more than one promise" in x for x in p), p)

    def test_money_in_a_quote(self):
        """Reviewer's example: '$200 credit'. A claim has no money field, so money in its quote can't be checked."""
        d = "You can request a refund of $200 within 90 days of purchase."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("money" in x for x in p), p)

    def test_more_numbers_than_one_claim_holds(self):
        d = "You can request a refund within 90 days of purchase for 2 tickets."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("more numbers than one claim can hold" in x for x in p), p)

    def test_extra_condition_holds(self):
        d = "You can request a refund within 90 days of purchase if your fare is flexible."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("condition the claim can't hold" in x for x in p), p)


# --- #3 old approvals --------------------------------------------------------------------------------
class OldApprovals(Base):
    """D14 #3: 'any defer, policy change or refused release voids the approval permanently, and release only accepts
    the latest decision event for that ticket.'"""

    def test_defer_voids_an_earlier_approval(self):
        """The defer comes a minute after the approval. (The first version deferred in the same second, which made
        both decisions share one id, so the defer overwrote the approval file and the test passed for that reason.)"""
        v = self.hold()
        d = self.approve(v)
        gate.decide(self.store, "T1", "defer", REVIEWER, "asking the policy team", NOW + timedelta(minutes=1),
                    code=gate.code(v))
        r = gate.release(self.store, d["decision_id"], NOW + timedelta(minutes=2))
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("later decision" in x for x in r["reasons"]), r)
        self.assertEqual(self.outbox(), [])

    def test_EXTENSION_two_decisions_in_one_second_keep_separate_ids(self):
        """EXTENSION (Claude Code found this while writing the test above; not in the review): decision ids were
        D-<second>-<ticket>-<fingerprint[:8]>, so two decisions on one screen in one second overwrote each other's
        file. Each decision must keep its own record."""
        v = self.hold()
        d1 = self.approve(v)
        d2 = gate.decide(self.store, "T1", "defer", REVIEWER, "asking the policy team", NOW, code=gate.code(v))
        self.assertNotEqual(d1["decision_id"], d2["decision_id"])
        self.assertEqual(json.loads((self.store.decisions / f"{d1['decision_id']}.json").read_text())["action"],
                         "approve")
        self.assertEqual(gate.release(self.store, d1["decision_id"], NOW)["outcome"], "refused")

    def test_only_the_latest_decision_counts(self):
        v = self.hold()
        d1 = self.approve(v)
        d2 = self.approve(v, now=NOW + timedelta(seconds=1))
        self.assertEqual(gate.release(self.store, d1["decision_id"], NOW + timedelta(seconds=2))["outcome"], "refused")
        self.assertEqual(gate.release(self.store, d2["decision_id"], NOW + timedelta(seconds=3))["outcome"], "sent")

    def test_refused_release_stays_void_after_the_policy_is_reverted(self):
        """Reviewer: 'An approval refused after a policy change sends again if the change is reverted.'"""
        d = self.approve(self.hold())
        before = (self.root / "data/policies.json").read_text()
        changed = json.loads(before)
        changed[1] = dict(changed[1], line="Bereavement fares: ask before you fly.")
        self.write_policies(changed)
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW)["outcome"], "refused")
        (self.root / "data/policies.json").write_text(before)
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW + timedelta(seconds=1))["outcome"], "refused")
        self.assertEqual(self.outbox(), [])

    def test_refused_release_stays_void_when_the_cause_was_not_the_policy(self):
        """D14 #3: 'any ... refused release voids the approval permanently'. Added AFTER the fix, because mutation M38
        (refused release not void) survived: the policy-revert test above is also caught by the policy-history check.
        Here the refusal comes from a ticket change that is then undone, so only the 'refused stays void' rule
        can stop the second release."""
        d = self.approve(self.hold())
        p = self.root / "data/tickets.json"
        before = p.read_text()
        t = json.loads(before); t["T1"]["booking_date"] = "2026-11-03"; p.write_text(json.dumps(t))
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW)["outcome"], "refused")
        p.write_text(before)
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW + timedelta(seconds=1))["outcome"], "refused")
        self.assertEqual(self.outbox(), [])

    def test_policy_change_seen_by_a_run_voids_the_approval(self):
        """MECHANISM: every run start and every gate action logs the policy file's sha256; a release refuses if any
        logged sha since the approval differs. A change and revert that nothing observed can't be seen (README)."""
        d = self.approve(self.hold())
        before = (self.root / "data/policies.json").read_text()
        changed = json.loads(before)
        changed[1] = dict(changed[1], line="Bereavement fares: ask before you fly.")
        self.write_policies(changed)
        loop.run(self.store, self.extract, NOW)                          # empty inbox; it only observes
        (self.root / "data/policies.json").write_text(before)
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW)["outcome"], "refused")
        self.assertEqual(self.outbox(), [])


# --- #5 curly apostrophes and "un-" words ---------------------------------------------------------------
class Negation(Base):
    """D14 #5: 'turn curly apostrophes into straight ones before scanning, and add a short list of negation words
    (unavailable, unable, ineligible).'"""

    def test_curly_apostrophe_negation_detected(self):
        d = "You can’t request a refund within 90 days of purchase."
        p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
        self.assertTrue(any("negation" in x for x in p), p)

    def test_curly_apostrophe_end_to_end_was_a_pass(self):
        """D14 #5: 'A negated promise passes.'"""
        d = "You can’t request a refund within 90 days of purchase."
        self.extract.script[d] = [as_text([claim("refund request", "within", 90, "days", "purchase", d)])]
        r = loop.process(self.store, {"ticket_id": "T1", "draft": d}, self.extract, NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertEqual(self.outbox(), [])

    def test_un_words(self):
        for w in ("unavailable", "unable", "ineligible"):
            d = f"Refunds are {w} within 90 days of purchase."
            p = self.problems(d, [claim("refund request", "within", 90, "days", "purchase", d)])
            self.assertTrue(any("negation" in x for x in p), (w, p))


# --- #6 hidden characters ----------------------------------------------------------------------------
class HiddenCharacters(Base):
    """D14 #6: 'any draft with control characters other than a newline gets a HOLD reason, and the screen shows them
    escaped so nothing is hidden.'"""

    def test_carriage_return_holds(self):
        d = RIGHT + "\r"
        self.extract.script[d] = [as_text(RIGHT_CLAIMS)]
        r = loop.process(self.store, {"ticket_id": "T1", "draft": d}, self.extract, NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertTrue(any("control character" in x for x in r["reasons"]), r["reasons"])

    def test_newline_is_fine(self):
        d = RIGHT + "\n"
        self.extract.script[d] = [as_text(RIGHT_CLAIMS)]
        self.assertEqual(loop.process(self.store, {"ticket_id": "T1", "draft": d}, self.extract, NOW)["verdict"], "PASS")

    def test_screen_shows_control_characters_escaped(self):
        d = "You can claim the bereavement fare after your trip.\rYou can request a refund."
        self.extract.script[d] = [as_text(WRONG_CLAIMS)]
        screen = gate.render(self.hold(draft=d))
        self.assertNotIn("\r", screen)
        self.assertIn("\\r", screen)

    def test_EXTENSION_format_characters_escaped_and_held(self):
        """EXTENSION (Claude Code's, not in his words): invisible format characters (Unicode Cf, e.g. zero-width space)
        are treated like control characters."""
        d = RIGHT + "​"
        self.extract.script[d] = [as_text(RIGHT_CLAIMS)]
        screen = gate.render(self.hold(draft=d))
        self.assertNotIn("​", screen)
        self.assertIn("\\u200b", screen)


# --- #7 forged decision files ------------------------------------------------------------------------
class ForgedDecisions(Base):
    """D14 #7: 'release refuses any decision without a matching log event, and the one hour is counted from the log
    time, not the file.'"""

    def test_hand_written_decision_file_refused(self):
        v = self.hold()
        fp = gate.fingerprint(v)
        did = f"D-20261220T150000Z-T1-{fp[:8]}"
        forged = {"decision_id": did, "ticket_id": "T1", "action": "approve", "reviewer": REVIEWER, "reason": "x",
                  "decided_at": utc(NOW), "fingerprint": fp, "draft_sha256": hashlib.sha256(WRONG.encode()).hexdigest(),
                  "expires_at": utc(NOW + timedelta(hours=1))}
        (self.store.decisions / f"{did}.json").write_text(json.dumps(forged))
        r = gate.release(self.store, did, NOW)
        self.assertEqual(r["outcome"], "refused")
        self.assertTrue(any("log" in x for x in r["reasons"]), r)
        self.assertEqual(self.outbox(), [])

    def test_edited_decided_at_does_not_extend_the_hour(self):
        d = self.approve(self.hold())
        p = self.store.decisions / f"{d['decision_id']}.json"
        f = json.loads(p.read_text())
        f["decided_at"] = utc(NOW + timedelta(hours=2))
        p.write_text(json.dumps(f))
        r = gate.release(self.store, d["decision_id"], NOW + timedelta(minutes=90))
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(self.outbox(), [])


# --- #8 bad input ------------------------------------------------------------------------------------
class BadInput(Base):
    """D14 #8: 'check types on Claude's reply and the ticket record. A bad item gets HOLD with a reason and the run
    moves on. A policy with no date freezes the run under the D8.3 policy-file rule.'"""

    def run_two(self, first):
        self.store.add_inbox(first)
        self.store.add_inbox({"ticket_id": "T2", "draft": RIGHT})
        return loop.run(self.store, self.extract, NOW)

    def test_relation_sent_as_a_list(self):
        d = "You can claim the bereavement fare after your trip."
        c = dict(WRONG_CLAIMS[0], relation=["after"])
        self.extract.script[d] = [as_text([c])]
        r = self.run_two({"ticket_id": "T1", "draft": d})
        self.assertEqual([(x["ticket_id"], x["verdict"]) for x in r["results"]], [("T1", "HOLD"), ("T2", "PASS")])

    def test_ticket_record_sent_as_a_string(self):
        root = make_root(tickets={"T1": "booked 2026-11-02", "T2": TICKETS["T2"]})
        self.store = Store(root)
        r = self.run_two({"ticket_id": "T1", "draft": RIGHT})
        self.assertEqual([(x["ticket_id"], x["verdict"]) for x in r["results"]], [("T1", "HOLD"), ("T2", "PASS")])

    def test_inbox_item_with_no_draft_does_not_block_the_inbox(self):
        """D14 #8: 'a draftless item blocks the inbox on every later run, which would also break the stranger run.'"""
        r = self.run_two({"ticket_id": "T1"})
        self.assertEqual([(x["ticket_id"], x["verdict"]) for x in r["results"]], [("T1", "HOLD"), ("T2", "PASS")])
        self.assertIsNone(self.store.peek_inbox())
        self.assertTrue(any("draft" in x for x in r["results"][0]["reasons"]))

    def test_unexpected_error_is_a_hold_and_a_system_failure(self):
        with mock.patch.object(checker, "check_answer", side_effect=RuntimeError("boom")):
            r = loop.process(self.store, {"ticket_id": "T1", "draft": RIGHT}, self.extract, NOW)
        self.assertEqual((r["verdict"], r["system_failure"]), ("HOLD", True))
        self.assertEqual(self.store.queue_entry("T1")["status"], "held")

    def test_policy_with_no_date_freezes(self):
        pols = [dict(p) for p in self.policies]
        pols[0].pop("effective")
        self.write_policies(pols)
        self.store.add_inbox({"ticket_id": "T1", "draft": RIGHT})
        r = loop.run(self.store, self.extract, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (0, "policy file unreadable"))
        self.assertTrue(self.store.stopped()["freeze"])


# --- #9 policy dates ---------------------------------------------------------------------------------
class PolicyDates(Base):
    """D14 #9: 'strict date parsing when policies load, and any bad date refuses to start.'"""

    def test_short_month_date_refuses_to_start(self):
        """Reviewer: '2026-9-01 hides a newer version and an outdated promise PASSes'."""
        newer = dict(POLICIES[0], version="RFD-2026-09", effective="2026-9-01", amount=45,
                     line="Refunds can be requested within 45 days of purchase.")
        self.write_policies(self.policies + [newer])
        self.store.add_inbox({"ticket_id": "T1", "draft": RIGHT})
        r = loop.run(self.store, self.extract, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (0, "policy file unreadable"))
        self.assertTrue(self.store.stopped()["freeze"])
        self.assertEqual(self.outbox(), [])

    def test_validate_policies(self):
        self.assertEqual(checker.validate_policies(self.policies), [])
        for bad in ("2026-9-01", "2026-13-01", "2026-02-30", 20260101, "", None):
            pols = [dict(self.policies[0], effective=bad)]
            self.assertTrue(checker.validate_policies(pols), bad)
        self.assertTrue(checker.validate_policies({"not": "a list"}))
        self.assertTrue(checker.validate_policies([dict(self.policies[0], relation="around")]))


# --- #10 edits and the 24-hour wait -------------------------------------------------------------------
class EditKeepsHoldTime(Base):
    """D14 #10: 'the edited draft keeps its original hold time, and the sweep checks the inbox too.'"""

    def test_sweep_covers_an_edited_draft_left_in_the_inbox(self):
        self.hold()
        later = NOW + timedelta(hours=23)
        v = gate.review_view(self.store, "T1", later)
        gate.decide(self.store, "T1", "edit", REVIEWER, None, later, code=gate.code(v),
                    new_text="Please request the bereavement fare before your trip.")
        self.assertEqual(gate.sweep(self.store, NOW + timedelta(hours=23, minutes=59)), [])
        gate.sweep(self.store, NOW + timedelta(hours=24))
        self.assertEqual([m["text"] for m in self.outbox()], [gate.FALLBACK_TEXT])
        self.assertIsNone(self.store.peek_inbox())

    def test_edited_draft_that_holds_again_keeps_the_original_time(self):
        self.hold()
        later = NOW + timedelta(hours=20)
        v = gate.review_view(self.store, "T1", later)
        still_wrong = "You can still claim the bereavement fare after your trip."
        self.extract.script[still_wrong] = [as_text([claim("bereavement fare", "after", 0, "days", "travel",
                                                           still_wrong)])]
        gate.decide(self.store, "T1", "edit", REVIEWER, None, later, code=gate.code(v), new_text=still_wrong)
        self.assertEqual(loop.process(self.store, self.store.next_inbox(), self.extract, later)["verdict"], "HOLD")
        self.assertEqual(self.store.queue_entry("T1")["held_at"], utc(NOW))


# --- #12 caps ----------------------------------------------------------------------------------------
class Caps(Base):
    """D14 #12: 'a cap ends the run without a STOPPED marker. I'll set the dollar cap at $10 per run from the
    measured cost of about $0.18 a call, and log it as my decision.'"""

    def fill(self, n):
        tickets = {f"T{i}": dict(TICKETS["T2"]) for i in range(n)}
        (self.root / "data/tickets.json").write_text(json.dumps(tickets))
        for i in range(n):
            d = f"{RIGHT} Ref {'qwrtzpsdgh'[i]}."
            self.extract.script[d] = [as_text(RIGHT_CLAIMS)]
            self.store.add_inbox({"ticket_id": f"T{i}", "draft": d})

    def test_dollar_cap_leaves_no_stop_marker(self):
        (self.root / "config/run.json").write_text(json.dumps({"max_usd": 0.05}))
        self.extract.last_cost_usd = 0.02
        self.fill(5)
        self.assertEqual(loop.run(self.store, self.extract, NOW)["stopped_by"], "dollar cap")
        self.assertIsNone(self.store.stopped())
        self.assertNotEqual(loop.run(self.store, self.extract, NOW)["processed"], 0)   # the next run just runs

    def test_call_cap_leaves_no_stop_marker(self):
        (self.root / "config/run.json").write_text(json.dumps({"max_claude_calls": 3}))
        self.fill(4)
        self.assertEqual(loop.run(self.store, self.extract, NOW)["stopped_by"], "claude call cap")
        self.assertIsNone(self.store.stopped())

    def test_wall_clock_cap_leaves_no_stop_marker(self):
        t = [0.0]

        def slow(draft):
            t[0] += 400
            return self.extract(draft)
        self.fill(5)
        self.assertEqual(loop.run(self.store, slow, NOW, clock=lambda: t[0])["stopped_by"], "wall clock cap")
        self.assertIsNone(self.store.stopped())

    def test_project_config_sets_fifteen_dollars(self):
        """D15 section 8: '$15 per run. ... This corrects the $10 I wrote in my verdict on finding #12.'"""
        from pathlib import Path
        cfg = json.loads((Path(__file__).resolve().parent.parent / "config/run.json").read_text())
        self.assertEqual(cfg["max_usd"], 15)
        self.assertEqual(loop.DEFAULTS["max_usd"], 15)

    def test_unset_dollar_cap_refuses_to_start(self):
        """D14 #12: 'an unset dollar cap means no cap at all.'"""
        (self.root / "config/run.json").write_text(json.dumps({"max_usd": None}))
        self.store.add_inbox({"ticket_id": "T1", "draft": RIGHT})
        r = loop.run(self.store, self.extract, NOW)
        self.assertEqual(r["processed"], 0)
        self.assertTrue(r["stopped_by"].startswith("config invalid"), r)
        self.assertEqual(self.extract.calls, [])


# --- #13 allowlists must be lists -------------------------------------------------------------------
class Allowlists(Base):
    """D14 #13: 'a one line check that reviewers is a list, and refuse to start otherwise.'"""

    def test_string_reviewers_refused(self):
        (self.root / "config/reviewers.json").write_text(json.dumps({"reviewers": "sup-ana"}))
        v = self.hold()
        with self.assertRaises(gate.GateError):
            gate.decide(self.store, "T1", "approve", "s", "x", NOW, code=gate.code(v))
        self.store.add_inbox({"ticket_id": "T2", "draft": RIGHT})
        r = loop.run(self.store, self.extract, NOW)
        self.assertEqual(r["processed"], 0)
        self.assertTrue(r["stopped_by"].startswith("config invalid"), r)

    def test_string_operators_refused(self):
        (self.root / "config/operators.json").write_text(json.dumps({"operators": "sup-ana"}))
        self.store.set_stopped("first 6 answers all HOLD", NOW)
        note = {"rule_fired": "first 6 answers all HOLD", "looked_at": "log", "cause": "x", "changed": "y",
                "why_safe": "z"}
        with self.assertRaises((PermissionError, ValueError)):
            loop.restart(self.store, "s", note, NOW)
        self.assertIsNotNone(self.store.stopped())


if __name__ == "__main__":
    unittest.main()
