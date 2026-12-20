# FINDINGS — what went wrong or surprised us while building the final project, in order

2026-12-20, Eastern time, taken from the commit that recorded each one. "Claude Code" found every one of these; Varnika
did not review them (she delegated the build: "please do everything on your own").

## F1. JS5's "Active TS" miss was a mislabel, not a miss (found about 14:59, while tuning flag v4; recorded in `271c2f7a`)

- JS5's FINDINGS F4 said the flag "misses 'Active TS'" on four "Security Systems Engineer" postings, and JS5 left it open.
- The text of all four says: "Active TS security clearance or willingness and eligibility to obtain a security
  clearance **is a plus**." A clearance that is a plus is not a requirement. JS5's flag v3 was **right** not to flag it.
- So JS5's must-skip **selection rule** (`active (ts|top secret|secret)` in `js5/evalset.py`) was wrong for these four:
  it matched the words without reading "is a plus". They are still skipped, by the filter (R1, R4), so the dev pass line
  is unaffected, but JS5's "the flag caught 15 of 19" should read "15 of 15 real requirements".
- **What changed:** flag v4 keeps v3's "optional" window for every new pattern. The JS5 dev set was not edited; this
  correction lives here and in [eval/RESULTS.md](eval/RESULTS.md).

## F2. Flag v4 catches two real requirements v3 missed, and changes nothing a person sees (about 15:00, `271c2f7a`)

- On all 1,057 development postings, v4 and v3 differ on exactly 2: two "Deployment Strategist" postings that say
  "What We Require Active **Full Scope Poly Level** clearance". v4 flags them; v3 did not.
- Both have a non-engineering title and the filter does not keep them anyway (close call, R1; checked on both fetches). On today's 1,072 postings the same 2 differ.
  So v4 changed **no** item on either day's shortlist. Its new patterns are proven only on CONSTRUCTED cases D1 and D2.

## F3. A key bug emptied the held-out "shown" stratum, and the first explanation of it was wrong (about 15:07, `0461697b`)

- `final/heldout.py` built the shortlist's keys as `board + "/" + id`, but a shortlist item's `ids` already hold full
  keys (`lever/palantir/<id>`). No key matched, so stratum S1 (postings the system shows a person) was **empty**, and the
  first `final.evaluate` run (not committed) reported two shortlisted postings as "not shortlisted" and H2 as FAIL.
- **Amendment 1** (`b248a12a`) explained the empty S1 as "every title on today's shortlist is a development title".
  That was written **without checking**. It was wrong: 44 of 45 shortlist groups have a development title; 1 does not.
- Found while asking why `final.evaluate` called a posting Varnika approved on 2026-12-13 "not shortlisted".
- **What changed:** one helper, `final.heldout.shortlist_keys`, used by both the draw and the evaluation; a regression
  test (`test_shortlist_keys_are_the_posting_keys_themselves`); **Amendment 2** in [eval/PLAN.md](eval/PLAN.md), which
  says Amendment 1 was wrong and redraws S1 only (1 item), committed before that item's label.
- **What it says about my process:** I wrote a cause into a frozen plan before checking it. The correction is on the
  record; Amendment 1's text was not edited.

## F4. The flag over-escalates a clearance listed under "What We Value" (about 15:09, `d32a2ca3`)

- Supplementary item 3, Palantir "DevOps Engineer" (`c3f40e41…`), says "Willingness and eligibility to obtain a U.S.
  security clearance" under **What We Value**, the nice-to-haves. Under Varnika's rule (JS3 labeling decision 2)
  nice-to-haves never count against him, and the judge labeled it FIT. Both flags (v3 and v4) escalate it, so it cannot
  be approved: one FIT lost.
- The flag's "optional" window reads only the 120 characters **after** a match; it does not know which section a line
  is in. This posting was also in JS5's batch of 2026-12-13, where Varnika escalated it because of this flag.
- **Not fixed.** The only evidence is one item of the supplementary set; a fix now would be tuned on the set that found
  it. The error is in the cautious direction (a person is asked, nothing is written).

## F5. A commit message says 16 where the draw gave 10 (`a6e3bb2d`, 15:04:54)

- The message reads "held-out draw of 16 (before any label)". The draw gave 10 (F3). Not rewritten (rewriting history
  would change every later hash); corrected in Amendment 1 and here.

