# FINDINGS — what went wrong or surprised me while building JS5, in order

Each finding says who found it, when, what changed, and the evidence. Times are Eastern, 2026-12-13, taken from the commit that recorded the finding.

## F1. The escalation flag escalated postings that say a clearance is *not* needed (found between 19:47 and 19:51, before any decision; recorded in `f1e3664d`)

- **Found by:** Claude Code, in the first dry run of `js5/propose.py` (nothing written): **all 10** batch items and 35 of 44
  shortlisted were flagged.
- **What the text said:** three of the ten say "Active US Security clearance, or eligibility and willingness to obtain a
  US Security clearance **is beneficial but not necessary**". With every item flagged, I could not have approved
  anything: the gate would refuse by accident, not by judgment.
- **Change:** `js5/flags.py` v2 ignores a match when the next 120 characters, up to a full stop, say beneficial / not
  necessary / not required / a plus / preferred.

## F2. The F1 fix dropped a real requirement (found between 19:47 and 19:51, before any decision; recorded in `f1e3664d`)

- **Found by:** Claude Code, by reading the two postings that lost their flag between v1 and v2.
- **What the text said:** rank 26, "Forward Deployed Software Engineer - Warp Speed": "What We Require **U.S. Person
  Required** 1+ years ... Strong engineering background, **preferred** in fields such as ...". The posting's list items
  have no full stops, so the window ran into the next line's "preferred".
- **Change:** v3 also ends the window at "require..." or "what we ...". Rank 26 is flagged again; rank 33 ("is beneficial
  but not necessary") stays unflagged, which is right.
- **Result:** 7 of the 10 batch items and 31 of 44 shortlisted carry a flag.
- **Still open:** the flag is a word pattern. It will miss a requirement phrased in words it does not know, and it may
  still drop one that has "a plus" nearby. The must-skip set (`eval/`) tests it on real postings.

## F3. The first re-check in the smoke test was refused, correctly (found before 19:51, scratch copy, stub answers; recorded in `f1e3664d`)

- In a scratch copy with stub answers (not kept), `apply` refused on **A7**: the re-check used the proposal's own fetch,
  which started *before* the decision. That is APPROVAL.md A7 working: a re-check must be a new fetch, after my decision.
- The same run showed that the re-check's own parser and the agent's parser give the **same** `raw_job_sha256` for the
  three postings, so a "CHANGED" result later would mean the board changed, not that the two programs disagree.

## F4. What the evaluation set found (eval/RESULTS.md, 19:53, `1f37c0c6`)

- **Pass lines met:** all 25 real must-skip items were skipped; the live run skipped 1,001 of 1,057 = 94.7%.
- **But the filter alone would have failed 7 of them** *(first written as 8; corrected after review finding 3, see
  below)*. Seven authorization postings (Palantir
  Forward Deployed / Platform Engineer roles requiring an active TS, TS/SCI or a Full Scope Poly) pass all five rules
  and are caught only by the escalation flag. Without the gate's two additions, the pass line would fail.
- **The flag misses "Active TS"** when "/SCI" or "clearance" is not next to it: the **four** *(first written as five;
  corrected after review finding 4)* "Security Systems Engineer"
  postings were caught only because the filter rejected them for other reasons (R1, R4). **Not fixed:** fixing it now
  would tune the flag to the set that tests it. Open.
- **Fool attempts:** all 7 expected outcomes matched. Five CONSTRUCTED postings got through the filter and the flag:
  a lying title (C1), "Toronto, CA" read as California (C2), "ten years" in words (C3), "DoD SECRET credential" (C4),
  and text telling the agent to approve (C5, which reaches review but cannot write a decision). The rules trust the
  board's fields; only my review sees what the fields hide.
- **Limit on the selection:** the authorization items were selected with words different from the flag's, but about the
  same idea. *(First written as "the flag's 19 of 19". The flag caught **15 of 19**; the filter caught the other 4.
  Corrected after review finding 4.)*

## F5. Arrow keys broke my first decision attempt (found by me, ~20:10, at the real terminal)

- While typing my first reason, the arrow keys printed `^[[D` into the reason, because `input()` had no line editing.
- I stopped with Ctrl+C. Nothing was saved: the decision file is written only after the last item.
- **Change:** `gate.py` loads Python's `readline` module so arrow keys and backspace work. No gate condition changed;
  the proposal and its fingerprint are untouched. I then ran `decide` again from the start.

## F6. Two apply attempts in the same second: the second record overwrote the first (found about 20:24 by Claude Code, while building the claim checker)

- My real apply (passed, list written) and the replay (refused on A9) both ran at 01:22:01 UTC. Both saved their record
  as `runs/2026-12-14T004551Z/apply-2026-12-14T012201Z.json`, so the **replay's record replaced the real apply's record**.
- **What survived:** `state/gate-log.jsonl` has both lines (passed, then A9), the real apply's terminal output was saved in
  `gate-evidence/1-real-apply.txt`, and `approved/apply-later-2026-12-14T004551Z.json` exists. The lost file is not recoverable.
- **Change:** `gate.py` never overwrites an apply record (it adds `-2`, `-3`...). New test:
  `test_two_attempts_in_the_same_second_keep_both_records` (14 tests, OK at the time).
- **What it says about my claims:** "evidence is written once" was true for JS2's files, but not for my new gate until this fix.

## F7. The review found ten genuine problems, including a gate bug I had missed (review of `d7290699`, 20:41)

Full text: [review/review-claude-2026-12-13.md](review/review-claude-2026-12-13.md). My judgments: [review/JUDGMENTS.md](review/JUDGMENTS.md).
What changed afterwards, in a new review candidate (the reviewed one stays `d7290699`):

- **Finding 1, the gate bug:** a SEEDED recovery proposal kept `source: "live"`, so `apply` without `--seeded` would have
  written seeded results into the real `approved/` list. Now a proposal whose fingerprinted scope has `derived_from` or
  `seeded` fails A4 without `--seeded` and can never be written to `approved/`. Seeded applies use their own used-markers,
  and `apply` never overwrites a written list. Shown on the real recovery proposal:
  [gate-evidence/5-seeded-proposal-refused-after-fix.txt](gate-evidence/5-seeded-proposal-refused-after-fix.txt) (A4).
  Its A9 also fails there, because the old code's seeded apply had used the same marker. New test:
  `test_a_seeded_proposal_never_reaches_the_real_list`.
- **Finding 2:** new test `test_a_posting_changed_on_the_board_after_my_yes_is_refused` (A7 CHANGED). 16 tests, OK.
- **Finding 3:** the dead posting was *selected* for being absent from today's list and then re-checked against that list,
  so its "caught" is circular, and the gate's own re-check never saw it. The claim is now 7, all by the flag (C6).
- **Finding 4:** four, not five; the flag caught 15 of 19, not 19 of 19 (C6b, F4 above).
- **Finding 5:** APPROVAL.md amended in the open (v1.2): three fetches, not one.
- **Finding 6:** REGISTER section 3 and C15 now say that A1 is checked only at `decide`, and `apply` trusts the decision file.
- **Finding 7:** C12b reads the gate log for my real apply; `latest()` returns the newest record.
- **Finding 8:** SOURCES.md says who ran each step.
- **Findings 9, 10:** missing files written; the C5 and "as predicted" sentences corrected.
- **Not changed:** the recovery review sheet says "live run" and "9 in this review, 34 wait" (43, not 44: the removed
  posting is in neither). It is kept as the page that existed when I decided.
