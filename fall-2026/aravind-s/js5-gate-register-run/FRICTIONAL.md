# FRICTIONAL.md: Job-Search Agents 5 and 4

JS5's entries come first; JS4's, as written, follow below.

# Job-Search Agent 5

My dated notes while building JS5. Claude Code organized them on 2026-12-11 from what I decided, typed and approved
during the work, as recorded in the commits and records each entry names; I read and approved them before they were
committed. The decisions and words in quotation marks are mine. ("AI can organize your notes; you must supply the
actual experience.")

## Sunday 2026-12-06

**Tried and expected.** I wrote my rules for the approval gate before any gate code existed: who may say yes (only
me), what cancels a yes, how long it lasts, my attention budget, examples of no, not yet and someone else, my failure
sentence and two tricks meant to fool my own agent. I approved APPROVAL.md 1.0 at 11:09 PM.

**Accepted, changed or rejected from Claude.** I accepted Claude Code's proposals for rules 1, 2, 4 and 5 (rule 5's
5 postings and 25 minutes were its estimate), marked every item of its list for rule 3 myself and chose whole-decision
review. Rules 6 to 8 are mine.

**Evidence:** APPROVAL.md 1.0 `bde9649`.

## Monday 2026-12-07

**What happened.** Overnight (from 11:40 PM Sunday), a fresh Claude subagent attacked the gate and found 11 holes, 4 kinds of crash and 3 gaps in my
spec; a separate helper writing the independent checker asked 37 questions about my wording. After a walkthrough of
the changes I approved APPROVAL.md 1.1 at 5:47 PM ("approve").

**My changes.** I kept two gaps as known gaps instead of fixing them: a queued posting is never checked again, and
struck-through text can read as its opposite.

**Still unsure.** Both known gaps are still open, and the first one is the brief's "unacceptable" case after a use
(the outside review's finding 5).

**Evidence:** the attack `32ef73f` (js5/attack/); APPROVAL.md 1.1 `0b643b0`; the checker `19340f8`.

## Tuesday 2026-12-08

**Tried and expected.** I filled in my own gate test: after my yes, posting 2's description changes, and I expected
the use to be refused, the queue to stay empty and all three postings to come back to me. It passed. I gave my notes
for the register, labeled the 20 evaluation cards before the agent ran on them, and locked my controlled-failure
prediction: the gate reports used, the checker fails the queue check and names the posting, and the posting stays
until I remove it.

**Live day 1.** I approved 4 postings and deferred 1 (Palantir, because it "requires leadership experience that is
not confirmed in Jane's profile") in 3 minutes 58 seconds. I said "I read them fully."

**Surprise.** The agent skipped 12 of 20 cards against my 13, and we agreed on only 15: Trick B fooled it, and R4 and
R5 got four cards wrong.

**Evidence:** my test `14bb31a`; REGISTER.md `72ecf95`; my labels `0b2b9b9`; my prediction `84530ac`; live day 1
`5fb0149`, `91cb508`; the evaluation `fd7d9af`.

## Wednesday 2026-12-09

**Live day 2 and the controlled failure.** My prediction held on all three points. I chose the recovery myself from
the options Claude Code laid out ("C: both"): the independent checker must pass before anyone works the queue, and
the gate no longer claims the queue is right between uses (APPROVAL.md 1.2).

**The outside review.** I predicted five findings before a fresh Claude reviewer looked. It found 14, matched my
fourth prediction and showed it was worse than I thought: editing the decision along with the queue passes the
checker. I judged all 14 genuine.

**My changes.** I revised rule 5 myself, against Claude Code's suggestion to keep 5 postings: "Five postings
containing around 4,920 words is a lot to review in one sitting. My measured time of 3 minutes 58 seconds does not
prove that I read every posting fully, especially since I used AI assistance to review the postings." The limit is now
3, and I review each full posting myself (APPROVAL.md 1.3, approved 5:23 AM).

**Accepted, changed or rejected from Claude.** Claude Code first recommended deleting my visa facts from Jane's
profile, then found the same line in 205 files and two documents and withdrew it; I chose to keep the line and mark
it personal in the register instead. I accepted its fact check of my prediction (I had named the wrong cards in item
2).

**Live day 3.** At 11:32 PM I decided on the first 3-posting proposal (defer, approve, refuse; 5 minutes 1 second)
and left it unused so the expiry could be shown live.

**Still unsure, in my Gap Account's words.** "The reviewer cannot determine whether a particular job's clearance or
export-control wording actually makes someone in Jane's situation ineligible", and Claude reviewed work Claude Code
mostly built, so they may share weaknesses.

**Evidence:** live day 2 `de92208`; APPROVAL.md 1.2 `408408c`; my prediction `c6129b2`; the review `8ea2a61`; my
verdicts `5d9de51`; APPROVAL.md 1.3 `8b26d34`; my Gap Account `3743314`; live day 3 `5fa5dec`.

## Friday 2026-12-11

**What happened.** My unused yes from live day 3 was refused as expired (rule 4), and nothing was written to Jane's
queue. I chose my decision (narrow), the task to hand over (watching the boards), the task to keep (judging fit and
eligibility) and to sign.

**Evidence:** the expiry `a009420`; the decision and sign-off in this commit.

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
