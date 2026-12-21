# 10 · Transfer reflection and decision

## Decision: **NARROW**
Chosen by me on 2026-12-20 (I picked it from four options Claude described, each with the evidence for it), and said in
my own voice at the end of the demo: use it only on this Chinook database, for simple questions, and still check
revenue answers myself, because the fan-out check misses three of four ways of writing that mistake.

Why, in my words: narrow because i wanted to check small in the beginning and themn go up the levels

The evidence behind it:
- held-out 20/20 at 1 and 3 attempts, but no question could trigger the failure the project is about (F9, audit #1);
- the fan-out check catches 1 of 4 forms of the mistake (audit #2, confirmed by running it);
- the policy held in every SEEDED run (DELETE and hidden DROP refused, database unchanged);
- the gate proves the card did not change after approval, not who approved (audit #3).

Not ship: the evaluation never made Claude fail, so "it works" is untested. Not stop: the read-only policy, the
independent check and the gate did catch every seeded failure.

## One task I will hand to an agent more readily
giving them simple queries and finding out the answers

## One thing I will keep practicing myself
how in tricky situations the agent acts

## Why my parts stay mine (driver's seat)
so that it has human interference and human in the loop checking what is right and what is wrong

Back: [09-audit-note.md](09-audit-note.md) · Start: [01-brief.md](01-brief.md)
