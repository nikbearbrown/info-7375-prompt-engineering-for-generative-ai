# PLAN.md — Job-Search Agent 4 (gate: written and reviewed before any run)

Arundhati K · persona Rohan Desai (fictional) · started from my JS3 agent (`../js3-filter-tool-score/`)

> **Authorship note:** The decisions, judgments, and predictions in this section are mine. I used ChatGPT to help organize and revise some of the wording. See `SOURCES.md` for the AI assistance disclosure.

> Status: complete; committed at `e399cdc9` before any run (runs followed in `dc6429bd`). Sections marked as mine were written by me
> (see the authorship note above). The step list in section 1 was proposed by Claude (2026-11-26) as a starting structure; I accept,
> change or reject it below.

## 1. Steps (Claude-proposed structure — I edit this)

| # | step | inputs | outputs | permissions |
|---|---|---|---|---|
| S0 | initialise memory (pre-run setup) | `state/state.json` if it exists | `state/state.json` at version 0 if it did not exist (also `state/versions/v0.json`); an existing file is never reset | write `state/` only; no network |
| S1 | collect | allow-listed board URLs (Stripe, Figma = Greenhouse; Notion = Ashby) | `data/raw/<date>/*.json.gz` + per-board status | network GET to 2 hosts only; write `data/raw/` |
| S2 | normalise | raw files from S1 (or a saved earlier day, labelled SEEDED) | `postings.json` (id, title, location, body, url, pay text) | read/write local files only |
| S3 | claim | postings from S2 | `claims.json`: per posting — live, new, location/remote, work-auth/sponsorship text, pay | local only; no network |
| S4 | check | claims (S3) + raw source (S1) + the memory version **read** before S4 (no write) | `checks.json`: each claim → pass / fail / unknown, with the check that decided it (C-QUOTE, C-PAY, C-REMOTE); `memory-read.json` | read-only; no network in a `day` run. C-LIVE (one GET per posting, budgeted) runs separately as `live-check` |
| S5 | summarise | checks (S4) | `summary.md` — every number must equal the trace (C-SUMMARY) | local only |
| S6 | memory write | checks (S4) + the version read before S4 | ONE compare-and-set write → `state.json` v(n+1) + `versions/v(n+1).json`; or a rejected stale write (logged to `rejections.jsonl`, latest version re-read and reported, nothing written, run stops) | write `state/` only. Second writer of `state.json`: C-LIVE (`live-check`), same compare-and-set rule |
| S7 | two watchers (W-GH: Stripe + Figma; W-ASHBY: Notion) | the committed memory version from S6 + today's postings | lines appended to `notes.jsonl`, each naming the watcher and the memory version read; posting text stored as data only | append-only to notes; never writes `state.json` |

*Rows S4, S6, S7 updated by Claude on 2026-11-26 (before any run) to match the code after the restructure she
agreed to; the original rows said S4 read memory "from S6" and that the watchers write memory.*

The agent never applies, emails, messages, or logs in.

## 2. Dependencies (graph, no cycles) and "is this order executable?"

*My words, typed 2026-11-26 (revised the same day, before any run).*

The execution order is S1 → S2 → S3 → S4, followed by S5 and S6. S7 runs after S6. S4 also depends directly on S1 because it needs the original raw source data to verify the claims generated in S3.

Before the first run, the agent initializes an empty memory file at version 0 if one does not exist. This gives S4 a valid starting point instead of trying to read a file that has not been created.

Even though the dependency graph has no cycles, it does not automatically mean the agent can run successfully. A board request could fail, a raw response could be invalid, or a required file could be missing. In those cases, the next step may not have the inputs it needs. If one board fails, the agent should continue processing successful boards and report the failed board separately. It should not treat a failed board as having zero postings or mark its previously seen postings as gone.

*Clarification, typed into chat by me, 2026-11-26 (before any run):*

* Before S4, read the existing memory version.
* S4 uses that existing version to determine whether postings were previously seen.
* After S4, S6 writes the updated state using compare-and-set.
* S7 runs after the memory update.

The distinction is between reading existing memory and writing updated memory.

S0 (initialise memory, §1) is a pre-run setup step: S0 → S1. *(This line added by Claude at my request.)*

## 3. Evidence on each edge (a condition a stranger could test)

