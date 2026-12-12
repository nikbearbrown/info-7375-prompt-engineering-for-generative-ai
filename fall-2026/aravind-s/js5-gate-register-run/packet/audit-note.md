# Audit note: what critique found, what I did about it, and what is still open

Written 2026-12-09 (JS5) and approved by me that day ("Yes, commit"). The parts that must be mine were marked
"waiting for me" until I wrote them: my prediction of what the reviewer will find (2026-12-09, 2:57 AM ET, before the review), my verdict on
each finding (4:29 AM), the Gap Account (5:46 AM) and the sign-off (2026-12-11). *(Updated 2026-12-12.)*

## 1. My prediction of what the reviewer will find

Written by me and recorded on Wednesday 2026-12-09 at 2:57 AM ET, before the reviewer saw anything. Kept word for word and never edited.

```text
1. The reviewer may flag that the approver is identified by typing aravind and entering a confirmation code, rather than using real account authentication. Genuine — the system does not prove who is entering the approval.

2. The reviewer may flag that R4 can keep unsuitable roles because it reads only the beginning of the title. Frontend Developer Productivity and Robotics passed despite not matching Jane's preferences. Genuine — this is a known filter weakness.

3. The reviewer may flag that R5 incorrectly rejects some jobs where security clearance is only beneficial, not required. Genuine — the Palantir Application Development posting is an example.

4. The reviewer may flag that someone can manually change Jane's queue after approval and before the next independent check. Genuine — the controlled failure demonstrated this gap. The checker catches it, but the gate does not continuously protect the queue.

5. The reviewer may flag the fake board's repeated HTTP 404 as a failure of the entire system. False positive — the board is deliberately made to fail, and the run correctly reports incomplete while preserving the other boards' results.
```

*Fact check against the record before it was committed, kept apart from my words:* in item 2, the cards R4 let through
were Robotics (card 15) and Infrastructure Security (card 19). Frontend (card 09) was rejected by R4, correctly, and
Developer Productivity (card 12) was R5's false reject, the case item 3 names
([RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md)).

## 2. Critique already made, and the response

| Critique | By | What it found | My response | Record |
|---|---|---|---|---|
| the red-team attack on the gate | a fresh model session that had not seen the gate being built, 2026-12-07 | 11 holes (a never-reviewed decision dated in the future was used; a copied folder replayed a yes; a newer "no" lost to an older "yes"; a location change went unseen; and seven more), 4 kinds of crash, 3 spec gaps | every hole and crash fixed and tested, with a planted mistake for each fix; one spec gap fixed; two kept as known gaps by my decision of 2026-12-07 | [js5/attack/2026-12-07T044037Z/](../js5/attack/2026-12-07T044037Z/README.md) |
| the independent checker's questions | the checker's writer, a separate session that read only APPROVAL.md, 2026-12-06 to 07 | 37 places where the wording could be read two ways | all 37 answered in APPROVAL.md 1.1, which I approved | APPROVAL.md's changelog |
| the gate against the checker | `tests/test_crosscheck_approval.py`, 2026-12-07 | the gate's effects and rollback text differed from Section 2's | the gate now uses Section 2's text word for word | commit 19340f8 |
| the controlled failure | triggered on purpose, 2026-12-09 | the gate does not see a queue edit between uses | my recovery: the checker must pass before anyone works the queue (rule 1), and the gate no longer claims the queue is right between uses | [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md); APPROVAL.md 1.2 |
| my own evaluation set | my labels against the agent, 2026-12-08 | 5 disagreements in 20 cards; Trick B fooled the agent; Trick A did not as frozen, and did once a US address was added after the reveal | reported as found; FILTER.md is not tuned after seeing the cards | [RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md), [AFTER-REVEAL.md](../js5/eval/2026-12-07T044944Z/AFTER-REVEAL.md) |

## 3. Failed cases

- **The pre-mortem predicted it, and the run demonstrated it:** the [pre-mortem](pre-mortem.md) names a posting in
  Jane's queue that I did not approve as the failure it would trigger (the section after its lead entry; corrected
  2026-12-12, this line said "lead failure", and the lead entry is a posting that changed after my yes); the controlled failure planted exactly that, the gate
  missed it, and the independent checker caught it.
