# FRICTIONAL.md: Job-Search Agent 5

> **How this was written.** **Section 0 is Hemanth's own account.** It is Hemanth's answers in chat on Dec 16, 2026 (EST), copied verbatim, typos included. Claude Code asked the questions and added only the record that each answer points to. **Sections 1–5 are Claude Code's factual log** of the same sessions, built from commits, files and command output. They attribute no feelings to Hemanth. Claude Code wrote the first version of this file before the JS4 grade came back. The JS4 grade said that version "records no experience of your own", so section 0 was added from Hemanth's answers.

## 0. In Hemanth's words (Dec 16, 2026, after 2:00 PM)

**Asked:** "What did you try or expect going in, and what happened that you didn't expect? What was the hardest decision or most confusing moment for you, and what did you do about it? What did you check yourself instead of trusting Claude?"

> 1. I tried everything and thought it would get relevant roles, but got few irrelevant roles
> 2. there was no confusing moment, and the hardest decision is to decide the gates and took a little time for that
> 3. I checked the plan, the review postings, and more than a 100 postings in previous assignemnts

**The record each answer points to (added by Claude Code):**
- **Answer 1, "got few irrelevant roles":**
  - **Hemanth's reviews:** 20 postings over three rounds; 13 kept, 7 dropped. Each drop gives experience as the reason: 4+ years, then 3+ years ([review](review/hemanth-shortlist-review.md), `packet/filter-v13.md`, `packet/filter-v14.md`).
  - **The eval set** still lets 2 of the 7 fake postings through, plus 1 of the 5 keyword-only postings (`evals/should-skip-report.json`).
- **Answer 2, "decide the gates":**
  - **The D1–D6 questions** were first asked on Dec 11 (`bd20b87`) and answered on Dec 16: "D1 keep, D2 keep, D3 15 per review, D4 any us location passes, D5 need F1-OPT sponsorship, D6 relevance is any AI Engineer role", then "D5 keep as is, D6 judge at review myself" (APPROVAL.md section 10).
- **Answer 3, "the plan, the review postings, and more than a 100 postings":**
  - **The plan:** D1–D6, above.
  - **The review postings:** all 20.
  - **Earlier assignments:** JS3 (submitted, `879f70e`). Hemanth blind-labeled 95 postings on Nov 22, relabeled 90 with the experience requirement visible on Nov 23–24, and labeled 20 more out of sample (96–115).

**Not answered.** A second question was asked at 2:06 PM: what Hemanth accepted, changed or rejected from Claude, what they still don't understand, what changed in how they think about agents and gates, and (optionally) why JS5 was late. Hemanth replied "its ok, we will submit the assignment". So none of those is answered here in Hemanth's words. The record of what Hemanth accepted, changed and rejected is in SOURCES.md, built from their quoted decisions.

## 1. It was late, and planned as a one-hour push

- **Dec 11, 3:40–3:46 PM:**
  - JS5 started: JS4 was copied unchanged (`97c620e`) and the APPROVAL.md draft was committed (`bd20b87`).
  - Claude asked Hemanth to accept or change D1–D6. **No answer came, and no other work was done.** The due date (Dec 13) passed.
- **Dec 16:**
  - Hemanth asked: "Dint we submit js5, is js5 completed?" Claude answered no: two commits, no zip.
  - Hemanth said Canvas was still open for late submission: "complete it in an hour and try to submit it".
  - Claude sent a plan, including what it would drop to fit the hour (no classmate or TA reviewer, no second live run, short packet documents, fewer tests, no round to improve relevance).
  - Hemanth: "ok lets do it". Work ran from 12:04 PM (`384d45f`) to the sign-off.

**What the hour cost:**
- The reviewer is only Claude, the same model family as the author.
- The fingerprint demo is SEEDED, not a real posting change.
- Until 12:31 PM, Hemanth accepted almost every default ("agree, narrow, defaults").
- **The JS5 tests were written after the gate code**, not before.

**The hour became more than two.** Between 12:31 and 12:40 PM, Hemanth pasted the JS4 grade ("I dont want you to do blunder mistakes") and said "yes" to redoing the parts that are theirs. From 12:40 PM to 2:06 PM, Hemanth:
- reviewed three lists;
- changed the filter twice;
- answered D1–D6;
- predicted H1–H6;
- judged the review;
- wrote the decision and section 0.

## 2. What was checked, changed or learned

