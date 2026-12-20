# Sign-off

*Written by Mayank. Only what I ran with my own hands is under Checked.*

## Checked
- **The test suite.** 146 tests, all OK, in about 1 second. Each test names the decision it comes from (D2, D3, D5, D8, D14, D15). The ones that go beyond my words are labelled EXTENSION or MECHANISM, so I could see which rules are Claude Code's and not mine.
- **The mutation script.** The baseline was OK, then all 53 mutations were caught ("53/53 mutations caught"). That includes the breaks for every review fix I asked for, #1 to #13 (M22 to M52). It also includes M1 and M21, which turn off the fingerprint compare at release.
- **The three tests from review finding #14.** I ran scripts/test_targets.py. For each break, the old test passed on broken code and the new one fails on it:
  - M19, a claim carrying extra fields: the new test_booking_date_inside_a_claim_is_not_used fails on broken code
  - M21, release trusting the decision file: the new test_tied_to_one_ticket fails on broken code
  - M20, decide skipping the confirm-code compare: test_edit_is_a_new_draft_checked_from_the_start still passes on broken code, but the claim it used to make now lives in a new test, test_old_screen_code_cannot_approve_edited_text, which fails on it

  The script ended with "NEW versions all reach their check".
- **The controlled failure, as the reviewer.** I ran show on DV2. The screen showed:
  - the exact draft
  - the hold reason ("quote says 'after' but the claim says 'before'")
  - the claim Claude extracted (before 0 days / travel)
  - the BRV-2026-03 policy line with its effective date
  - the booking and travel dates, and the fare
  - the confirm code

  It didn't show the customer's name, email or card. I rejected it with code 04aa40b0023d. The decision printed the full 64-character fingerprint, starting with the same 12 characters. outbox then showed only the fallback line for DV2 at 2026-12-20T08:01:23Z, decision D-20261220T080123Z-DV2-04aa40b0.
- **Refusals by hand, in a throwaway folder (/tmp/sc-refusals) with a fresh replayed dev run.** The run gave the same 8 verdicts as the README example.
  - decide as claude on DV2 was refused: "'claude' is a machine id; machines never decide".
  - decide on DV7 with a wrong code (000000000000) was refused: "confirm code does not match the current screen".
  - release on a reject decision was refused: "decision is 'reject', not approve".
  - I approved DV2 as sup-mayank only to test this, then rejected it. Releasing the old approval was refused: "a later decision on DV2 (reject) replaced this approval". That's the finding #3 fix working, and the wrong DV2 draft never went out.
  - The approval printed expires_at exactly one hour after decided_at, and both decisions carried the full fingerprint and the policies hash.
- **Full fingerprint at release.** I read the code. Release (source_check/gate.py line 237) compares `fingerprint(review_view(store, tid, now))` with the fingerprint saved in the decision. `fingerprint` (line 73) returns `hashlib.sha256(...).hexdigest()`, which is the full 64 characters, not the 12-character confirm code. This meets the condition I put on approving the confirm code.

## How
- On my MacBook, on 2026-12-20, from the final-project folder, Python 3.9.6:
  ```
  python3 -I -m unittest discover -s tests -t . -v
  python3 -I scripts/mutations.py
  python3 -I scripts/test_targets.py
  python3 sourcecheck.py --root runs/2026-12-20T07-42-29Z-controlled-failure show DV2
  python3 sourcecheck.py --root runs/2026-12-20T07-42-29Z-controlled-failure decide DV2 reject --as sup-mayank --code 04aa40b0023d --reason "..."
  python3 sourcecheck.py --root runs/2026-12-20T07-42-29Z-controlled-failure outbox
  ```
- Refusals, in a separate root so the real runs stay untouched:
  ```
  R=/tmp/sc-refusals; rm -rf $R; mkdir -p $R; cp -R config data $R/
  python3 sourcecheck.py --root $R load data/dev_inbox.json
  python3 sourcecheck.py --root $R run --budget 10 --replay fixtures/claude_live
  python3 sourcecheck.py --root $R show DV2
  python3 sourcecheck.py --root $R decide DV2 approve --as claude --code <code> --reason test
  python3 sourcecheck.py --root $R decide DV2 approve --as sup-mayank --code <code> --reason test
  python3 sourcecheck.py --root $R decide DV2 reject --as sup-mayank --code <code> --reason test
  python3 sourcecheck.py --root $R release <reject decision id>
  python3 sourcecheck.py --root $R decide DV7 approve --as sup-mayank --code 000000000000 --reason test
  python3 sourcecheck.py --root $R release <approve decision id>
  ```
- Full fingerprint at release:
  ```
  sed -n 237p source_check/gate.py
  grep -n 'def fingerprint' -A1 source_check/gate.py
  ```

## Not checked
- **The README steps from a fresh clone.** I ran everything in my own working folder, not a new clone. The stranger run is the check for this.
- **Release with a made-up decision id.** I tested release on a reject and on a replaced approval, not on an id that doesn't exist. test_release_refuses_a_path_like_decision_id covers a path-like id, but I've only seen it inside the suite.
- **The 14 review findings.** Claude ran the reviewer and re-ran the 3 high ones. I reproduced finding #3's fix by hand (the replaced approval), but none of the others. For those, what I saw is that the tests and mutations for their fixes pass.
- **That the tests were written before the code.** The commit order says so (FP-CP2, FP-CP6, FP-CP31), but I didn't check out those commits and watch the tests fail.
- **Other Python versions.** I ran everything on 3.9.6. The suite passing on 3.13.12 and in the 3.12 container is Claude's report.
- **The cost numbers.** $0.18 per call and $2.79 for 16 calls come from what claude -p reported, not from a bill.
- **The live extraction.** I didn't run run --live. Everything I ran used saved replies.

## Not claiming
- **10/10 held-out is not "Source Check is accurate".** It's 10 synthetic drafts I wrote knowing what the scanner looks for, and it's the result for the code at 113b737f, before the review fixes.
- **6/6 failure cases is not "it catches failures".** F1, F2, F6 and H7 held for reasons I didn't predict, and two of those reasons were bugs on the safe side.
- **146 passing tests means the code does what my decisions say.** It doesn't mean the decisions are right. H4 is a false HOLD caused by my own rule.
- **53/53 means the tests catch the 53 breaks Claude chose.** It doesn't mean there are no other bugs. The reviewer found 14 issues while the earlier mutations were all passing.
- **The EXTENSION and MECHANISM tests aren't my rules.** They test choices Claude Code made: unknown rebooking status, negated claims, invisible format characters, same-second decision ids, quotes not in the draft, the confirm code and the 0.85 threshold. I've accepted some of them on record, but not all.
- **Not claiming it's safe for:**
  - live chat
  - more than one reviewer at a time
  - promises with no time limit, like "your second bag is free"
  - any topic beyond refunds, bereavement and free cancellation
- **The word lists in coverage.py are Claude Code's, not mine.**
- **The 0.85 eval threshold wasn't my pre-run decision.** Claude set it, and I approved it after the run.

## Signed or withheld
Signed, with conditions:
- The held-out result is always reported as the result for 113b737f, before the fixes.
- My own use stays narrow: batch email support, the three topics with policy, time-limit promises only, one reviewer.
- The README changes from the stranger run get made, or are listed as open.

Mayank Bhadrasen, 2026-12-20 8:01AM ET