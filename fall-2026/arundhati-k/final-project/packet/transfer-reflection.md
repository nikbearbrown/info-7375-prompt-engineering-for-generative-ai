# Transfer reflection (packet document 10/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** what you will hand to an agent more readily, what you will keep practicing, and your ship, narrow, defer, or stop decision with reasons.

**[ARUNDHATI]**

*My text, sent in chat 2026-12-19, pasted verbatim by Claude Code (format sample for an invented library agent; Claude listed the numbers from my evidence files). The number is from `evidence/eval/sponsor-eval-2026-12-19-scored.md` (31db7cab), unchanged in the recovery run (99085d7d).*

## What I will hand to an agent more readily

I would be more comfortable handing an agent repetitive tasks such as writing tests before changing code, checking large datasets, counting patterns, and collecting public job postings. The project showed me that an agent can find patterns much faster than I can manually, such as identifying how many sponsor-dataset rows have another row starting with the same first word.

## What I will keep practicing myself

I will keep practicing how to verify difficult employer matches by opening the original SEC EDGAR records and checking the legal entity myself. I also want to get better at writing predictions before seeing evaluation results. I learned that when evaluation evidence is prepared after results are visible, I need to disclose that clearly because it affects how independently the evaluation can be judged.

## My decision

**Decision: Narrow**

**Number:** 1 of 5 holdout companies matched correctly automatically, with 0 wrong automatic matches.

**Reason:** The system did not make a wrong automatic match in this small evaluation, but it only produced one correct automatic match. Three companies returned `unknown`, and one required human review. This means the system is cautious, but its coverage is too limited for me to rely on it broadly.

I will narrow its use to collecting public job postings and preparing sponsor-checking results for my review. I will not rely on it to make sponsorship decisions automatically or submit applications. I would not choose "ship" because the five-company holdout is too small and automatic coverage is limited. I would not choose "stop" because the collection, matching, and approval workflow still provides useful assistance when I review the results myself.


## Revisions
