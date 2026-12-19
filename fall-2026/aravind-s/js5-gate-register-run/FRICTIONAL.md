# FRICTIONAL.md: Job-Search Agents 5 and 4

JS5's entries come first; JS4's, as written, follow below.

# Job-Search Agent 5

My dated notes while building JS5, in my own words, written on 2026-12-12 about each day. They replace the earlier
version of these entries (commit `a299fe7`), which git keeps.

## Sunday, December 6

**Tried and expected:** I worked on the approval rules, including who can approve, what cancels an approval, how long it lasts and how many postings I can review.

**Surprise:** I realized that approving a posting needs to be tied to the exact version of the posting I reviewed. Otherwise, the agent could use an old approval after the content changes.

**My changes:** I accepted the suggested defaults for the basic approval action, decision authority, expiry and initial review budget. I made my own choices for refusal, deferral, escalation and the two tricks.

**Claude's part:** Claude prepared the approval document and explained the options. I reviewed the rules and approved version 1.0 before any gate code was written.

**Still unsure:** I was still unsure how to make sure an approval could not be reused or applied to a changed posting.

**What I learned:** An approval should be limited to specific postings and should expire rather than remain valid indefinitely.

**Commits:** APPROVAL.md 1.0 `bde9649`; the gate `2ba971d` and its commands `63b7469`; the evaluation set `7705c8d`.

## Monday, December 7

**Tried and expected:** I reviewed the red-team results and the questions raised about the approval rules.

**Surprise:** The testing found 11 holes, four types of crashes and three specification gaps. The checker helper also raised 37 wording questions.

**My changes:** I accepted the proposed fixes and kept two specification gaps as known limitations instead of claiming they were solved. I answered the wording questions and approved version 1.1.

**Claude's part:** Claude Code performed the red-team testing, prepared the checker helper and organized the questions for review.

**Still unsure:** I was still concerned about whether the gate could prevent someone from changing its records manually.

**What I learned:** Writing a rule is not enough. It also needs a clear meaning, a test and an explanation of what happens when it fails.

**Commits:** the red-team attack `32ef73f`; APPROVAL.md 1.1 `0b643b0`; the independent checker `19340f8`.

## Tuesday, December 8

**Tried and expected:** I wrote and ran my own gate test for a posting whose description changes after approval. I also prepared the register notes, labeled the 20 evaluation postings and wrote my controlled-failure prediction.

**Surprise:** My own test passed. The gate refused the changed approval, returned all three postings for review and left the queue empty. During the live review, I completed five decisions in 3 minutes and 58 seconds.

**My changes:** I approved four postings and deferred the Palantir Environment Platform role because its leadership experience requirement was not confirmed in Jane's profile. I also provided my own examples of refusal, deferral and escalation.

**Claude's part:** Claude prepared the test skeleton, register, evaluation set and review materials. I filled in the expected test results, ran the test and made the posting decisions.

**Still unsure:** The measured time was much shorter than the expected reading time. I did not want the number of postings to be more important than reviewing them properly.

**What I learned:** A passing automated test is useful, but it only proves the particular situation tested. It does not prove that the entire gate is safe.

**Commits:** my gate test `86abd6e`, `14bb31a`; REGISTER.md `72ecf95`; my labels `0b2b9b9`; my prediction `84530ac`; the six pre-run documents `eab370d`; live day 1 `5fb0149`, `91cb508`.

## Wednesday, December 9

**Tried and expected:** I reviewed the controlled failure, the outside reviewer's findings and the results of the later live decision.

**Surprise:** The independent checker caught the manually added posting, but the gate itself still reported that the approval had been used. The reviewer also found 14 problems.

**My changes:** I chose recovery option C, both narrowing the guarantee and requiring an independent check before using the queue. I judged all 14 reviewer findings genuine. I reduced the review budget from five postings to three, kept the personal visa information identified in the persona file, and wrote the Gap Account.

**Claude's part:** Claude staged the failure, ran the independent checker, prepared the outside review and organized the findings.

**Still unsure:** The queue can still be changed manually between checks. I also remain concerned about whether two watchers using the same program and computer provide enough independence.

**What I learned:** A system can pass its tests and still have weaknesses. It is important to state those weaknesses instead of claiming the system is completely safe.

**Commits:** live day 2 and the controlled failure `de92208`; APPROVAL.md 1.2 `408408c`; my prediction of the review `c6129b2`; the review `8ea2a61`; my verdicts `5d9de51`; APPROVAL.md 1.3 `8b26d34`; my Gap Account `3743314`; live day 3 `5fa5dec`.

## Friday, December 11

**Tried and expected:** I checked the unused approval after its validity period and reviewed the final evidence before signing off.

**Surprise:** The gate correctly refused the expired approval. This showed that the expiry rule was working in the tested situation.

**My changes:** I chose to narrow the agent's permitted use rather than ship it without restrictions. I signed off with the remaining limitations documented.

**Claude's part:** Claude ran the expiry check, organized the evidence and prepared the final project documentation.

**Still unsure:** I still want stronger protection against manual changes to approval and queue files and more real-world testing before relying on the system.

**What I learned:** Signing off does not mean claiming that everything is perfect. It means understanding the evidence, accepting specific limitations and deciding what the system should be allowed to do.

**Commits:** the expiry refusal `a009420`; my decision and sign-off `a299fe7`.

# Job-Search Agent 4

My dated notes while building JS4. My rough notes are organized with Claude Code at my request and checked against
the record, as the Frictional guide allows ("AI can organize your notes; you must supply the actual experience"). The
experiences and decisions are mine, and my notes are kept word for word outside the repo. Each entry ends with the
commits it points to.

