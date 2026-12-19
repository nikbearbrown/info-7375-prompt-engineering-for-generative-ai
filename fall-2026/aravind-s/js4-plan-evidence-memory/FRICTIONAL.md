# FRICTIONAL.md: Job-Search Agent 4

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
