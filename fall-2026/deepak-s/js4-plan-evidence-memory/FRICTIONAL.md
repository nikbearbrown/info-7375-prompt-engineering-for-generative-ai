# FRICTIONAL.md: Job-Search Agent 4

Deepak Kumaran T S · INFO 7375 · fall 2026

Entries are collected at each phase with AskUserQuestion, with the real time, and written verbatim from my answers. Where I picked an option Claude Code drafted, the entry says so. Entries written later are marked (retrospective).

## Entries

### Phase 0: setup and facts (2026-12-06 12:55 EST, entry written the same session)
Commits: e8ccb47 (starter files), e339ff6 (JS3 import, 738 passed), 9e9085d (day-1 dataset), f261a72 (CAPTURE.md and evidence/manual-capture/20261206T174236Z), d127b51 (fact-check fix). Collected by AskUserQuestion; all four answers below are options I picked, so each is marked "chosen from options drafted by Claude Code". My first answers to questions 1 and 4 were not answers (pasted guidance text), so Claude Code asked those two again.

- **What I tried or expected:** "I expected the JS3 import to be a straight copy with 738 passing, and the 'gone' ids to come back 404 on the first try." (chosen from options drafted by Claude Code)
- **What happened that I did not expect:** "Both ids Claude Code guessed were gone (oldest postings) returned 200. Only ids missing between the 11-10 and 11-25 lists returned 404." (chosen from options drafted by Claude Code; see CAPTURE.md, requests 02, 04, 06, 07)
- **What I accepted, changed or rejected from Claude:** "I accepted the import and capture as run, and chose 2 more GETs for known-gone ids when the guessed ones were live. I kept field_survey.py despite the 'no .py' rule, with disclosure." (chosen from options drafted by Claude Code)
- **What I understand now or still do not:** "An old posting is not a gone posting; only a fresh lookup at the source says gone, and even a 404 needs the board checked first." (chosen from options drafted by Claude Code)

### Phase 1: the plan and its two review rounds (2026-12-06 13:35 EST, entry written the same session)
Commits: 7ea728f (draft and plan_check.py), 640116d (round 1 applied), f95a87e (round 2 applied), 2357c98 ("js4: PLAN.md reviewed, before the first run"). Evidence: evidence/plan-review/round1/, evidence/plan-review/round2/, evidence/plan-review/plan_check_negative.txt. Collected by AskUserQuestion. All four answers are options I picked, so each is marked "chosen from options drafted by Claude Code". My first pick for question 3 said 18 accepted. The record says 19, so Claude Code asked again and I chose the corrected wording. The plan-approval question had also miscounted round 2 ("8 accepted" instead of 9). My approval stands, because PLAN.md itself was correct.

- **What I tried or expected:** "I expected the reviewer to find a few wording problems, since plan_check already said the plan was acyclic and executable." (chosen from options drafted by Claude Code)
- **What happened that I did not expect:** "plan_check said 'executable: yes' on a plan whose worst case was 24 requests and whose first run would bypass the version check; the checker only knew what I typed into it." (chosen from options drafted by Claude Code; review round 1, C3 and C5)
- **What I accepted, changed or rejected from Claude:** "I accepted 19 of 20 criticisms (two of them only in part) and rejected R2-C1. I chose network time for max_seconds and the 'gone (list membership)' label for Ashby, and I kept the liveness cap at 6." (chosen from options drafted by Claude Code, after a correction)
- **What I understand now or still do not:** "Acyclic only means the order makes sense; runnable means every input exists, every permission is granted and the budget covers the worst case, and only the second one needed a reviewer." (chosen from options drafted by Claude Code)

### Phase 2: the build (2026-12-06 13:59 EST, entry written the same session)
Commits: bdb4ae3 (memory, notes, steps S4-S10, tests/js4), d4bd669 (EVIDENCE.md, PLAN.md section 8), 8abdebb. Decisions 54 and 55 are in PLAN.md section 8, entries 1 and 2. Collected by AskUserQuestion. All four answers are options I picked, so each is marked "chosen from options drafted by Claude Code". My first picks for questions 2 and 4 said the JS2 tests were mine. Their headers say Claude Code wrote them on 2026-11-10, so Claude Code asked again and I chose the corrected wording.

