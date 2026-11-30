# PLAN.md: Job-Search Agent 4

**Version:** v0, an empty template. It contains no decisions yet.
**Decisions written by:** Ashwin Thankachan (TODO: date)
**Template:** Claude Code set up the headings and questions on 2026-11-29. It did not propose answers.

> **How to fill this in.** Replace each `TODO` with your own decision, in your own words. Short answers are fine.
> If you don't know something yet, write "undecided" and the reason. Don't leave it blank.
> The plan is reviewed (section 8) and committed **before any JS4 run**. If a later finding changes a
> decision, add it to section 10. Don't edit earlier sections to look as if you knew.

## Facts from earlier work, for reference only (not decisions)

Each fact was checked against the files on 2026-11-29.

- **JS2 boards** (`js2-loop-tools-diff/config/boards.json`): greenhouse/klaviyo, greenhouse/hubspotjobs,
  ashby/notion, ashby/supabase and lever/palantir, plus greenhouse/klaviyo-nonexistent-js2, which is marked
  `deliberate-failure`.
- **JS2 budgets** (start event in `runs/2026-11-09T20-21-52Z-live/trace.jsonl`): max_attempts 12, max_boards 6,
  max_retries_per_board 1, max_seconds 120, request_timeout 10 s, retry_delay 1 s.
- **JS2 live run 2026-11-09 20:21:52 UTC:** raw responses were saved for 5 boards, 805 postings. The run ended
  `incomplete`, so **no state was ever written**. No "seen" baseline exists from JS2.
- **JS1 Klaviyo state** (`js1-contract-and-watch/state/seen_ids.json`): 156 ids, last successful run
  2026-10-31 16:09:43 UTC. Ids only, with no posting text.
- **JS3 Claude claims** (`shortlist/claims-v1-2026-11-25T13-23-12Z/results.json`): 90 claims about 18 postings, made
  on 2026-11-25. None mentions sponsorship, visa or work authorization. Six mention salary.

## 1. What one run is for

TODO: one or two sentences. What does a run of this agent produce, and for whom?

## 2. The steps

For each step, give its inputs, its outputs, and its permissions: network (which hosts), file reads, file
writes, a Claude call, and whether a human approval is needed.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S1 | TODO | TODO | TODO | TODO |

Questions to answer for yourself:
- Which step is the only one that writes the memory (state) file? What approval does it need?
- Does any step call Claude? If so, what does Claude receive, and what may it change?
- Which step touches the network, and which hosts are on the allow-list?

## 3. Dependencies

Draw the order as a graph. Syntax reminder only; replace the placeholder nodes with your steps:

```mermaid
graph TD
  S1 --> S2
```

- **Does the graph have a cycle?** TODO
- **Can this order actually run?** An acyclic graph is not enough. TODO. Check that every input exists before
  its step starts, including on the first day when there is no memory. Check what happens when a board fails,
  and whether any step waits on a human who may not answer.

## 4. Evidence on the edges

For each arrow in section 3: what the earlier step hands to the next, and a condition a stranger could test
without trusting you. "Looks good" is not a condition.

| Edge | What is handed over | Testable condition | How a stranger tests it |
|---|---|---|---|
| S1 → S2 | TODO | TODO | TODO |

## 5. Stop conditions and refusal paths

- **The agent stops when:** TODO
- **The agent declines to continue when:** TODO
- **What it reports in each case:** TODO
- **After a failed check:** "A failed check is not an identical retry." What is different on the next try, or
  why is there no retry? TODO

## 6. Budgets

| Budget | Value | Who can change it | How a change is recorded |
|---|---|---|---|
| TODO | TODO | TODO | TODO |

## 7. The runs this plan covers

- **Day 1:** TODO. Is it live, or a replay of a saved response? A replay must be labeled seeded.
- **Day 2:** TODO.
- **Which boards:** TODO.
- **Who triggers each run:** TODO.

## 8. Review

- **Reviewer:** TODO. A classmate, a TA, or Claude as a first reviewer: name which one, and the date.
- **Where the reviewer's words are saved, unedited:** TODO
- **What I gave the reviewer:** TODO

| # | Criticism (short) | How I checked it myself | Accept / reject | Why |
|---|---|---|---|---|
| R1 | TODO | TODO | TODO | TODO |

## 9. The counterexample that changed the plan

- **The counterexample:** TODO. A concrete case where the plan as first written would do the wrong thing.
- **Found by:** TODO
- **What it changed:** TODO. Name the section, and give the wording before and after.

## 10. Decisions reopened later

Leave this section empty until the plan is committed. After that, add a row whenever a finding reopens a
decision. Don't rewrite the sections above.

| Date | Finding | Decision reopened | What changed and why | Commit |
|---|---|---|---|---|
