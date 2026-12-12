# Transfer reflection: what I will hand over, what I will keep doing myself, and my decision

Written 2026-12-09 (JS5); my answers added 2026-12-11. Claude Code laid out the evidence each answer can point to,
from the records, and offered the choices; the choices are mine, picked on 2026-12-11, and Claude Code wrote them out
in sentences from the record.

## My decision: ship, narrow, defer or stop

**Narrow.** I will use this agent for my own search only as a board watcher and a shortlist behind the gate: at most
3 postings a sitting, each read in full by me before any yes, and never a keep from the filter taken on trust.
Clearance, export-control and other eligibility questions go to the employer or Northeastern's Office of Global
Services, not to the agent. Not ship, because the filter disagreed with my labels on 5 of 20 cards and Trick B fooled
it; not stop, because the gate held on all three live days: exactly what I approved reached the queue, a deferred
posting stayed out, and an unused yes expired and was refused (live day 3).

The record behind it:

- **What held:** live day 1 put exactly the four postings I approved into Jane's queue, as I reviewed them, and the
  independent checker passed ([evidence.md](evidence.md), success condition 1). Every hole the red-team attack found
  is fixed and tested; 179 of 179 planted mistakes were caught.
- **What the controlled failure showed, and my recovery:** a queue edit between uses is seen only by the independent
  checker, so the checker must pass before anyone works the queue (APPROVAL.md 1.2, rule 1;
  [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md)).
- **What did not hold:** the filter was fooled by Trick B; Trick A did not fool it as frozen, and fooled it only once
  a US address was added after the reveal ([TRICK-A-RERUN.txt](../js5/eval/2026-12-07T044944Z/TRICK-A-RERUN.txt)). It disagrees with my labels on 5 of 20 cards
  ([RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md)). The gate cannot make a wrong shortlist right; it only
  makes sure nothing reaches the queue without my yes.
- **What stays unchecked:** the boards' terms of use, how closely I read, and the two known gaps
  ([audit-note.md](audit-note.md), section 5).

## One task I will hand to an agent more readily after this work

**Watching the boards and saving their answers.** Over three live days the watchers fetched and saved every answer,
sent requests only to the three allowed hosts, reported the made-up board's 404 as incomplete every time, and wrote
nothing into Jane's queue without my yes ([js5/LIVE-DAY-1.md](../js5/LIVE-DAY-1.md),
[js5/LIVE-DAY-2.md](../js5/LIVE-DAY-2.md), [js5/LIVE-DAY-3.md](../js5/LIVE-DAY-3.md)).

## One task I will keep practicing myself

**Reading each full posting and judging fit and eligibility.** The filter got cards 08, 12, 15 and 19 wrong, and I
deferred Palantir's "Software Engineer - Environment Platform" twice, because its leadership and mentoring
requirement is not confirmed in Jane's profile (live days 1 and 3), a judgment the filter does not make. My review time (3 min 58 s for 4,920 words, with AI
assistance) is why rule 5 is now 3 postings a sitting and why I read each one myself (APPROVAL.md 1.3).

## One decision that stays mine

**Whether a posting goes into the queue.** Only I approve (APPROVAL.md rule 2); a yes is bound to the exact postings,
lasts 24 hours and is checked again at use.