## F6. The trail audit cannot bind JS5's genuine decision either (about 15:04; not predicted)

- Run on the JS5 folder, `final.trail` fails JS5's real apply-later list of 2026-12-13 on T3: JS5's gate logged the
  decide event but no hash of the decision file, so the files alone cannot show which file was decided.
- The decision was typed by Varnika at her terminal (JS5's record and her own account say so). The audit is right to say
  it cannot confirm it; it does not say the decision was forged.
  [controlled-failure/6-trail-on-js5-real-record.txt](controlled-failure/6-trail-on-js5-real-record.txt).

## F7. Times written by hand were wrong more than once (14:55–15:08)

- CONTRACT.md, PLAN.md, PREDICTION.md, Amendment 1, Amendment 2 and the controlled-failure README first carried times
  Claude Code estimated rather than read from the clock (up to 5 minutes late). Each was corrected to the commit time
  before results depended on it. From then on, times in this folder come from `date` or the commit.

## F8. Apply records named an absolute path on Varnika's machine (found 15:15, by Claude Code)

- `final.gate apply`, like JS5's gate, saved `"proposal": "/Users/<her user name>/…"` in each apply record. The one real
  refused attempt of today ([runs/2026-12-20T200432Z/apply-2026-12-20T201517Z.json](runs/2026-12-20T200432Z/apply-2026-12-20T201517Z.json))
  and two copied JS5 records in `data/js5-run/` carry it. JS5's copies are already public in JS5's folder.
- **Changed:** the final gate now records paths relative to this folder (`final/gate.py`, `rel`). The three existing
  records are **not edited**: one is today's evidence, two are byte-identical copies ([COPIED.json](COPIED.json)).
- The controlled-failure evidence was regenerated; only those path strings changed, and `outcome.json` is identical.

## F9. On Python 3.12, every fetch would have raised OSError (found 15:27 by Claude Code's clean-clone run)

- **What happened.** In a clean clone, Python 3.12.14 gave 2 errors in JS2's transport tests:
  `sock.settimeout(left)` in `agent/tools.py` raised `OSError: [Errno 9] Bad file descriptor`. Python 3.12's
  `http.client` closes the response, and with it the socket, as soon as the whole body has been read; Python 3.9's
  waits for one more read. The call is outside the `try`, so on 3.12 a board's whole, correct answer would have become an
  unexpected error. The README said "Python 3.9 or newer", and only 3.9.6 had been run.
- **Today's live fetch is not affected.** It ran on 3.9.6, where the socket stays open until that last read, so this line
  never raised there (the 156 tests of that moment passed on 3.9.6).
- **Changed.** A test that makes 3.9 behave like 3.12 was committed first, failing (`b0d43d04`: 1 error on 3.9.6, 2 on
  3.12.14). Then one guard in `agent/tools.py`: if `settimeout` fails, the socket is treated as closed; a closed socket
  cannot block, so the next read ends the loop or raises a `FetchError`. 158 tests pass on 3.9.6 and on 3.12.14.
  This is the only change to a copied JS2 file; [COPIED.json](COPIED.json) still holds the copy's old hash, and claim C13
  names the file.
- **Not checked.** A live fetch on Python 3.12, and any Python other than these two.

## F10. The read-only review found 10 genuine problems (15:35–15:44; judged by Claude Code)

- One `claude -p` review of `3345fb40`, read-only, with the git log. Its 10 findings are in
  [review/review-claude-2026-12-20.md](review/review-claude-2026-12-20.md); Claude Code's judgments and the responses are
  in [review/JUDGMENTS.md](review/JUDGMENTS.md). All 10 were judged genuine; none was a false positive.
- **The most important ones were missed by every test and by Claude Code.** The held-out set was mostly not held out (9
  of 11 postings seen before), and the agent can get past the gate's terminal check by importing the gate. Neither is
  fixed in code: the first is corrected in the plan (Amendment 3), the second is recorded as a limit.
- **Fixed in code, tests first** (`2cd2610d` → `ba59064d`): the trail audit binds each list's fields and bytes; flag
  v4.1 catches "Top Secret" alone; the evaluation says when H2 cannot fail; every kept SEEDED folder says SEEDED.
- **Not reviewed again.** The fixes were checked by the 166 tests, the claims check and the link check only.