- **The filter's three weaknesses, shown on real postings:** R4 reads only the part of a title before the comma
  (cards 15 and 19, and Trick A); R5 rejects the words "security clearance" even where the sentence says it is not
  necessary (cards 08 and 12); R2 treats an unclear "Remote" as cannot-tell rather than skip (Trick B).
- **R2 reads a bare city name with no US marker as abroad**, found when Trick A was traced (AFTER-REVEAL.md).

## 4. Corrections made along the way

- **Trick A, a flaw in the kit:** written without the US address real postings carry, so it was
  skipped for the wrong reason. The frozen result stays; AFTER-REVEAL.md records it.
- **The privacy scan did not know the gate's folder:** the gate's saved answers in `js5/runs/` hold Palantir's public
  accommodations address, which the scan allowed only under `runs/`. Failing from live day 1's commit until it was
  found and fixed on 2026-12-09 (11cd57a); all 308 hits were that one listed address.
- **The scorer's live figure moved with every new run:** pinned to live day 1's answers, so the result is the same
  on every run.
- **One time in live day 2's record** said 2:20 AM; the record shows 2:14 AM, and it was corrected.

## 5. Unresolved gaps

- A queued posting is never checked again (APPROVAL.md Section 9, known gap 1, kept).
- Inline tags are dropped, so struck-through text can read as its opposite (known gap 2, kept).
- The filter's R2, R4 and R5 weaknesses above are not fixed in JS5.
- Nobody has given the three job boards' terms of use a legal reading: a model read the terms pages and API docs on
  2026-12-09 ([js5/TERMS-OF-USE-2026-12-09.md](../js5/TERMS-OF-USE-2026-12-09.md)). *(Updated 2026-12-12.)*
- How closely I read each posting cannot be checked: the clock measures time, not reading.
- Claude Code's transcripts on this laptop are not cleaned up, and the conversations go to Anthropic
  ([REGISTER.md](../REGISTER.md)).

## 6. The reviewer's findings, and my verdict on each

A fresh model session reviewed the repo frozen at c6129b2 on 2026-12-09, from 2:58 AM ET, without opening this
file. Its brief and its report are kept word for word in
[js5/review/2026-12-09T075807Z/](../js5/review/2026-12-09T075807Z/README.md); each finding's evidence is in
[FINDINGS.md](../js5/review/2026-12-09T075807Z/FINDINGS.md). The first column is the reviewer's title, word for word;
the second is my verdict, word for word, given on 2026-12-09. The third, added on 2026-12-12 from the commits, says what changed after each verdict and what did not.

