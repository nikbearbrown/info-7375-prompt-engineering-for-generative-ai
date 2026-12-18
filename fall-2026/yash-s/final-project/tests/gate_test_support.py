"""Shared support for the gate tests. Written by Claude Code, 2026-12-14. It contains NO expected outcomes.

Used by Claude Code's skeletons (test_essential_gate.py) and by Yash's own tests (test_my_gate.py).

  get_harness(test, network="fake_live", cards=3)
      Returns a Harness for one test, in its own temporary folder. If tests/gate_harness.py is missing, it SKIPS
      the calling test with "gate not implemented yet"; any other import problem is an error (2026-12-16).

  RESULTS, REASON_CODES, SHORTLIST_EFFECTS
      The words allowed by CONTRACT.md section 14.

The harness interface (tests/gate_harness.py). Planned on 2026-12-14; implemented by Claude Code on 2026-12-16,
after Yash's approval commit 7c1e2cd2, to fit these calls exactly (no call was added, removed or changed).
Additions made before that commit are dated below. Any later change to this interface is listed in CONTRACT.md
section 15 with Yash's approval.

  Harness(folder, network="fake_live", cards=3)
      A fresh SYNTHETIC copy of the project: one proposal with `cards` proposed cards, numbered 1, 2, 3, ...,
      all live on the board, observed at the harness clock's "now". network="fake_live" is a fake board that
      answers like the real one, with no real network. network="offline" is SIMULATED mode (CONTRACT C10.4).
  h.view_card(n)                 card n as the review page shows it: a dict with "card_hash", "text", "score", ...
  h.submit(card, decision, reason, approver="Yash Saraf", origin="local", token="valid", host="local")
                                 one decision through the review page's request handler -> Outcome
                                 decision: "approve", "refuse", "defer" or "needs_advice"
                                 token: "valid", "wrong" or None; origin and host: "local", or another site's name
  h.revoke(n, reason)            revokes card n's approval through the review page -> Outcome
  h.pause()                      pauses from the command line
  h.resume(reason)               resumes with a logged command -> Outcome
  h.delete_pause_file_by_hand()  deletes config/PAUSED without any logged resume
  h.change_on_disk(n, field, value)    changes one field of card n's source data on disk
  h.change_on_board(n, field, value)   the fake board starts serving posting n with one field changed
  h.remove_from_board(n)         posting n is confirmed removed (the fake board answers an Anthropic-style 404)
  h.make_board_unreachable()     every board request times out
  h.verify_entry(n)              runs the live verification of card n's shortlist entry -> Outcome
  h.advance_clock(hours=0, days=0)     moves the harness clock forward
  h.shortlist_entry(n)           card n's entry, a dict with "status" ("approved", "stale" or "needs_re_review")
                                 and "simulated" (True or False); None if card n has no entry
  h.effect_since(n, before)      compares with an earlier h.shortlist_entry(n); returns one shortlist effect
  h.update_staleness()           (added 2026-12-16, at Yash's request, for Y03) applies CONTRACT C7.3 at the
                                 harness clock's current time. Every real shortlist entry whose last live check
                                 is more than 7 days old becomes "stale", in a new shortlist version with a log
                                 line. The seven-day clock begins at the later of the initial successful live
                                 check (A9, when the entry was added) and the latest successful verification
                                 (C10.5); confirmed by Yash on 2026-12-16. This is the ONLY call that marks an
                                 entry stale: reading an entry or a page never changes any status (CONTRACT
                                 C11.2; Y03 asserts this, approved by Yash on 2026-12-16). Returns the card
                                 numbers it marked stale.
  h.shortlist_view()             (added 2026-12-16, for Y03) what the shortlist page shows (CONTRACT C7.4): a
                                 dict of card-number lists, "currently_approved", "stale" and "needs_re_review".
                                 Only "currently_approved" counts as currently approved.
  Outcome                        .result (a gate result) and .reason_code (a reason code, or None)
"""

import pathlib
import tempfile

RESULTS = {"added", "refused", "deferred", "recorded", "removed", "marked"}
SHORTLIST_EFFECTS = {"unchanged", "added", "added_simulated", "removed", "needs_re_review", "stale", "restored"}
REASON_CODES = {
    "card_changed", "text_unavailable", "reason_missing", "reason_too_short", "reason_copied",
    "approver_not_allowed", "proposal_changed", "scope_mismatch", "expired", "batch_over_limit",
    "attention_budget", "item_skipped", "item_escalated", "needs_advice", "revoked", "superseded",
    "posting_changed", "paused", "liveness_removed", "liveness_unknown", "bad_token", "bad_origin",
    "bad_host", "budget_exhausted", "none",
}


def get_harness(test, network="fake_live", cards=3):
    """A Harness in a fresh temporary folder, or skip `test` while tests/gate_harness.py does not exist.

    Changed by Claude Code on 2026-12-16: it skips ONLY when gate_harness itself is missing. Before, any ImportError
    skipped, so one mistyped import in the project made every gate test SKIP and the suite report OK. Any other
    import problem is now an ERROR. The harness interface above is unchanged."""
    try:
        from gate_harness import Harness
    except ModuleNotFoundError as e:
        if e.name != "gate_harness":
            raise
        test.skipTest("gate not implemented yet (tests/gate_harness.py does not exist)")
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    return Harness(pathlib.Path(folder.name), network=network, cards=cards)