- **What I tried or expected:** "I expected the reviewed plan to translate straight into code, since two review rounds had already fixed its gaps." (chosen from options drafted by Claude Code)
- **What happened that I did not expect:** "Two JS2 tests that Claude Code wrote for my JS2 on 2026-11-10 blocked two reviewed decisions: no delete calls meant no removable lock, and an exact flag list meant no --js4-memory flag, so both moved to the Reopened decisions log." (chosen from options drafted by Claude Code, after a correction)
- **What I accepted, changed or rejected from Claude:** "I chose fcntl.flock on a kept lock file over renaming locks aside, and the js4_budgets.json marker over keying JS4 mode on the state file; I accepted the rest of the build as Claude Code wrote it." (chosen from options drafted by Claude Code)
- **What I understand now or still do not:** "The JS2 tests acted like a contract the new plan had to respect, and logging the two changes was more honest than editing the plan to look as if I had known." (chosen from options drafted by Claude Code, after a correction)

### Phase 3: the day-2 run and the demonstrations (2026-12-06 14:07 EST, entry written the same session)
Commits: a108abb (state v1), 826dbe2 (day-2 run 20261206T190004Z), dbd63d2 (two-day diff, liveness, checks, v1 to v2), b8a9942 (stale write rejected), 9274ab6 (fresh is not true), 166b96c (checks on real data, planted error), 92a7d36 (premortem, before the trigger), 55d222d (race triggered), d2e26e2 (report and two-day diff). Collected by AskUserQuestion. All four answers are options I picked, so each is marked "chosen from options drafted by Claude Code".

- **What I tried or expected:** "I expected only a handful of postings to disappear in eleven days, and the liveness budget of six lookups to cover them." (chosen from options drafted by Claude Code; evidence/memory/two_day_diff.txt shows 102 gone candidates)
- **What happened that I did not expect:** "The sponsorship check passed 'Visa, Mastercard' and 'BIN sponsorship models' because 'visa' was one of its context words, so a check I trusted let card-network text through." (chosen from options drafted by Claude Code; evidence/checks/real_check_outputs.txt)
- **What I accepted, changed or rejected from Claude:** "I predicted the lost update before it was triggered, chose to record the Visa false passes instead of tightening the check after the fact, and corrected my own answer that all four checks were independent to only the liveness lookup and the trace recount." (chosen from options drafted by Claude Code)
- **What I understand now or still do not:** "Memory is only as true as its last check: six postings my memory called live were gone, and 86 more are probably gone but I could not afford to ask." (chosen from options drafted by Claude Code; evidence/memory/fresh_is_not_true.txt)

### Phase 4: the documents and the sign-off (2026-12-06 14:29 EST, entry written the same session)
Commits: 9958efb (MEMORY.md, WORKERS.md, EVIDENCE.md outputs), e3321e6 (SIGNOFF.md), and the README.md and presubmit commit. Collected by AskUserQuestion. All four answers are options I picked, so each is marked "chosen from options drafted by Claude Code".

- **What I tried or expected:** "I expected the documents to be a write-up of what already ran, with nothing left to decide." (chosen from options drafted by Claude Code)
- **What happened that I did not expect:** "Writing 'Checked' made it plain that every JS4 test was written by Claude Code; the brief asks for my own tests, and I had none to name." (chosen from options drafted by Claude Code; SIGNOFF.md "Checked")
- **What I accepted, changed or rejected from Claude:** "I corrected the How line to say I read the recomputation outputs, listed four real gaps under Not checked, left 'Not the whole market' out of Not claiming, and signed." (chosen from options drafted by Claude Code)
- **What I understand now or still do not:** "My signature covers the judgments I made and the outputs I read, not code I did not write; the sign-off has to say that or it overclaims." (chosen from options drafted by Claude Code)