*Typed into chat by me, 2026-11-26 (revised the same day, before any run).*

| edge | condition a stranger could test |
|---|---|
| S1 → S2 | Every raw response being processed has a board identifier, retrieval status and valid JSON structure. |
| S2 → S3 | Every normalised posting has a non-empty ID, title, source board and URL. |
| S3 → S4 | Every generated claim references an existing posting ID in postings.json. |
| S1 → S4 | Every claim being checked can be traced back to its original raw source response. |
| S4 → S5 | Every claim included in summary.md has a corresponding verification result in checks.json. |
| S4 → S6 | Every memory update has a corresponding check result. Unknown or failed checks cannot be treated as confirmed live or gone. |
| S6 → S7 | Both watchers record the memory version they read, and each notes entry identifies which watcher produced it. |

## 4. Stop conditions and refusal paths

### My rules (typed by me in chat, 2026-11-26, copied here unedited)

1. First run: If the memory file doesn't exist, the agent should initialize it with version 0 and an empty list of previously seen postings. It shouldn't treat missing memory as an error.
2. Partial failure: If two boards succeed and one fails, I think the agent should continue processing the successful boards and report the failed board separately. It should not treat the failed board as having zero postings or update memory with incomplete information from that board.
3. Stale write: If another watcher updates the memory version before my write, the agent should reject the stale write instead of overwriting the newer data. It should report the version conflict and require a fresh read before attempting another write.

### Stop and refusal rules (typed by me in chat, 2026-11-26, before any run)

For §4, I want the agent to continue processing successful boards if another board fails, and report the failed board separately. If a response has invalid JSON or required information is missing, it should reject that response and report the reason instead of retrying the same request.

If a liveness check cannot confirm whether a posting is still available, it should mark it as unknown rather than assuming it is gone. If the network request budget is exhausted, it should stop making further requests and report which postings are still unchecked.

For a stale memory write, it should reject the write, reread the latest version and report the conflict rather than automatically overwriting newer data. Missing source evidence should result in an unknown claim, not an invented answer.

### Rule added 2026-11-30 after the review (R1, R2; see §7 and §8) — my words, typed in chat

After a board failure, the next successful run must use the last successful snapshot for comparison. Previously known postings should not be marked as new, and the failed run should not generate removal claims.

## 5. Budgets and who can change them

*My words, pasted into chat 2026-11-30, copied here unedited (before any run).*

The agent will operate within the following fixed budgets for each run:

* Network requests: Maximum 60 requests per run.
* Liveness checks: Maximum 50 checks per run.
* Board retries: 0 retries per board. If a board fails, the agent will continue processing successful boards and report the failure.
* Claude/model calls: 0. The agent will not make external AI model calls.
* Stale-write retries: 0 automatic retries. A stale write must be rejected, followed by a fresh read before attempting another write.

I control all budget values and can change them before starting a run. The agent must enforce these limits and cannot increase or modify its own budgets while running. Any budget changes must be documented before the next run.

### Rule added 2026-11-30 after review R4 (see §6, §8) — my words, typed in chat

Any change to the run budgets must be documented in PLAN.md before the next run. I will record the date, the previous and new limits, and the reason for the change. The agent cannot change its own budgets.

| date | budget | previous | new | reason |
|---|---|---|---|---|

## 6. Review

*My words, typed in chat 2026-11-30 (before any run in this folder).*

Claude reviewed the plan and implementation on November 30, 2026. The review identified four concerns.

The review was not fully independent because Claude also helped write the code. This means it may have shared some of the same assumptions as the implementation. However, it identified specific failure cases, and I ran the two reproduction commands myself to check the behavior.

**R1 — Failed board incorrectly counted as removed**

I accept this criticism. In the earlier version, a failed Notion board could be treated as if its postings had been removed. I ran the supplied R1 command on November 30. My output showed `kept 914, added 0, removed 0, changed 0`, with Notion listed as `INCOMPLETE` and excluded from the count. This confirms that the current version does not count the failed board's postings as removed in this test.

**R2 — Previously known postings incorrectly labelled as new**

I accept this criticism as well. After a board failure, postings that were already known could incorrectly be labelled as new on the next successful run. I ran the R2 command myself. The output showed a `GAP` message and classified 155 postings as `returning after an unverified gap`, with no `True` new claims. This confirms the corrected behavior in my test.

