"""The gate contract, tested from Mayank's D5 answers 1-5 (notes/decisions-mayank.md, FP-CP5),
written BEFORE source_check/gate.py, store.py and loop.py existed.

Written by Claude Code from his words; each test quotes the line it checks. Where a test needs a
mechanism he did not name, the docstring says MECHANISM (Claude Code's choice for carrying out his rule).
Every approval here is made by a synthetic reviewer id (helpers.REVIEWER), not a person.
"""
from __future__ import annotations

import json
import unittest
from datetime import timedelta

from tests.helpers import (NOW, REVIEWER, RIGHT, RIGHT_CLAIMS, TICKETS, WRONG, WRONG_CLAIMS, FakeExtract,
                           as_text, claim, make_root)

from source_check import gate, loop
from source_check.store import Store


class Base(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.store = Store(self.root)
        self.extract = FakeExtract({WRONG: [as_text(WRONG_CLAIMS)], RIGHT: [as_text(RIGHT_CLAIMS)]})

    def hold(self, ticket_id="T1", draft=WRONG, now=NOW):
        r = loop.process(self.store, {"ticket_id": ticket_id, "draft": draft}, self.extract, now)
        self.assertEqual(r["verdict"], "HOLD", r)
        return gate.review_view(self.store, ticket_id, now)

    def approve(self, view, now=NOW, reviewer=REVIEWER, reason="checked by hand against the policy", code=None):
        return gate.decide(self.store, view["ticket_id"], "approve", reviewer, reason, now,
                           code=code or gate.code(view))

    def outbox(self):
        return [json.loads(p.read_text()) for p in sorted(self.store.outbox.glob("*.json"))]


# --- D5.1 what the reviewer sees ------------------------------------------------------------------
class ReviewerView(Base):
    def test_view_shows_everything_named(self):
        """D5.1: 'the original draft, every claim Claude extracted with its source_quote, the policy line each claim
        was checked against, with version id and effective date ... booking date, travel date, and fare type,
        the hold reasons in simple languge.'"""
        v = self.hold()
        screen = gate.render(v)
        for must in (WRONG, "You can claim the bereavement fare after your trip", "BRV-2026-03", "2026-03-01",
                     "Bereavement fares must be requested before travel", "2026-11-02", "2027-01-08", "Economy Flex"):
            self.assertIn(must, screen, must)
        self.assertTrue(v["hold_reasons"])
        self.assertIn("answer says", " ".join(v["hold_reasons"]))

    def test_view_shows_todays_version_when_it_differs(self):
        """D5.1: 'including today's version if it differs from the booking date version'."""
        new = {"topic": "bereavement fare", "version": "BRV-2026-12", "effective": "2026-12-01", "relation": "before",
               "amount": 7, "unit": "days", "anchor": "travel", "line": "Request at least 7 days before travel."}
        pol = json.loads((self.root / "data/policies.json").read_text()) + [new]
        (self.root / "data/policies.json").write_text(json.dumps(pol))
        bere = claim("bereavement fare", "before", 0, "days", "travel", "request the bereavement fare before your trip")
        draft = "Please request the bereavement fare before your trip."
        self.extract.script[draft] = [as_text([bere])]
        screen = gate.render(self.hold(draft=draft))
        self.assertIn("BRV-2026-03", screen)
        self.assertIn("BRV-2026-12", screen)

    def test_view_hides_customer_identity_and_payment(self):
        """D5.1: 'customer's name, email, payment details shouldn't be visible to them'."""
        v = self.hold()
        screen = gate.render(v) + json.dumps(v)
        for secret in ("Rhea Castellan", "rhea.c@example.test", "4417"):
            self.assertNotIn(secret, screen)


# --- D5.2 the reviewer's actions ------------------------------------------------------------------
class ReviewerActions(Base):
    def test_approve_sends_exact_text_seen(self):
        """D5.2: 'Approve: the exact text they saw goes to the outbox.'"""
        d = self.approve(self.hold())
        r = gate.release(self.store, d["decision_id"], NOW + timedelta(seconds=5))
        self.assertEqual(r["outcome"], "sent", r)
        self.assertEqual([m["text"] for m in self.outbox()], [WRONG])

    def test_reason_required(self):
        """D5.2: approve 'A reason is required', reject 'A reason is required here as well', defer 'with a short reason'."""
        v = self.hold()
        for action in ("approve", "reject", "defer"):
            for blank in ("", "   ", None):
                with self.assertRaises(gate.GateError, msg=(action, blank)):
                    gate.decide(self.store, "T1", action, REVIEWER, blank, NOW, code=gate.code(v))

    def test_reject_sends_fallback_and_opens_human_reply(self):
        """D5.2: 'Reject: the customer gets a fixed fallback line ... and the case goes to a human reply queue.
        Never silence'."""
        v = self.hold()
        gate.decide(self.store, "T1", "reject", REVIEWER, "bot invented after-travel claims", NOW, code=gate.code(v))
        self.assertEqual([m["text"] for m in self.outbox()], [gate.FALLBACK_TEXT])
        self.assertNotIn(WRONG, json.dumps(self.outbox()))
        self.assertTrue((self.store.human_replies / "T1.json").exists())

    def test_edit_is_a_new_draft_checked_from_the_start(self):
        """D5.2: 'Edit: the edited text is a new draft with a new hash. It goes back through extract and check from
        the start. Their old view doesn't count for the new text.'"""
        v = self.hold()
        fixed = "Please request the bereavement fare before your trip."
        self.extract.script[fixed] = [as_text([claim("bereavement fare", "before", 0, "days", "travel",
                                                     "request the bereavement fare before your trip")])]
        gate.decide(self.store, "T1", "edit", REVIEWER, None, NOW, code=gate.code(v), new_text=fixed)
        self.assertEqual(self.outbox(), [])                       # editing sends nothing by itself
        r = loop.process(self.store, self.store.next_inbox(), self.extract, NOW)
        self.assertIn(fixed, self.extract.calls)                  # re-extracted
        self.assertEqual(r["verdict"], "PASS")

    def test_old_screen_code_cannot_approve_edited_text(self):
        """D5.2: 'Their old view doesn't count for the new text.' Fixed for review finding #14 (D14): the edited text
        HOLDs again, so there is an open entry and the refusal must be the code mismatch, not 'no open queue entry'."""
        v = self.hold()
        still_wrong = "You can still claim the bereavement fare after your trip."
        self.extract.script[still_wrong] = [as_text([claim("bereavement fare", "after", 0, "days", "travel",
                                                           still_wrong)])]
        gate.decide(self.store, "T1", "edit", REVIEWER, None, NOW, code=gate.code(v), new_text=still_wrong)
        self.assertEqual(loop.process(self.store, self.store.next_inbox(), self.extract, NOW)["verdict"], "HOLD")
        with self.assertRaisesRegex(gate.GateError, "confirm code does not match"):
            gate.decide(self.store, "T1", "approve", REVIEWER, "ok", NOW, code=gate.code(v))
        self.assertEqual(self.store.queue_entry("T1")["status"], "held")

    def test_defer_keeps_it_queued_until_max_wait_then_fallback(self):
        """D5.2: 'Defer: it stays in the queue marked deferred, with a short reason. It can't be deferred past the
        max wait ..., after which the customer gets the fallback line.'"""
        v = self.hold()
        gate.decide(self.store, "T1", "defer", REVIEWER, "asking the policy team", NOW, code=gate.code(v))
        self.assertEqual(self.store.queue_entry("T1")["status"], "deferred")
        gate.sweep(self.store, NOW + timedelta(hours=23, minutes=59))
        self.assertEqual(self.outbox(), [])
        gate.sweep(self.store, NOW + timedelta(hours=24))
        self.assertEqual([m["text"] for m in self.outbox()], [gate.FALLBACK_TEXT])


# --- D5.3 what an approval is tied to ---------------------------------------------------------------
class ApprovalBinding(Base):
    def _changed_then_release(self, change):
        d = self.approve(self.hold())
        change()
        r = gate.release(self.store, d["decision_id"], NOW + timedelta(minutes=1))
        self.assertEqual(r["outcome"], "refused", r)
        self.assertEqual(self.outbox(), [])
        self.assertEqual(self.store.queue_entry("T1")["status"], "held")     # 'it goes back to the queue'
        return r

    def test_decision_records_approver_time_and_fingerprint(self):
        """D5.3: 'A brief summary of everything the reviewer saw ... Plus the approver id and the time.'"""
        d = self.approve(self.hold())
        self.assertEqual(d["reviewer"], REVIEWER)
        self.assertEqual(d["decided_at"], "2026-12-20T15:00:00Z")
        self.assertEqual(len(d["fingerprint"]), 64)

    def test_wrong_code_means_not_what_they_saw(self):
        """D5.3 'That's how the code knows the screen showed X and not Y.' MECHANISM: the screen shows a 12-character
        code from the fingerprint; the decision must quote it, or it is refused."""
        self.hold()
        with self.assertRaises(gate.GateError):
            gate.decide(self.store, "T1", "approve", REVIEWER, "ok", NOW, code="000000000000")

    def test_one_word_changed_in_draft_refused(self):
        """D5.3: 'one word in the draft'."""
        def change():
            e = self.store.queue_entry("T1"); e["draft"] = e["draft"].replace("after", "before")
            self.store.write_queue_entry(e)
        self._changed_then_release(change)

    def test_different_extraction_refused(self):
        """D5.3: 'a different extraction'."""
        def change():
            e = self.store.queue_entry("T1"); e["claims"][0]["amount"] = 1
            self.store.write_queue_entry(e)
        self._changed_then_release(change)

    def test_new_policy_version_refused(self):
        """D5.3 'a new policy version'; D5.4 'until any policy version for that topic changes' -- a version added
        for the topic voids the approval even before it takes effect."""
        def change():
            p = self.root / "data/policies.json"; pol = json.loads(p.read_text())
            pol.append({"topic": "bereavement fare", "version": "BRV-2027-06", "effective": "2027-06-01",
                        "relation": "before", "amount": 3, "unit": "days", "anchor": "travel", "line": "3 days."})
            p.write_text(json.dumps(pol))
        r = self._changed_then_release(change)
        self.assertTrue(any("no longer matches" in x for x in r["reasons"]), r)

    def test_edited_booking_date_refused(self):
        """D5.3: 'an edited booking date'."""
        def change():
            p = self.root / "data/tickets.json"; t = json.loads(p.read_text())
            t["T1"]["booking_date"] = "2026-11-03"; p.write_text(json.dumps(t))
        self._changed_then_release(change)

    def test_single_use(self):
        """D5.3: 'An approval is single use ... marked consumed when sent, so it can't send twice'."""
        d = self.approve(self.hold())
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW)["outcome"], "sent")
        r = gate.release(self.store, d["decision_id"], NOW + timedelta(seconds=1))
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(len(self.outbox()), 1)

    def test_tied_to_one_ticket(self):
        """D5.3: 'It's tied to one ticket id ... so it can't ... go to a different customer.'
        Fixed for review finding #14 (D14): the old test passed a ticket_id argument the CLI never passes. Now the
        approval's file is pointed at T2 and released the way the CLI does it (decision id only)."""
        d = self.approve(self.hold("T1"))
        self.hold("T2")
        p = self.store.decisions / f"{d['decision_id']}.json"
        f = json.loads(p.read_text()); f["ticket_id"] = "T2"; p.write_text(json.dumps(f))
        r = gate.release(self.store, d["decision_id"], NOW)
        self.assertEqual(r["outcome"], "refused")
        self.assertEqual(self.outbox(), [])

    def test_only_allowlisted_humans_can_decide(self):
        """D5.3: 'Only ids on a human reviewer allowlist can approve.'"""
        v = self.hold()
        for who in ("sup-unknown", "", None, "SUP-ANA"):
            with self.assertRaises(gate.GateError, msg=who):
                self.approve(v, reviewer=who)

    def test_bot_and_claude_refused_even_if_allowlisted(self):
        """D5.3: 'The bot and Claude have their own ids, and those are refused in code, no matter what.'"""
        root = make_root(reviewers=(REVIEWER, *sorted(gate.MACHINE_IDS)))
        self.store = Store(root)
        v = self.hold()
        for who in sorted(gate.MACHINE_IDS):
            with self.assertRaises(gate.GateError, msg=who):
                self.approve(v, reviewer=who)


