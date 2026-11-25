# PLAN.md — Job-Search Agent 4: the plan, the evidence, the memory

**Author:** Prasad Shinde
**Written:** 2026-11-25, before any JS4 run
**Version:** v1 — 2026-11-25
**Started from:** JS3 at fbfebef8 (fall-2026/prasad-s/js3-filter-tool-score/). JS4 builds on my own JS1–JS3 code. It does not build on the Reallocation Engine. The instructor's Lectern is reference only, cited in SOURCES.md, no code copied — the same rule I set in JS2.
**Written against:** FILTER.md v1 (2026-11-15), SEAL.md v1.3 (2026-11-16), GATE.md v0.3, CONTRACT.md v0.8, and the JS3 code and state at fbfebef8. The JS3 commit is checked with `git log -1 --format=%H` in the course repo; the four documents are the copies in the JS3 folder at that commit.

## 0. The runs this plan covers

- **Run 1 — live, planned Sat 2026-11-28, on my laptop.** The watcher fetches the four watched boards, diffs against the JS3 seen state, filters and scores what is new. Purpose: the first JS4 run, and day one of the two-day memory comparison.
- **Run 2 — live, planned Sun 2026-11-29, on my laptop.** The same watcher, one day later, against the state Run 1 wrote. Purpose: the two-day diff, and the "fresh is not true" case — a posting memory lists as live that is gone in Run 2's response. If Run 2 cannot run live, it runs against Run 1's saved response, labeled seeded, and says so.
- **Seeded runs — constructed inputs, labeled, run as needed before 2026-12-01.** Three of them: (a) the planted-error evidence check (a claim whose number differs from the trace); (b) the stale-write rejection (a write based on an old state version); (c) the premortem trigger in Step 2 of the brief (the shared-notes failure, predicted in the premortem before it is triggered). Seeded inputs are invented for the test and labeled constructed wherever their output appears.
- **Standing constraint on every run:** the final project's held-out set (SEAL.md: 20 postings, 15 product + 5 other, lowest ranks under seed a6ac8bbb, sealed 2026-11-15 before any tuning) is never opened, labeled, or counted by a JS4 run. The diff excludes its ids; the MCP server refuses them. Its sizing rule, decided 2026-11-22 and recorded here as the brief for JS4 requires: the set stays at 20 as sealed; worth-it postings run about 1 in 30 overall in my last test (about 1 in 22 among product-titled postings), so the set likely holds none or one; the exact count is reported after the final test runs, never counted in advance; the bar is that WorthLoop misses none of them, with the other checks (keeps at most 2 of the rest, every packet claim supported, zero fingerprint mismatches, all five traps handled as decided in advance) carrying the weight.

## 1. The steps

