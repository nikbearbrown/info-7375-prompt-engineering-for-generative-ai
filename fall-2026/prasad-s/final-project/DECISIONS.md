# DECISIONS.md
Added 2026-12-13: options and evidence from Claude's notes of 2026-12-12; the choices and reasons are mine.

## D0 — 2026-12-12 — copy from the commit, not the disk
The final-project folder was created with `git archive` from JS5's commit c292bad, not copied from disk. A disk copy would have brought in .DS_Store and the ignored board files. The staged tree 8afe833c equals c292bad's JS5 tree (FINAL-CP1, commit 13e0645a), which proves the copy is exact. Copying from the commit was Claude's recommendation.

## D1 — 2026-12-12 — the cut (FINAL-CP2)
Options: A, leave the JS4/JS5 records in JS5's folder and link to them by permalink; B, one history/ folder inside the final; C, keep everything.
Evidence: no test needs the records — only GATE.md §2 is checked by a test. The cut took the folder from 367 to 137 files and from 14.5 to 5.1 MB. Comments in the code cite the specs, so the specs stay. A grader's agent reads the README and follows links.
A was Claude's recommendation; I chose it. Trade-off: the zip no longer contains JS5's records.
A over B because the records are already submitted where they sit in JS5's folder; copying them into a history/ folder duplicates 230 files to save a grader one click, and the README's permalinks make that click reliable. I'd switch if a link target couldn't be pinned to a commit.
Commit 161a2f59; 230 files removed; 693 tests OK.

## D2 — 2026-12-12 — keep state version 4 and notes.md
Options: continue from state version 4 (Dec 6), or start fresh.
Facts: the agent only judges postings it hasn't seen before. Run 3 (Dec 6) found 91 new postings after 7 days and kept 0. A fresh start first records a baseline and proposes nothing. No test needs state/ or notes.md.
Claude's recommendation; I chose it.
Continuity is the claim: the loop has memory across assignments, and resetting it would hide the thing JS4 built. I'd switch if the stranger run couldn't be made deterministic with v4 shipped.

## D3 — 2026-12-12 — the Python claim
Facts: 3.11.18 fails one test (test_hand_and_heldout_cannot_be_combined). 3.12.16 and 3.13.18 pass on Linux; 3.13.17 and 3.16.0a1 pass on my Mac. 3.9.6 gives 41 errors and 1 failure. The likely cause is a change to Python's argument parser in 3.12. The 3.11 failure came from Claude's experiment in a Linux scratch copy.
Options: (a) say "3.12 or later"; (b) add an explicit check so 3.11 works — a small build and a test.
I chose (b). A stranger on 3.11 shouldn't fail a demo over an argument-parser change; the fix is small and gets a test.

## D4 — 2026-12-13 — when to push
Facts: the stranger run is Wednesday, Dec 16, and running it from a fresh clone means the folder has to be on GitHub by then. The course's GitHub page: "A local-only commit is not a GitHub posting." JS5's lesson: verify a push on GitHub by its hash; merge origin/main, don't rebase.
Options: push before Wednesday and again at the end; or push only at the end and give the stranger a zip.
I chose push only at the end, and give the stranger a zip, because I don't want to risk anyone copying my project before the deadline. Trade-off accepted: the stranger run tests a zip of the committed tree, not a fresh clone, and STRANGER-RUN.md will say so plainly. The final push still gets verified on GitHub by its hash.

## D5 — 2026-12-14 — judge prompt v2
Options: A, keep v1 as frozen and report plainly that the judge applies JS1's rule; B, replace it with v2 asking the hand-label question from FILTER.md §5 (role, level including years, location), and restart the evaluation.
Evidence: v1 (JS1's revision, chosen by its 10/10 score without checking what it asks) tells Claude to apply a fixed relevance rule and not judge fit beyond it. It never checks level, so "Senior Product Manager" passes; its two-or-more-skills requirement is the one JS3's audit dropped for wrongly rejecting real fits; and it cannot rescue anything outside its own substring rule. Under A, "full WorthLoop" would measure Claude re-applying an older, stricter rule, not whether judgment adds anything — the comparison the film feedback asked for.
Claude recommended B; I chose B. Finding and fixing a mismatch before any run, in the open, is the kind of reasoning the professor says he grades.
Trade-off: I have now seen the 20 postings, so a prompt I wrote could end up fitted to them without meaning to. The safeguard: v2 was drafted by Claude strictly from FILTER.md §2 and §5, without seeing any sealed posting, and I checked it only against §5's wording. Two lines deliberately keep judgment where §5 is mechanical (role judged by text; stated years governing over a seniority word); one line was tightened to §5 (skills never change the verdict). Cost: about an hour, including the reply checker accepting a years field in Build 3.

## D6 — Fix the checker to match judge-v2, not the prompt (2026-12-15)
All 17 first judge replies failed the checker (evidence: review/judge_reply_shapes_2026-12-15.txt and review/judge_reply_fields_2026-12-15.txt). Every target_titles, locations and skills citation copied the whole list as CANDIDATE shows it; max_years_required, a single value, passed; every POSTING_FIELD citation passed. Cause: judge prompt v2, drafted by Claude.ai from FILTER.md §2/§5, dropped v1's sentence "one value per line, never a whole list", while the checker kept v1's single-entry rule. v2 told the judge to copy values exactly as written in CANDIDATE, and the judge did.
Options: (A) fix the checker under judge-v2 only — a résumé citation passes as one entry, or entries joined by " | " where every piece is exactly an entry — and re-check the 17 saved replies once, byte for byte, into new create-only records; (B) write prompt v2.1 with v1's sentence and re-run all 17, changing the frozen prompt after seeing replies; (C) retry with the same prompt, which would almost certainly fail the same way and abstain all 17.
Choice: A. The prompt is the frozen instrument; the checker was wrong relative to it. Trade-off accepted: a whole-list citation shows which résumé field the judge used, not which entry it compared — weaker evidence than one value per line. I would switch if the re-check left any reply invalid for a reason other than a whole-list citation, because then the checker fix would not be the whole cause and the remaining failures would need their own decision before any retry. 
Added 2026-12-15: the re-check ran once at FINAL-CP20 (f4bac46d): 17 of 17 first replies valid, 0 invalid. The switch condition was not met and no retry was needed; every judged position counts as attempt 1 valid.