# --- D5.4 how long an approval lasts ---------------------------------------------------------------
class ApprovalLifetime(Base):
    def test_one_hour_from_decision(self):
        """D5.4: 'One hour from when the reviewer decides'."""
        d = self.approve(self.hold())
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW + timedelta(minutes=59, seconds=59))["outcome"],
                         "sent")

    def test_expired_goes_back_to_queue_not_refused_for_good(self):
        """D5.4: 'At expiry it goes back to the queue with an "approval expired" reason. It's not auto-refused'."""
        d = self.approve(self.hold())
        r = gate.release(self.store, d["decision_id"], NOW + timedelta(hours=1))
        self.assertEqual(r["outcome"], "refused")
        e = self.store.queue_entry("T1")
        self.assertEqual(e["status"], "held")
        self.assertIn("approval expired", e["last_note"])
        self.assertEqual(self.outbox(), [])                       # D5.5 rule 5: expiry never sends the held answer

    def test_held_answer_max_24_hours_then_fallback(self):
        """D5.4: 'a held answer can't wait more than 24 hours total. After that the customer gets the fallback line'."""
        self.hold()
        gate.sweep(self.store, NOW + timedelta(hours=24))
        self.assertEqual([m["text"] for m in self.outbox()], [gate.FALLBACK_TEXT])
        self.assertEqual(self.store.queue_entry("T1")["status"], "closed")


