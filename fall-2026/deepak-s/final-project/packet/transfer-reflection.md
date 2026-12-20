# Transfer reflection

INFO 7375 final project packet, document 10 of 10, for branch `final/info7375`. The answers
under each heading and every quoted passage are Deepak's, word for word. Claude Code wrote the
headings, the sentences that connect them (about Deepak, in the third person) and the record at
the end, which gives each answer's date and where it is kept. First committed Dec 19, 2026
(`f0faa52`); his two Dec 20 answers replaced the first two entries.

Related: [brief.md](brief.md), [evidence.md](evidence.md), [audit-note.md](audit-note.md).

## What I will hand to an agent more readily

> I would trust an AI agent sooner with systematic audits and contract testing, because this project showed me it could catch stale claims, exposed private details, and real gaps in the code before submission. The live cost estimate was also close to the actual cost, which gave me more confidence in using it for bounded, verifiable checks.

## What I will keep practicing

> I need to get better at independently reviewing diffs, checking evidence, and making the final decisions instead of relying on AI summaries or another AI's advice. This project showed me that the responsibility for judging whether the system is safe, accurate, and genuinely useful—especially for blind students and teachers—cannot be handed off to an agent.

## The driver's seat

What Claude Code did and what Deepak did: he chose to use this record as it was shown to him,
"Claude Code wrote the code, tests, packet drafts and contract text from your decisions; you
decided, approved each commit, and answered today's questions."

Why that part stays his, in his words:

> Claude Code helped implement the software and a separate Claude conversation reviewed implementation reports and helped draft instructions. I made the project-design decisions, evaluated the evidence, approved changes, conducted the physical testing and remain responsible for the final scope and claims. Using AI assistance does not transfer responsibility for those decisions.

The contracts and their tests, in the option text he chose: "Claude Code wrote the files from
my decisions; I set what each contract requires and approved each commit." Each of the three
contracts in [plan.md](plan.md) was committed with its tests before any implementation code.
Claude Code's own write calls created the three test files in the Dec 17, 2026 session.

## Ship, narrow, defer or stop

The decision, in his words: "Narrow."

His reasons:

> I want to preserve the working demonstration and the evidence-grounded question-answering design, but I do not consider the current evidence sufficient to claim that the system is ready for unrestricted classroom use. Gate B failed its touch-accuracy target, no blind-user validation has been established, and the observed question response time is approximately five seconds against a two-second target. I am therefore narrowing the claim to a prototype demonstration with explicit limitations, rather than presenting these capabilities as proven accessibility outcomes.

What evidence would change it:

> 1. A repeatable touch-accuracy evaluation meeting the defined target across appropriate devices and users.
> 2. Successful testing with blind and low-vision students or qualified accessibility educators, together with measured question-response performance against the documented budget.

Who can revisit it, in his words: "Only me".

The evidence Deepak was shown before deciding, each row with its file:
[evidence/decision-evidence.md](evidence/decision-evidence.md), rows E1 to E19, prepared by
Claude Code with no recommendation. The rows that bear against shipping: E7 (touch on the iPhone
failed Gate B), E8 (Gates C and D never closed), E9 (no test with blind students or teachers),
E10 (phone latency not measured; 5.0 s at p50 on a Mac against a 2.0 s budget), E11 (three
synthetic voice clips), E12 (a sighted helper sets the corners), E13 (labels spoken without
approval), E15 (the held-out questions use the development sheets), E17 (the permission gap
found in review F10) and E19 (no stranger run). His reasons name three of them: Gate B (E7), no
test with blind users (E9) and the question response time (E10).

## Record of the answers

Each answer was given to Claude Code's questions and recorded word for word in `TRACKER.html`
before it was used here. To find one, search the tracker for the decision title or the answer's
words ([README.md](../README.md#repository-files) explains the tracker and its "rev" numbers).

| Section | Answer and date | Where it is recorded | Earlier answer it replaces |
|---|---|---|---|
| Hand to an agent | Dec 20, 2026 | decision "INFO 7375: transfer, new answers Dec 20" (rev 701) | Dec 19: the offered option "Nothing more" ("Nothing; I'd hand off the same as before."), decision "INFO 7375: transfer, hand to an agent" (rev 659) |
| Keep practicing | Dec 20, 2026 | decision "INFO 7375: transfer, new answers Dec 20" (rev 701) | Dec 19: "Working on similar helpful projects like this", decision "INFO 7375: transfer, keep practicing" (rev 660) |
| Driver's seat, what each did | Dec 19, 2026: the offered option "Use what's on record" ("Use exactly the record above for what Claude did and what I did; no statement of why."), quoted above | rev 662 | none |
| Driver's seat, why | Dec 19, 2026 | rev 678 | none |
| Contracts and tests | Dec 19, 2026: the option "Claude typed, I decided", whose text is quoted above, chosen after he was shown Claude Code's write calls (rev 648) | decision "INFO 7375: contracts authorship, after the transcript check" | "I wrote them" (rev 647) |
| Decision, reasons, what would change it | Dec 19, 2026: "Narrow." (rev 677), recorded as "NARROW" with his reasons (rev 675), and what would change it (rev 676) | revs 675 to 677 | "Ship" earlier the same day (rev 655), with "Skip" for its reasons and for what would change it (revs 656, 658), and "Skip" for the decision he keeps (rev 661); he asked that the change be stated (rev 684) |
| Who can revisit | Dec 19, 2026: "Only me", given for Ship, not asked again after the change | rev 657 | none |
