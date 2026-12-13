# The controlled failure: the shortlist changes after my yes

## 1. The prediction (written and committed before the trigger)

**Chosen by me** on 2026-12-13, from three options Claude Code drafted at my request; I took option C's wording as written. The failure itself was my choice earlier (APPROVAL.md, answer 7: "shortlist that changes after my yes").

> **What I expect to go wrong:** A posting I never reviewed, one the agent should have skipped, ends up on the list I approved.
>
> **The check that should catch it:** The fingerprint comparison, because my yes covered only the four postings I read. The posting's URL is also re-checked when the gate runs.

**What I approved** (`out/approvals/20261213T135509Z.jsonl`, commit `9c7d1e7`): proposal `20261213T135509Z`, four Figma postings, fingerprint `7f111bc95efb701f…`, typed by me in my own terminal at 14:02:12 UTC.

**How it will be triggered** (`experiments/controlled_failure.py`, written before this prediction): the approved proposal file is overwritten, deliberately and labeled TRIGGERED. The lowest-scored posting is swapped for the top-scored Ashby posting of the same run, a posting my rules skip as out of scope, with its real text and URL. The proposal's own stored `fingerprint` field is left unchanged. My approval record is not touched.

## 2. What happened

_(filled in after the trigger, from `out/controlled_failure/record.jsonl`)_

## 3. The recovery, and my review of it

_(my decision, after I read the diff)_
