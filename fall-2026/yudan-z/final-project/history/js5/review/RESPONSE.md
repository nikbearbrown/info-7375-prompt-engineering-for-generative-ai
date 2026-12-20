# Response to the review of PLAN v1

## The review

**Who reviewed it.** A separate Claude Code session (model `claude-opus-5-5`), run on **2026-12-05 at 17:58 EST** with no tools (`--tools ""`) and given only PLAN.md v1 on stdin. It took one turn and 97 seconds, and reported a cost of $0.235.

**Files.**
- Its full answer: `review-claude-2026-12-05.md`, unedited.
- The raw JSON result: `review-raw.json`.
- PLAN v1 as reviewed: commit `92c6495`.

**Command:**

```
cat PLAN.md | claude -p "<review prompt below>" --tools "" --output-format json
```

**Prompt:** *You are reviewing a plan for a student's job-search agent (course assignment). The plan is on stdin. Review it as a skeptical first reviewer. Find concrete problems, especially: (1) a counterexample …; (2) dependencies that are acyclic but not actually executable; (3) edge conditions that a stranger could not test; (4) stop or refusal paths that are missing or would cause an identical retry; (5) checks that do not really fail differently from the thing that produced the claim. … Do not invent facts about the job boards' APIs: if a finding depends on an API behaviour you are unsure of, say so.*

## What I checked myself before deciding

The reviewer was a model, so its claims about my data are not evidence. I checked the three that could be checked against files I have:

| Finding | What the reviewer said | What I found | How |
|---|---|---|---|
| 12 | it is unknown whether JS2 saved the HTTP status or a fetch-time hash | **Partly right.** JS2's trace records the status (`http-200`) and the byte count for each fetch, but **no SHA-256** | read `js2-loop-tools-diff/runs/live/trace-20261110T234346Z.jsonl` |
| 15 | a board might paginate or cap, and the recount might share the parser's key path | Greenhouse returns `meta.total`, and it equals the list length (databricks 920 = 920, pinterest 165 = 165). Lever (304) and Ashby (177) return **no total**, so for them nothing can show a cap | loaded the four 2026-11-10 evidence files |
| 7 | Greenhouse `content` is HTML-entity-encoded, so a verbatim match on raw bytes will fail | **Right.** JS2's `rule.plain()` unescapes twice, then strips tags | read `agent/rule.py` |

## Decisions

These were decided by me on 2026-12-05. Claude proposed a handling for each finding, and I accepted the proposal, with findings 4, 6 and 25 changed as shown.

| # | Finding (short) | Decision | Where in PLAN v2 |
|---|---|---|---|
| **1** | **a failed or empty board turns its remembered postings into "gone" or, next run, "new"** | **accepted. This is the counterexample that changed the plan** (§7) | §1 S4, S8; §4 |
| 2 | a missing memory file looks like a first run | accepted: version 0 only with `--first-run`; otherwise stop | §1 S1 |
| 3 | day-2 "new" means new since 2026-11-10 | accepted: the baseline time is printed beside every count; replayed entries keep the original fetch time | §3 S8 |
| 4 | a reposted job counts as one gone and one new | **modified**: same title and location under a new id is **reported** as `possibly-reposted`, not merged | §1 S4 |
| 5 | "gone" is undefined when the listing and the lookup disagree | accepted: four outcomes | §6 |
| 6 | a verbatim quote check verifies the quote, not the claim | **modified**: renamed "quote exists"; plus an independent negation check that re-derives the label from the quote | §6 |
| 7 | raw text is HTML-escaped | accepted: the normalisation is stated and tested on one fixture per board | §6 |
| 8 | the budget arithmetic ignores retries | accepted: lookups run only from what is left after S2; no lookup retries; if the budget runs out, S8 writes only checked entries | §5 |
| 9 | compare-and-swap on a file is not atomic | accepted: exclusive-create lock file; the version is re-read inside the lock | §3 S5, S8 |
| 10 | merging a stale memory write gives counts no version supports | accepted: a stale **memory** write re-runs S4 on the new base; only the **notes** file merges | §4 |
| 11 | the diagram and the table disagree about S6 | accepted: S6 depends only on S3 | §2 |
| 12 | day 1 cannot satisfy the S2 → S3 edge | accepted, using what JS2 recorded (status, bytes) | §3 |
| 13 | the location check may be the filter run again | accepted: a separately written rule; ambiguous strings → `insufficient` | §6 |
| 14 | S10 recomputes from the same trace S9 wrote | accepted: new/still/gone recomputed from the raw evidence files by a separate id extractor | §1 S10 |
| 15 | pagination or caps | accepted: `meta.total` checked for Greenhouse; "not checkable" stated for Lever and Ashby; ids must be unique | §3 |
| 16 | the set equations cannot fail | accepted: kept as invariants, **not counted as evidence** | §3 |
| 17 | "a few postings" has no rule | accepted: a seeded random draw, with the seed in the trace | §6 |
| 18 | "every number in the summary" is untestable in free text | accepted: the summary comes from a template whose numbers are placeholders bound to trace keys | §1 S9 |
| 19 | prompt injection has no test | accepted: a fixture posting with an instruction, and an expected result. My filter uses **no** LLM; the reviewer did not know that | §4 |
| 20 | the second stale write cannot be triggered | accepted: a test hook bumps the version between read and write | §4 |
| 21 | the 429 retry is identical | accepted: honour `Retry-After`; fixed delays for the others | §4 |
| 22 | the summary and §4 disagree on failed checks | accepted: a failed check withdraws the claim, and the run continues | executive summary, §4 |
| 23 | a stopped run's notes are duplicated by a rerun | accepted: notes are keyed by (run, worker, board) | §1 S5 |
| 24 | no path produces `imported` | accepted: `imported` removed | §3 |
| 25 | "Ashby has no per-posting endpoint" has no source | **modified**: the plan no longer claims it. It says I did not find one and do not use one, so Ramp lookups are **not checked** | §2 |
| 26 | `runs/../config/budget.json` might pass the policy | accepted: a test. JS2's policy compares real paths, and the test will show whether that is enough | §5 |