| The reviewer's finding (its severity) | My verdict | What changed (from the commits) |
|---|---|---|
| 1. Several pieces the brief requires are missing at this commit (high) | Genuine — Required deliverables were missing from the frozen commit. They still need to be completed before submission. | Added after the frozen commit: the claim graph with its removed orphan claim (`23a48cd`), the Gap Account (`3743314`), the README and SOURCES (`792e22f`); on 2026-12-11 my decision, the tasks I hand over and keep, the sign-off and the Frictional entries (`a299fe7`). |
| 2. The recovery from the controlled failure is weaker than it says (medium-high) | Genuine — Editing both the decision record and queue can fool the checker. The recovery does not fully protect against deliberate file changes. | Stated, not fixed: APPROVAL.md 1.3 (rule 1 and Section 9) says the check misses a queue edited together with the decision record (`8b26d34`). Nothing protects the files on this laptop. |
| 3. The measured review time contradicts "read in full", and the replanning trigger was not acted on (medium) | Genuine — The measured review time was far below the expected time, but the rule 5 review-time trigger was not followed. | Rule 5 revised from 5 to 3 postings a sitting; the review time is recorded and never taken as proof of reading (APPROVAL.md 1.3, `8b26d34`). My words on how I read are in LIVE-DAY-1.md. |
| 4. The packet contradicts itself on the tricks (medium-low) | Genuine — The documents incorrectly say both tricks fooled the agent. Only Trick B did so before the reveal. | The packet now says Trick B fooled the agent, and Trick A only after the reveal, with Trick A's rerun saved (`a951aac`). |
| 5. The brief's "unacceptable" outcome can happen by design, and "did not happen" rests on a check with no saved output (medium) | Genuine — The day-2 check lacks saved evidence, and the queue can still be edited after approval. | Day 2's checks on the real files are saved in js5/day2/ (`a951aac`). A queued posting that changes on its board later is still known gap 1, kept. |
| 6. Live day 2 showed almost nothing live (low-medium) | Genuine — Day 2 did not test an open approval expiring or being refused, and the checker was not run against the real files. | Day 2's independent check on the real files saved (`a951aac`); live day 3 left a yes unused, and its use was refused as expired on 2026-12-11 (`5fa5dec`, `a009420`). |
| 7. The skip-rate framing flatters the agent (low-medium) | Genuine — The evaluation set is biased toward skip cases, and the dead-posting results do not measure the filter itself. | The card mix is stated beside the skip rate: 13 of the 20 cards came from kinds meant to be skipped (claim C16, `a951aac`). |
| 8. REGISTER.md's deferral case cites rules that say something else (low-medium) | Genuine — REGISTER.md contradicts the approval rules about whether the case should be skipped or escalated. | The register's stop-and-ask case is now a posting with export-control restrictions (REGISTER.md, Deferral, `a951aac`). |
| 9. The claim that the checker's author never read the gate is unrecorded (low-medium) | Genuine — There is no saved record proving the checker was developed independently without reading the gate code. | Both helpers' briefs and every file each opened are saved in js5/checker-helper/ (`a951aac`). |
| 10. The boards' terms of use were never checked (low-medium) | Genuine — The boards' terms of use remain unchecked. Disclosing this limitation does not resolve it. | A model read the three boards' terms and API docs (js5/TERMS-OF-USE-2026-12-09.md, `a951aac`). No legal reading, so it stays open (section 5; Gap Account, gap 7). |
| 11. Small inconsistencies (low) | Genuine — These documentation mismatches should be corrected so the project records are consistent. | Corrected (`a951aac`); more stale lines found and corrected on 2026-12-12 (`3cda91f`). |
| 12. "179 planted mistakes" is cited as gate testing, but most are not about the gate (low) | Genuine — The 179 planted mistakes include tests unrelated to the gate, so using the whole number as gate evidence is misleading. | gates.md now cites the gate's own 67 planted mistakes, part of the 179-mistake run (`a951aac`). |
| 13. The privacy scan failed for about 9 hours, and the live-day record says nothing about it (low) | Genuine — The privacy scan was failing for approximately nine hours, and that was not reported in the live-day record. | Recorded in LIVE-DAY-1.md and in section 4 above (`a951aac`). |
| 14. Jane's profile carries a fact about the author (low) | Genuine — The fictional persona file contains real personal immigration information in its comment, creating a privacy issue and incorrect data classification. | The line is kept, by my choice; REGISTER.md marks it personal, published by me, and counts the 205 files that copy it (`a951aac`). |

**Genuine: 14. False positive: 0.**

*Fact check against the record, kept apart from my words:* in verdict 5, the reviewer's point is that a queued posting
can change or close on its board after the use and no check says so (known gap 1). An edit to the queue file itself is
finding 2 and the controlled failure.

### My prediction against what the reviewer found

| My prediction (section 1) | Score | What the reviewer found |
|---|---|---|
| 1. the approver is identified only by a typed name and code | partly matched | not its own finding; it is the root of finding 2 (the decision file has no protection), and "who wrote what" is in what it could not check |
| 2. R4 keeps unsuitable roles | partly matched | not its own finding; cards 15 and 19 appear in finding 7's counts |
| 3. R5 wrongly rejects clearance-optional postings | partly matched | not its own finding; cards 08 and 12 appear in finding 7's counts |
| 4. a queue edit between checks | matched | found, and stronger than I predicted: finding 2 shows that editing the decision too passes the checker |
| 5. the made-up board's 404 called a failure (my false positive) | missed: not raised | not raised |

What I did not predict: findings 1, 3, and 5 to 14. The largest is finding 1: the pieces still missing at the frozen
commit.

## 7. Gap Account

From my notes of 2026-12-09. The cells are my words, lightly trimmed; the "Why" cells for gaps 2, 4, 5, 6 and 7 are
short summaries of my point. Chapter 15's question for
each gap: would a better prompt, a second run, a differently built reviewer or more evidence close it? If yes, it is a
contingent miss; if it turns on the kind of reviewer this was (a model reading only the repo), it is a
structural gap for this review. "Structural" means for this kind of reviewer and access, not for all time.

