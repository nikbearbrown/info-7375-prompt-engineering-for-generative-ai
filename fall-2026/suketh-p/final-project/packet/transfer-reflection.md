# Transfer reflection · Fine Print

The student's transfer reflection. It is section 3 of their message received by 12:49:52 EST on 2026-12-17, copied word for word. Claude Code added only this header, the headings, and the table under "Where the record shows it". The four options the weights apply to are compared in Claude Code's [Memo A](memo-a.md), which the student read first.

## The student's reflection

My decision is to defer live use. I’ll keep Fine Print as an offline course prototype. The held-out run matched 17 of 19 scored labels and needed 18 to pass. Only two held-out postings were labelled worth a look, so the evidence on wrong exclusions is thin. I also had to give 14 verdicts for 30 postings, and my L01 approval showed that a human override can still miss a requirement.

I’d give 25% to evidence strength, 20% to data exposure, 15% to consent, 15% to unresolved harm, 10% to action consequences, 5% to reversibility, 5% to benefit, 3% to review labour and 2% to maintenance. I put evidence and data use first because saving some review time would not justify relying on a failed evaluation or publishing posting text without a clear basis.

I’m comfortable delegating extraction and replay. I’ll keep checking the posting’s actual wording and making the shortlist decisions myself. I’ll revisit live use once I can establish permitted data use, pass Rule 10 on a fresh held-out set with more eligible postings, and measure review time against reading the postings by hand.

## Where the record shows it

Added by Claude Code. Each row links one of the student's statements to the file behind it.

| The student's statement | The record |
|---|---|
| "The held-out run matched 17 of 19 scored labels and needed 18 to pass." | [eval/REPORT.md](../eval/REPORT.md) |
| "Only two held-out postings were labelled worth a look" | [eval/LIMITS.md](../eval/LIMITS.md), point 1 |
| "I also had to give 14 verdicts for 30 postings" | [approvals/APPROVALS.md](../approvals/APPROVALS.md), L2, "Gate"; [proposals/decisions.jsonl](../proposals/decisions.jsonl) |
| "my L01 approval showed that a human override can still miss a requirement" | The audit correction of 2026-12-17 in [approvals/APPROVALS.md](../approvals/APPROVALS.md), L2; [shortlist/README.md](../shortlist/README.md) |
| The nine weights | Chapter 15's nine criteria, as listed in [Memo A](memo-a.md) |
| "delegating extraction and replay" | Extraction: [fineprint/prompt.py](../fineprint/prompt.py) and [fineprint/loop.py](../fineprint/loop.py). Replay: [README.md](../README.md), "Reproduce the results" |
| "making the shortlist decisions myself" | [gates.md](gates.md) |
| "establish permitted data use" | [SOURCES.md](../SOURCES.md), section 4; [data-boundary.md](data-boundary.md) |
| "pass Rule 10 on a fresh held-out set with more eligible postings" | Rule 10 in [CONTRACT.md](../CONTRACT.md); [eval/LIMITS.md](../eval/LIMITS.md), points 1 and 2 |
| "measure review time against reading the postings by hand" | Not measured yet: [Memo A](memo-a.md), "The strongest case against each option" |
