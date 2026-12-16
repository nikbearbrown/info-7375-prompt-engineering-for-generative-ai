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

## 1. It was late, and finished in a one-hour push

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
- I accepted almost every default (SOURCES.md).
- **The JS5 tests were written after the gate code**, not before.

## 2. What I checked, changed or learned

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

## 3. What I accepted, modified or rejected from Claude

- **Accepted:**
  - D1–D6 as written ("ok lets do it");
  - every review verdict ("agree");
  - **narrow** and the transfer defaults ("approve ef432942, agree, narrow, defaults").
- **Approved as proposed:** the real list, including **#2 "GTM Engineer, Growth" and #6 "Business Systems Engineer"**. Claude had pointed out that they look like keyword-only matches and offered `narrow`.
- **Rejected:** nothing.

Under a one-hour limit, accepting defaults was the trade I made. The gate records it honestly, but it doesn't make the defaults right.

## 4. Unresolved

- Location false friends ("Toronto, CA", and a field that contradicts the text).
- Relevance: keyword-only matches reach the shortlist.
- Authorization wording beyond the patterns; coverage never measured.
- The approval log can't prove who typed the yes.
- The release-time check doesn't re-check the posting's text.
- The 3 escalations (2 to a DSO, 1 to a recruiter) were never sent to anyone.

## 5. Traceability

Commits in this folder, in order:
- Dec 11: `97c620e` (copy), `bd20b87` (APPROVAL draft).
- Dec 16: `384d45f` (D1–D6 accepted), `ef73738` (gate code, live run, proposal), `235f144` (failure predicted), `7b1c984` (narrow, SEEDED proposal), `19cd87c` (approvals, releases, demos), `b2a0662` (eval set before running), `85280df` (G0 fix, eval v2), `3cd54e5` (audit predictions), `49b3962` (register, packet, review), then the review fixes and these documents.

Claude's outputs used as evidence are in `review/` and `runs-js4/2026-12-16T120454-live-js5-live/report.json`, with dates and models.
