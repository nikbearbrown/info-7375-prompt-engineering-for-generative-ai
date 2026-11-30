# PLAN.md — Job-Search Agent 4 (gate: written and reviewed before any run)

Arundhati K · persona Rohan Desai (fictional) · started from my JS3 agent (`../js3-filter-tool-score/`)

> Status: DRAFT. Nothing in this folder has been run yet. Sections marked [ARUNDHATI] (bold) are mine to write in my
> own words. The step list in section 1 was proposed by Claude (2026-11-26) as a starting structure; I accept,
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

## 5. Budgets and who can change them

*My words, pasted into chat 2026-11-30, copied here unedited (before any run).*

The agent will operate within the following fixed budgets for each run:

* Network requests: Maximum 60 requests per run.
* Liveness checks: Maximum 50 checks per run.
* Board retries: 0 retries per board. If a board fails, the agent will continue processing successful boards and report the failure.
* Claude/model calls: 0. The agent will not make external AI model calls.
* Stale-write retries: 0 automatic retries. A stale write must be rejected, followed by a fresh read before attempting another write.

I control all budget values and can change them before starting a run. The agent must enforce these limits and cannot increase or modify its own budgets while running. Any budget changes must be documented before the next run.

## 6. Review

**[ARUNDHATI]** Who reviewed it (classmate / TA / Claude as first reviewer), on what date, what they criticised,
and which criticisms I checked myself and how.

## 7. Counterexample from review that changed the plan

**[ARUNDHATI]** One concrete case the review found, and the line in this plan it changed.

## 8. Reopened decisions (log — never edit earlier sections to look as if I knew)

| date | finding | which earlier decision it reopened | what changed | commit |
|---|---|---|---|---|

---
_Claude note 2026-11-26 (not part of the plan): code for S1–S7 exists in `jsagent4/`, tests only, no run. The
budgets and stop rules coded so far are Claude defaults in `config/budgets.json` and `run.py` (stop before writing
memory if any board fails; no retries); change them here and I will make the code match._
_Claude note 2026-11-26, after her rules in §4: rule 1 and rule 3 already match the code (`memory.empty()`,
`memory.write` raises StaleWrite and `--on-stale reread`). Rule 2 does NOT: `run.py` currently stops and writes no
memory when any board fails. Code to be changed to her rule, test first, after the plan is complete._