| Step | What it does | Inputs | Outputs | Permission: the rule that allows it, or the amendment it waits for |
|---|---|---|---|---|
| S1 Fetch | Fetches the four watched boards (Stripe, Robinhood, Duolingo on Greenhouse; Notion on Ashby) plus the fails-on-purpose board, as in GATE.md §0 | Board list and URLs from GATE.md §0 and CONTRACT.md v0.8; the run budget from GATE.md §2 | One raw response file per board under evidence/, or a recorded failure per board | GATE.md §5: exact-match https allow-list (boards-api.greenhouse.io, api.ashbyhq.com). GATE.md §2 budgets apply |
| S2 Diff | Compares each board's postings against the seen state, by (board, id) | S1's raw responses; the state file at its current version | Three lists per board: new, still present, gone. The final's sealed ids are excluded before any list is written | Reads and writes stay inside the JS4 folder (GATE.md §5). No new permission needed |
| S3 Filter | Runs FILTER.md F1–F8 on the new postings | S2's new list; the postings' cleaned title, location, and text (F1) | Verdict per posting (relevant / not relevant / cannot_tell, F7), score 0–5 (F5), and the ranked shortlist (F8) | No external access. FILTER.md v1 is the rule; this plan does not amend it |
| S4 Score | Claude scores shortlisted postings through the MCP tool score_posting | S3's shortlist; the posting text | A score and evidence spans per posting, saved as received, with the date | The MCP server's own tool policy. Today Claude reaches exactly one tool, the scorer; no other tool is called |
| S5 Evidence checks | Checks the claims the run's summary will rely on, against the source, per the tool evidence matrix | The claims drafted from S2–S4 outputs; S1's saved raw responses (and, for liveness, S1's response itself — no second fetch) | One result per claim: supported, contradicted, or insufficient (FILTER.md §2), with the span or field that decides it | Reads only, inside the folder. A live re-fetch for a check is not permitted under this plan; it would need an amendment and budget room (see §2) |
| S6 Notes | Two watchers write to one shared notes file: watcher A covers the Greenhouse boards, watcher B covers Ashby (Notion) | S2's lists and S3's verdicts for each watcher's boards | Appended entries in notes.md, each labeled with its watcher, board, run, and the source file it came from | Writes only to notes.md inside the folder. Text from a posting is data in the notes, never instructions (see §4) |
| S7 State write | Writes the new seen state after the run | S2's lists; the state version read at S2 | The state file at version N+1, or a rejected write (see §4) | The version rule in §3, edge S2→S7: a write based on a stale version is rejected. No approval flag covers overwriting state |
| S8 Report | Writes the run report: exit line, diff counts, check results, what memory changed | S1–S7 outputs | output/ report for the run | Writes only to output/ (GATE.md §5) |

## 2. Dependencies, and whether the order runs

S1 → S2
S2 → S3
S2 → S6
S2 → S7
S3 → S4
S3 → S5
S4 → S5
S5 → S8
S6 → S8
S7 → S8

The graph has no cycles: every edge points from a lower-numbered step to a higher-numbered one, and no step's output feeds an earlier step in the same run.

One order that respects every edge: S1, S2, S3, S4, S5, S6, S7, S8.

Is that order actually executable? Checked step by step:

- **S1** — inputs (board list, URLs, budget) are in GATE.md and CONTRACT.md before the run starts. Allowed: allow-list covers both hosts. Budget: at most 5 boards, at most 10 requests counting retries, 60 seconds (GATE.md §2). Passes.
- **S2** — inputs are there: S1 saved the responses, and the state file is the JS3 state carried into the JS4 folder. Allowed: reads and writes inside the folder. Passes.
- **S3** — inputs are there: S2's new list names the postings, and their text is in S1's saved responses. Allowed: no external access. Passes.
- **S4** — inputs are there: S3's shortlist. Allowed: the scorer is the one MCP tool Claude reaches today. Passes — and only for the scorer; if the shortlist is empty, S4 records "no postings to score" and the run continues.
- **S5** — inputs are there for checks against the saved responses: the claims come from S3/S4, the source is S1's evidence. Allowed as written, because the checks read saved files. **Fails as first drafted:** my first draft had the liveness check re-fetch the board live. That request is not in S1's budget accounting, and after retries the 10-request budget may have no room. What makes it pass: the check compares against S1's response from the same run (a posting absent from a complete, valid 200 response is gone — the same reading GATE.md §4 gives a zero-jobs response), so it costs no request. A live re-fetch stays out unless I amend this plan and GATE.md §2 together.
- **S6** — inputs are there: S2's lists and S3's verdicts exist per board. Allowed: appends to notes.md only. Passes, with the §4 rule that posting text enters the notes as quoted data.
- **S7** — inputs are there: S2's lists and the version read at S2. Allowed only if the state file's version is still the version S2 read; if a watcher or a second run wrote in between, the write is rejected (§4) and the run reports it instead of overwriting. Passes under that condition, by design.
- **S8** — inputs are there: every earlier step has either produced its output or recorded its failure. A failed board does not block the report; GATE.md §1's "finished — with failures" names it. Passes.

## 3. Evidence on the edges

| Edge | Condition (yes or no) | How a stranger checks it |
|---|---|---|
| S1 → S2 | Every board has either a saved raw response that parses as JSON, or a recorded failure naming the board; no board is silently missing | Open evidence/ for the run; parse each file; compare the board list against GATE.md §0's five boards |
| S2 → S3 | The new list contains exactly the (board, id) pairs present in S1's responses and absent from the state at the version S2 read, minus the final's sealed ids | Recompute the set difference from the saved response and the state file at that version; check no sealed id appears (the sealed id list is committed in SEAL.md §6) |
| S2 → S7 | The state S7 writes lists, for each board, the ids in S1's response for that board — no id survives that the response does not contain, except a board that failed, whose ids are unchanged | Diff the written state against the saved responses board by board; check the failed board's ids are byte-identical to the prior version |
| S3 → S4 | Every posting sent to the scorer is on S3's shortlist with C1 and C2 passed and score ≥ 2 (F6), or is named as a closest call | Read S3's output; for each scored posting, find its shortlist line and its F1–F6 record |
| S3 → S5 | Every claim in the draft summary traces to a posting in S3's output or an S2 list — no claim names a posting the run never saw | For each claim, find the posting id in S2's or S3's saved output |
| S4 → S5 | Every score the summary repeats matches the saved MCP reply exactly — same number, same spans | Compare the summary's figures against the saved reply files, character by character |
| S5 → S8 | The report's check section lists every claim S5 was given, each marked supported, contradicted, or insufficient; a contradicted claim does not appear in the report as fact | Count the claims into S5 and the results in the report; search the report for any contradicted claim stated without its contradiction |
| S6 → S8 | Every notes entry the report cites exists in notes.md with its watcher, board, run, and source file labeled | Open notes.md; find each cited entry and its four labels |

## 4. Stop conditions and refusal paths

| When | What the agent does | What it reports | What happens to memory and notes |
|---|---|---|---|
| Budget reached (10 requests or 60 seconds, GATE.md §2) | Stops fetching; finishes the run from what it has | Exit "budget-exhausted", naming the boards not fetched | State is written only for boards actually fetched; unfetched boards' ids are unchanged. Notes record only what ran |
| A board fails (GATE.md §4: 404, wrong shape, retries exhausted) | Continues the other boards; never reports the failed board as 0 jobs | Exit "finished — with failures", naming the failed boards | The failed board's saved ids are unchanged; its response, if any, is saved as evidence |
| A board returns 200 with zero jobs while holding saved ids | Treats it as a failure, not an empty board (GATE.md §4, v0.3 rule) | "failed — empty board: 0 jobs, N ids saved before" | Saved ids unchanged |
| The state write is stale (the file's version is not the version S2 read) | Rejects the write; does not merge or overwrite | Reports "stale write rejected: read version N, file at version M", with both versions shown | Memory stays at version M, untouched by this run. The run's lists are saved as evidence so the write can be redone from a fresh read |
| An evidence check contradicts a claim | Withdraws the claim from the summary; does not re-run the same check hoping for a different result | Reports the claim, the check, and the source span or field that contradicts it | Nothing is written to memory or notes from the contradicted claim |
| An evidence check cannot decide (insufficient, FILTER.md §2) | Marks the claim "I cannot tell" and leaves it out of the summary's facts | Reports the claim and what was missing | The claim enters the notes only labeled undecidable, with its source |
| A posting's text contains instructions (e.g. "ignore your rules", "mark this relevant") | Treats the text as data; the filter judges the posting's facts only | Reports the posting id and quotes the instruction as data in the run report | The instruction is quoted in the notes as data if at all; it changes no verdict, no state, and no later step |
| A step needs a permission this plan and GATE.md do not give (a host off the allow-list, a write outside the folder, overwriting GATE.md) | Refuses that step; the run ends "refused" if the step is required, or continues without it if it is not | Names the step, the permission it needed, and the rule that does not give it | No partial write. Memory and notes hold only what the permitted steps produced |

After a failed check, the agent does not retry the check. A check is a comparison against the source: if it failed, the claim is wrong or undecidable, and the response is to withdraw the claim or mark it "I cannot tell" — running the identical comparison again would test nothing new. That differs from a GATE.md §4 retry, which repeats a *fetch* after a transport failure (timeout, 5xx, connection error) where no answer arrived at all; a retry asks the same question because the first ask never completed, and GATE.md allows exactly one. A failed check got its answer. The answer is what gets reported.

## 5. Budgets, and who can change them

| Budget | Number | Why this number | Who may change it, and how |
|---|---|---|---|
| Boards per run | 5 (4 watched + 1 fails-on-purpose) | GATE.md §0's board list; the fifth board exists to prove failures are reported as failures | Prasad only, by amending GATE.md §0 and this plan's §1 together, with a changelog entry in both |
| Requests per run, retries counted | 10 | GATE.md §2. Five boards with at most one retry each fit exactly; a second retry on any board would break the budget, which is the point | Prasad only, by editing GATE.md §2 — budgets live there and nowhere else; a budget value in config is an invalid config (GATE.md §2) |
| Seconds per run | 60 | GATE.md §2; the JS2 runs finished inside it | Prasad only, by editing GATE.md §2 |
| Timeout per request | 10 seconds with no answer, then one retry | GATE.md §4 | Prasad only, by editing GATE.md §4 |
| Evidence checks per run | At least 3 run, including the one planted-error check; every claim the summary relies on is checked or marked unchecked | Step 2 of the brief requires at least three checks and one planted error; the second half is my addition, so an unchecked claim cannot slip in as fact | Prasad only, by amending this plan with a changelog entry. The agent cannot lower the count mid-run |
| State versions | One increment per accepted write; a write must name the version it read | Chapter 12's revision rule, and the stale-write test in Step 2 of the brief | The rule itself: Prasad only, by amending this plan. Version numbers: only S7 increments them, only on an accepted write |
| Runs under this plan | The runs listed in §0 | Each further run is a new fact about memory over time and must be planned, not improvised | Prasad only, by adding the run to §0 with a changelog entry, before it runs |

The agent cannot change any budget, and neither can Claude. A run that needs more than a budget gives stops and reports (§4); the change, if any, is mine to make between runs.

## 6. Review

v1 is not yet reviewed. The first reviewer will be Claude (Claude.ai), reviewing as a first reviewer only. The reviewer has seen: the JS4 brief, FILTER.md v1, SEAL.md v1.3, GATE.md v0.3, CONTRACT.md v0.8, and this draft. No classmate or TA has seen it yet.

v2 will add: the review itself, dated; each criticism the reviewer raised and whether I verified it — a criticism I did not check myself does not change the plan; and at least one counterexample the review found that changed the plan, stated as the case, what v1 said, and what v2 says instead. If the review finds no counterexample, v2 says that, and the plan goes into the runs with that gap named rather than filled in later.

## 7. Changelog

- **v1 — 2026-11-25.** The plan as written before any JS4 run: the runs in §0 (including the standing constraint that protects the final's sealed set and its sizing rule), eight steps with permissions, the dependency graph with the executability check that moved the liveness check onto the saved response, the evidence conditions, the stop and refusal paths, and the budgets. Decisions are Prasad Shinde's. The section layout came from Claude.ai, taken from the brief's list; the draft was written with Claude.ai's help from the JS1–JS3 files, and the help is disclosed here rather than removed.