# transfer-reflection — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

Evidence to point to: the controlled recovery ([CONTROLLED-FAILURE.md §4](../CONTROLLED-FAILURE.md#4-recovery-and-review), [recover.json](../out/controlled-failure/recover.json)), the evaluation results ([../out/eval/results.md](../out/eval/results.md)) and the gate's decision on today's proposal ([artifact.md](artifact.md)).

## Decision (ship / narrow / defer / stop)

I’d use the agent to collect and summarize public postings, but I wouldn’t rely on it to decide which ones are eligible or worth applying to. The filter kept a citizenship-only posting, and the closed posting slipped through both the filter and the gate; overall, the gate raised skips from 3/10 to only 5/10. I also had to catch by hand that the OpenAI role was hybrid in San Francisco or Mountain View and described a founding, experienced engineer role, despite being approved.

## One task I will delegate more readily

Collect public postings and make a table of titles, locations, and stated requirements. That saves time while leaving the fit decision with me.

## One capability I will keep practicing

Checking the current employer posting and judging location, experience, and sponsorship fit. Those details can decide whether an application makes sense, and the run showed me the agent can miss them.