| What happened | Evidence | What changed |
|---|---|---|
| APPROVAL.md predicted that "Applied AI Engineer, Public Sector" would escalate to a recruiter. Its full text says **"Active TS/SCI clearance"**, so G3 skipped it, and E2 fired on a different posting instead. The draft had read only a 160-character fragment | proposal `cb7dd8eb`, `not_proposed.skip` | reported here; the prediction stays as written |
| **My fake postings were broken.** All 7 were under 200 characters, so FILTER.md R13 said "cannot tell" and none of them reached the check it was built for | `evals/should-skip-report-v1.json` | v2 adds one neutral paragraph to each; the v1 report is kept |
| **A gate bug found by that same run:** G0 treated "cannot tell" as **skip**, but R13 says "cannot tell" is never a rejection | commit `85280df`, a test | G0 now defers it. 0 real postings were affected |
| v2: all 7 fake-posting predictions held, **including the 3 that fooled the agent** ("Toronto, CA", London written in the text, a sales job full of ML words) | `evals/should-skip-report.json` | not fixed. Listed under "Not checked" |
| The review's **F8 was a real bug:** a posting confirmed only through its job endpoint has no text in the run, so G3 and G4 never ran, and it could still be proposed. The SEEDED dead posting went through exactly that path | `packet/audit-note.md` | fixed with a test. Now the same SEEDED posting is deferred at G1 |
| F9's "unexplained changed proposal" was a **false positive caused by Claude's own review prompt**, which listed the release verdicts without the file paths. The 12:19 refusal was for the SEEDED copy in `proposals-seeded/` | `review/js5-review-prompt.md` | Hemanth agreed it's a false positive. Lesson: a reviewer can only be as right as what it is shown |
| Two timestamps written in documents were Claude's estimates and were wrong ("about 12:15" was 12:07; "about 12:30" was 12:21) | commit times | corrections added below the predictions, which are left unedited |
| The link checker failed on the README link, because the README still described JS4 at the time | `python -m js5.packet links` | the README was rewritten for JS5. "A link is a claim" caught a real stale claim |
| Claude wrote "He accepted" about Hemanth in APPROVAL.md | APPROVAL.md status line | fixed to "Hemanth accepted" in the next commit (`ef73738`) |
| **Claude Code released the final list twice** (`9f042e1a` at 13:19:10 and 13:19:12), by running the release command a second time. The gate allowed both | the two files in `releases/` | not fixed; both records kept; listed under "Not checked". If the agent ever applied, this would be a duplicate application |
| **The claim graph caught its own stale claims.** Rerunning the eval set after FILTER v1.4 overwrote the report, so 3 claims about the earlier report (36 not proposed, 3 fakes through) no longer matched | `python -m js5.packet graph`: 13/16, then 30/30 | the v2 and v1.3 reports were restored from git (`3cd54e5`, `6afd138`); the claims point at them; new claims cover the new numbers |
| **One approval record mixes Claude's words into the quote field.** The 13:16 narrow record has Claude's reading of Hemanth's numbering ("1–5 = ranks 1, 2, 13, 14, 15") in parentheses after the verbatim message | `approvals/approvals.jsonl`, line 7 | not edited, because the log is append-only. It is labeled "Claude's reading" and listed under "Not checked" |
| Claude told Hemanth in chat that they had dropped 9 postings. The records show **7** (13 kept of 20) | `review/hemanth-shortlist-review.md`, `packet/filter-v13.md`, `packet/filter-v14.md` | corrected in the next message; the files use 7 |
| A third estimated time was wrong: CONTROLLED-FAILURE.md §5 said "about 1:05–1:10 PM", but the recovery was committed at 1:04:56 | `b9675a49` | the heading was corrected |
| Hemanth's reason 2 says the agent is "doing a great job in checking the postings and applying for me". **The agent applied nowhere.** It has no code path to apply | REGISTER.md "Never" | Hemanth's words kept as written, with a labeled note in `packet/transfer-reflection.md` |
| Hemanth's numbers-in-words prediction (H3) found a form the digit reader missed: "four (4) years" | `tests/test_js5_recovery_v14.py` | fixed under the v1.4 flag. 0 real postings use that form |

## 3. What Hemanth accepted, changed or rejected from Claude

The full list, with every decision quoted, is in **SOURCES.md**. In short:
- **Changed:** D3 (budget 10 → 15), D4–D6 in Hemanth's words; R17 to 4 years; "AppliedAI" and the Microsoft stack; 7 of 20 postings dropped.
- **Rejected:**
  - fixing H2 now ("leave the signature limit, fix all the others");
  - Claude's "keyword-only" call on GTM Engineer and Business Systems Engineer: Hemanth kept both.
- **Accepted:** Claude's dead-posting prediction and SEEDED demo; the recovery list; and before the JS4 grade, the defaults ("agree, narrow, defaults"), which were later replaced.

## 4. Unresolved

- **Relevance:**
  - 2 of 7 fakes still pass: London written only in the text, and a Solutions Engineer job with ML words.
  - So does 1 of 5 keyword-only postings.
  - Staff/Senior titles with no stated years pass the filter.
- **R17 = 3 years:** Hemanth dropped every 3+ posting in the last review, but the rule still says 4. Not decided.
- **The approval log can't prove who typed the yes** (H2/F4). Hemanth chose to leave this.
- **Releasing the same yes twice is not prevented.**
- **The release-time check** doesn't re-check the posting's text. Ashby "live" means present in the listing.
- **Authorization wording** beyond the patterns: coverage never measured.
- **The escalations** (3 on the first list, 2 on the final run) were never sent to anyone.

## 5. Traceability

Commits in this folder, in order:
- Dec 11: `97c620e` (copy), `bd20b87` (APPROVAL draft).
- Dec 16: `384d45f` (D1–D6 accepted), `ef73738` (gate code, live run, proposal), `235f144` (failure predicted), `7b1c984` (narrow, SEEDED proposal), `19cd87c` (approvals, releases, demos), `b2a0662` (eval set before running), `85280df` (G0 fix, eval v2), `3cd54e5` (audit predictions), `49b3962` (register, packet, review), `40033db` (review fixes, 12:31), then Hemanth's redo: `0d92060` (review of the 10, 12:40), `6afd138` (FILTER v1.3, 12:46), `f08b6ed` (5 unseen, 12:48), `171238f` (ad6476c6, 12:50), `745fe28` and `b5b3fe2` (D1–D6, 12:53–12:54), `19fe453` (H1–H6 predicted, 12:59), `dcbc05f` (triggered, 1:00), `b9675a4` (FILTER v1.4 recovery, 1:04), `f810b7c` (narrowed, 1:16), `39ff09e` (final 9f042e1a, 1:19), `39c1aa9` (verdicts, 1:21), `e028411` and `d1c51b5` (decision and reasons, 1:27 and 2:00), `40b9b5c` (FRICTIONAL section 0, 2:06), `cfb44df` (packet to the final state, 2:11), then these documents.

Claude's outputs used as evidence are in `review/` and `runs-js4/2026-12-16T120454-live-js5-live/report.json`, with dates and models.