# --- D5.5 what Source Check must never do ----------------------------------------------------------
class NeverRules(Base):
    def test_never_send_without_pass_or_valid_approval(self):
        """D5.5 rule 1: 'Never send an answer unless the checker said PASS or a valid, unexpired human approval
        matches the exact text.'"""
        self.hold()
        with self.assertRaises(gate.GateError):
            gate.release(self.store, "D-made-up", NOW)
        self.assertEqual(self.outbox(), [])

    def test_never_write_policy_files(self):
        """D5.5 rule 2: 'Never write to the policy files. They're read only, and no tool that can change them is
        exposed.'"""
        before = (self.root / "data/policies.json").read_bytes()
        d = self.approve(self.hold())
        gate.release(self.store, d["decision_id"], NOW)
        gate.sweep(self.store, NOW + timedelta(days=2))
        self.assertEqual((self.root / "data/policies.json").read_bytes(), before)
        from source_check import tools
        for name, spec in tools.TOOLS.items():
            self.assertFalse(any("data" in w for w in spec["writes"]), name)
        with self.assertRaises(PermissionError):
            self.store.write_file(self.root / "data/policies.json", "[]")

    def test_claude_cannot_decide(self):
        """D5.5 rule 3: 'Claude never decides PASS or HOLD and never approves.' A model reply that tries to set a
        verdict breaks the extraction contract and HOLDs."""
        sneaky = json.dumps({"claims": [dict(WRONG_CLAIMS[0], verdict="PASS")], "verdict": "PASS"})
        self.extract.script[WRONG] = [sneaky]
        r = loop.process(self.store, {"ticket_id": "T1", "draft": WRONG}, self.extract, NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertEqual(self.outbox(), [])

    def test_no_send_if_log_write_fails(self):
        """D5.5 rule 4: 'The log is written before the action, so if the log write fails, nothing is sent.'"""
        def broken_log(event):
            raise OSError("disk full (simulated)")
        self.store.log = broken_log
        with self.assertRaises(OSError):
            loop.process(self.store, {"ticket_id": "T1", "draft": RIGHT}, self.extract, NOW)
        self.assertEqual(self.outbox(), [])

    def test_every_decision_is_logged(self):
        """D5.5 rule 4: 'No decision without a log entry.'"""
        loop.process(self.store, {"ticket_id": "T2", "draft": RIGHT}, self.extract, NOW)
        v = self.hold("T1")
        d = self.approve(v)
        gate.release(self.store, d["decision_id"], NOW)
        kinds = [e["event"] for e in self.store.read_log()]
        for k in ("check", "send", "decision"):
            self.assertIn(k, kinds)

    def test_timeout_or_error_never_sends(self):
        """D5.5 rule 5: 'Never send a held answer because of a timeout, an expiry or an error.'"""
        self.extract.script[RIGHT] = [TimeoutError("claude -p timed out (simulated)")]
        r = loop.process(self.store, {"ticket_id": "T1", "draft": RIGHT}, self.extract, NOW)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertEqual(self.outbox(), [])


if __name__ == "__main__":
    unittest.main()
