# Live day 2: Wednesday 2026-12-09

A later calendar day than [live day 1](LIVE-DAY-1.md), as [packet/plan.md](../packet/plan.md) step 6 asks. Claude
Code ran every step; no new decision was made.

| Step | When (ET) | What happened | Record |
|---|---|---|---|
| watchers | 2:12 AM | W1 (OpenAI) finished; W2 ended incomplete, as designed (the made-up board answered HTTP 404); Verkada and Palantir were read | `runs/2026-12-09T071253.367729Z-W1/`, `runs/2026-12-09T071256.203816Z-W2/` |
| gate status | 2:13 AM | 0 open yes, 4 postings in the queue, 1 deferred; 6 waiting | `python3 -m job_agent gate-status` |
| the queued postings, re-read | 2:13 AM | all 4 still listed on OpenAI's board, every bound field unchanged | a comparison with the newest saved answer by Claude Code, first done by hand with no saved output; since 2026-12-09 recomputed by `tools/claim_graph.py` (claim C13), output in [day2/queued-postings-recomputed.txt](day2/queued-postings-recomputed.txt). The gate never re-checks a queued posting (APPROVAL.md Section 9, known gap 1) |
| the controlled failure | 2:14 AM | triggered, caught by the independent checker, my prediction held | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) |
| the independent check, on the real files | 5:06 AM (added after the outside review, finding 6) | 6 passed, 0 failed, 1 informational | [day2/independent-check.txt](day2/independent-check.txt) |

## What changed overnight

- OpenAI's board went from 883 postings to 881: 5 gone, 3 new.
- One of the gone postings, "Full Stack Software Engineer, Codex", was on the waiting list. It left the list because it
  closed. It had never been proposed, so there was no yes to cancel.
- "Software Engineer, Integrity Foundations" moved up into the top ten and joined the waiting list.
- Nothing I approved or deferred changed.

## What day 2 could not show

My live day 1 yes was used within minutes, so there was no open yes for day 2 to expire or cancel. Expiry and a
change after a yes are shown by the gate's tests (APPROVAL.md cases G3 to G5 for changes, G10 for expiry, and my own test,
`tests/test_aravind_gate.py`), not by a live case.