**R3 — Limited liveness-check coverage**

I accept this limitation. A maximum of 50 liveness checks does not cover the full remembered posting set. The review estimated that this represents about 4% of the memory. This means the agent cannot assume that all remembered postings have been checked for continued availability. The results should be understood as a limited sample rather than complete verification.

My R2 run also showed 98 failed checks on November 10, compared with zero on November 9 when Notion had failed and only the other boards ran. This is something I need to investigate during the real runs rather than assume the failures are harmless.

**R4 — Budget changes are not documented clearly**

I accept this criticism. The plan should state where budget changes are recorded. I will add a rule to §5 that any change to request, liveness-check, retry, or model-call budgets must first be documented in PLAN.md, with the reason and date, before another run is started.

Overall, I accept the four concerns raised by the review. R1 and R2 are addressed in the current implementation and were checked by me using the supplied commands. R3 is a remaining limitation to monitor, and R4 requires an explicit documentation rule in the plan.

My command outputs: `evidence/review/02-my-checks.md`. The review itself: `evidence/review/01-claude-first-review.md`.

## 7. Counterexample from review that changed the plan

*My words, typed in chat 2026-11-30 (before any run; replaces my first draft of this section).*

The review identified a problem that could happen when a board fails for one run and becomes available again on the next run.

For example, if Notion fails on one day, the agent should not treat its previously remembered postings as removed. When Notion becomes available again, those postings should not be labelled as new. They should be identified as returning after an unverified gap.

This changed my plan because I needed a more specific rule for comparing snapshots after a board failure. I added that the next successful run must compare against the last successful snapshot for that board. Postings already known before the failure must not be marked as new, and the failed run must not generate removal claims.

*Pointers (added by Claude):* the rule is at the end of §4 ("Rule added 2026-11-30 after the review"). The review
case is `evidence/review/01-claude-first-review.md` R1 (diff: 174 removed) and R2 (155 claimed new). My own check
after the fix is in `evidence/review/02-my-checks.md`. The change is logged in §8.

## 8. Reopened decisions (log — never edit earlier sections to look as if I knew)

| date | finding | which earlier decision it reopened | what changed | commit |
|---|---|---|---|---|
| 2026-11-30 | Review R2: Notion failed on run A → on run B all 155 Notion postings were claimed `new` (scratch copy). R1: diff showed the failed board as 174 removed. | §4 rule 2 covered only the day a board fails, not the next run or the diff | Added the §4 rule above; code to compare against each board's last successful snapshot, `new` → "returning after an unverified gap", diff marks a failed board incomplete | tests `04` failing → code + tests `05` in `e2f746b3` |
| 2026-11-30 | Review R4: §5 said budget changes are documented but not where | §5 change authority | Rule added under §5 (my wording): changes go in PLAN.md with date, previous and new limits, and reason, before the next run | `e399cdc9` |
| 2026-11-30 (after the runs) | I disclosed ChatGPT help in SOURCES.md | provenance labels only, no plan decision | Authorship note added at the top; status line updated. No rule, edge, budget or step changed | `e98e73b9` |
| 2026-11-30 (after the runs) | Audit: 1,031 of 1,081 work_auth claims were 'silent' and no check tested them (C-QUOTE has no quote → unknown) | S4's list of checks (§1) | Added check C-SILENT to S4, tests first (log 06 → 07, `120d934d`). Running it on real data (run 11a) showed 'sponsor'/'Visa' business senses, so tests first again (log 08 → 09): sense-aware C-SILENT plus C-MENTIONS for 'mentions' claims | `120d934d`, then the C-MENTIONS commit |

---
_Claude note 2026-11-26 (not part of the plan): code for S1–S7 exists in `jsagent4/`, tests only, no run. The
budgets and stop rules coded so far are Claude defaults in `config/budgets.json` and `run.py` (stop before writing
memory if any board fails; no retries); change them here and I will make the code match._
_Claude note 2026-11-26, after her rules in §4: rule 1 and rule 3 already match the code (`memory.empty()`,
`memory.write` raises StaleWrite and `--on-stale reread`). Rule 2 does NOT: `run.py` currently stops and writes no
memory when any board fails. Code to be changed to her rule, test first, after the plan is complete._