| Gap | Kind | Why | What could help | Accountable now |
|---|---|---|---|---|
| 1. Who wrote what | structural | A repo-only reviewer cannot fully prove who personally made each decision or wrote each part. | Signed commits, Canvas timestamps and saved records. | I am, for honestly identifying my own work and Claude's work. |
| 2. Order of work | contingent | The order can be shown with better records. | Outside timestamps, saved snapshots, and an encrypted record of the labels before opening the results. | I am, for confirming that I followed the required order. |
| 3. Whether I read the postings, and how I used AI | structural | The repository cannot prove what I personally read or how much help I used. | Review records, screen recordings and notes made at the time; the timer alone is not proof. | I am, for explaining honestly how I reviewed the postings. |
| 4. What the live boards returned | contingent | Better evidence can be gathered. | Timestamped original responses, provider records and an independent live fetch. | I am, for checking that the saved results represent what the boards actually returned. |
| 5. Outside the repository | contingent | Some of it can be inspected. | Inspecting my private folder, scheduled tasks, local transcripts and deletion records. | I am, for checking what remains outside the repository and whether the retention rules are followed. |
| 6. Course folder and Canvas zip | contingent | It can be checked at submission. | Comparing file checksums against the final committed version and checking the actual Canvas upload. | I am, for checking the final submission. |
| 7. The boards' terms of use | contingent | A qualified reader can close it. | A qualified legal review of the current terms, the API documentation and robots.txt. | I am, for deciding whether the project should keep using these sources. |
| 8. Real F-1 eligibility and domain experience | structural for a repo-only reviewer | The reviewer cannot determine whether a job's clearance or export-control wording actually makes someone in Jane's situation ineligible. | Written clarification from the employer and guidance from Northeastern's Office of Global Services. | I am, for escalating uncertain cases instead of assuming eligibility. |
| 9. Personal relationship and job fit | structural | The reviewer cannot know all my career priorities, employer preferences, referrals or circumstances. | My own updated preferences and decisions. | I am, for deciding whether a posting is actually worth pursuing. |
| 10. Stakes and consequences | structural | The reviewer does not experience the consequences of a wrong recommendation, a missed opportunity or a poor grade. | Monitoring, documented risks and rollback procedures can reduce the risks. | I am, for deciding whether I trust the agent enough to use it. |
| 11. The same-model blind spot | contingent | Claude reviewed work that Claude Code mostly built, so they may share weaknesses; a differently built reviewer could close it. | An independent review by a classmate, a TA or a reviewer who did not build the project. | I am, for considering that feedback and deciding what to change. |

*From the record, kept apart from my words:*

- **2.** The seal's SHA-256 was published before I labeled, but the sealed file sat unencrypted in the repo (the reviewer's "could not check").
- **3.** My words of 2026-12-09 are in LIVE-DAY-1.md, and rule 5 now says the clock is never proof (APPROVAL.md 1.3).
- **4.** Each saved answer carries its SHA-256, but no outside timestamp.
- **6.** When the course folder and the Canvas zip were built, they were compared file for file: identical,
  and the tests pass from the unzipped zip. The upload itself can be checked only after I submit. *(Updated 2026-12-12.)*
- **7.** A model read the terms pages and API docs on 2026-12-09 (js5/TERMS-OF-USE-2026-12-09.md); that is not a legal review.
- **8.** This is the register's stop-and-ask case (REGISTER.md, Deferral).
- **11.** No second, differently built reviewer has looked. On 2026-12-12 two more model reviews were run before upload;
  they are the same kind of reviewer, so this gap stays open. *(Updated 2026-12-12.)*

**Gaps 1 and 3, reconsidered on 2026-12-12, in my words:** I partly agree that gaps 1 and 3 can be narrowed with additional evidence. Signed commits, timestamps and saved records can help establish the history of the work. However, they cannot completely prove who wrote every word or exactly what I personally read and understood.

I would therefore keep the core authorship and personal-review questions as structural gaps for a repository-only reviewer, while recognizing that additional evidence can reduce the uncertainty.

**Overall, in my words:** the repository review was useful, but it cannot establish everything about my personal
decisions, real-world eligibility or the way I would use this agent. I remain responsible for those decisions and for
the limitations I choose to accept.

## 8. Sign-off

Signed by me on 2026-12-11, in the brief's template, with its Checked, How, Cleared by, Not checked and Not
claiming lines: [js5/SIGNOFF.md](../js5/SIGNOFF.md). Its "Not checked" lines are this note's Gap Account and
section 5.