## Wednesday 2026-11-25

**Tried and expected.** I reviewed the first JS4 plan (v0.1) and wanted to make sure the two watchers could safely
share notes without overwriting each other's work. I expected the review to find some gaps, but I did not expect as
many as twelve problems.

**Surprise.** The biggest issue was the lost update: both watchers could create the same next version of the notes,
and one could erase the other's work. My premortem predicted a second problem, and triggering it on purpose
confirmed it: a run could write the notes and then stop before updating its memory, leaving the two out of sync.

**My changes.** I qualified item 3 of the review: approval should be required before the first write, not before a
read-only fetch. I approved plan v1.0, including the notes budget of 400, and the first live run. After the premortem
exposed a leftover temporary file, I approved v1.1 so every run reports leftover temporary files.

**Accepted, changed or rejected from Claude.** I accepted all twelve findings of the review (a fresh, read-only
Claude reviewer) after checking each one, with my change to item 3. I accepted the premortem's finding about the
temporary file. The prediction itself is mine, committed before the failure was triggered.

**Still unsure.** I am still concerned about what happens when a run stops between writing the shared notes and
updating a board's memory. If the posting disappears before the next run, the two files stay out of sync for good:
the memory never records the posting, and its note stays without a matching memory fact.

**Evidence:** plan v0.1 `4ae45c8`; review 1 `5f9adce`; my verification and plan v1.0 `dca35b1`, approved `cc7c956`;
my premortem `dab3d60`, triggered `5e4b894`; plan v1.1 `64a4815`.

## Thursday 2026-11-26

**Tried and expected.** The first live run was scheduled for just after midnight. I expected both watchers to read
their assigned boards, finish their checks, and save their results and notes.

**Surprise.** The first attempt at 12:11 AM failed because the laptop was asleep and had no internet connection:
every board was unverified, and nothing was written to the memory or the notes. The retry at 12:45 AM worked: W1
finished, and W2 was incomplete only because of the fake board, as designed. OpenAI had 136 postings gone since
November 9 and 195 new postings. Every check passed. Both watchers also tried to create the same shared notes version
at the same time, but nothing was lost.

**My changes.** The retry ran under the approval I had already given, since the failed attempt wrote nothing. I
reviewed the successful results and the concurrent notes write. The result gave me more confidence in the
version-creation approach, because both watchers wrote their notes without losing any.

**Accepted, changed or rejected from Claude.** I accepted the day 1 results after reviewing them: the run's own
checker passed every claim, and the report showed the notes collision and that no note was lost.

**Still unsure.** The live collision is encouraging, but it does not prove that every possible failure between steps
is handled correctly. I also want to understand how independent the two watchers really are when they share the same
program, computer, and internet connection.

**Evidence:** the failed attempt `75f1e0c` (`runs/2026-11-26T051113.853509Z-W1`, `runs/2026-11-26T051113.854261Z-W2`);
day 1 `9653959` (`runs/2026-11-26T054502.389948Z-W1`, `runs/2026-11-26T054502.390755Z-W2`).

## Saturday 2026-11-28

**What happened.** Day 2 ran live at 6:54 PM ET: OpenAI had 1 new and 1 gone posting since day 1, Verkada 1 gone, and
Palantir no change. All 18 checks passed, and the watchers collided on the notes again with nothing lost. Then I
decided which checks count as independent and picked my own test.

**My ten independence calls,** as I wrote them:

1. Board read or unverified. Partly: the checker reads the saved answer independently, but it relies on the agent's
   recorded status code and cannot fetch the board again.
2. Counts of postings, new and gone. Independent: it recounts directly from the saved answer and memory instead of
   trusting the agent's numbers. It also caught the planted 99-versus-0 error.
3. Counts of kept, rejected and cannot tell. Not: it only checks whether the filter's decisions were copied correctly.
   It cannot catch a wrong filter decision.
4. A posting is new. Independent: it independently compares today's answer with the saved memory to determine
   whether a posting is new.
5. A posting is gone. Partly: it checks the comparison independently, but both treat a temporary disappearance as a
   gone posting.
6. A posting is live. Partly: it checks the posting against the answer and the board's listed status, but neither
   can detect a closed job that is still listed.
7. Location. Partly: it uses its own location checker, but shares the same persona, location fields, and field
   assumptions.
8. Work-authorization wording. Partly: its sentence splitter and word list are separate, but both can miss
   authorization wording that matches neither list.
9. Pay. Partly: it uses a separate pay pattern, but pay missing from the posting text remains invisible to both.
10. The two watchers. Not: both use the same program, laptop, internet connection, and rules. They cannot
    independently validate each other, and one outage stopped both.

**My test.** I chose the fake board. Situation: the fake board returns an unsuccessful response while the other
boards complete their checks. What must happen: the overall run must be marked incomplete, and the fake board's
memory must remain unchanged; the successful boards should not cause the failed board to be treated as successfully
checked. I filled in my five expected results from my own prediction (the run incomplete, both real boards read, the
fake board unverified with no counts, its memory unchanged) and ran the test myself: it passed on W2's real day 2 run,
replayed in a temporary folder.

**Accepted, changed or rejected from Claude.** I made all ten calls myself, from a table of what each check reads and
what it shares with the agent, and I wrote my test's situation and expected result myself.

**Unresolved.** By my own calls, no check can catch a wrong filter decision, and six checks share a blind spot with
the agent.

**Evidence:** day 2 `780d855` (`runs/2026-11-28T235430.917309Z-W1`, `runs/2026-11-28T235430.917309Z-W2`); my test
`tests/test_aravind_fake_board.py`.
