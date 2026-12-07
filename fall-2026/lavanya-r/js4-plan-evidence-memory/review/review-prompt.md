You are reviewing a student's plan for a job-search agent before it runs. Be a hard, specific reviewer. You have only the plan below; you cannot see the code.

The assignment requires the plan to contain: the steps with each step's inputs, outputs and permissions; dependencies as a graph with no cycles, and an honest answer to "is this order actually executable?" (acyclic is not the same as runnable); evidence on every edge, as a condition a stranger could test ("looks good" is not a condition); stop conditions and refusal paths, where a failed check is not an identical retry; budgets and who can change them.

Your review must:
1. List the plan's real weaknesses, most serious first. For each, quote the sentence or table row you mean, say what is wrong, and say what would fix it.
2. Give at least one COUNTEREXAMPLE: a concrete scenario (specific data or a specific sequence of events) in which following this plan exactly produces a wrong result, a wrong memory state, or a claim that passes its check while being false.
3. Say which edge conditions a stranger could NOT actually test as written.
Do not praise. Do not rewrite the whole plan. Plain Markdown.

----- PLAN.md (v0) -----
# PLAN — Job-Search Agent 4 (v0, before any JS4 run)

**Author:** Lavanya R. **Draft written:** 2026-12-06, about 16:10 ET. Nothing in JS4 had run when this version was committed; the git commit of this file is the timestamp.

**Provenance.**
- Claude Code (Opus 5.5) drafted this plan from my JS2 GATE.md and my JS3 code.
- I chose the second worker: the Claude judge alongside the rule filter.
- A reviewer reads v0. I check each criticism myself and record my decision in §9.
- Changes made after the review are logged in §10. v0 stays in git history, so nothing is edited to look as if I knew it from the start.

**What I started from:** my own JS3 folder (`../js3-filter-tool-score`, commit `f06442e`). I copied its code, tests, FILTER.md v1.1, persona and its **real live collection of 2026-11-24 22:04:32 UTC** unchanged (`4484358`). Its board endpoints came from the instructor's Lectern `sources.json` (JS2). I did not use the Reallocation Engine.

**Persona:** Priya Nair (fictional). The agent never applies, emails, messages or logs in.

---

## 1. The two days

| Day | What | Label |
|---|---|---|
| Day 1 | My JS3 live collection of 2026-11-24, **replayed** through the JS2 fetch step from its saved raw responses (`runs/2026-11-24T220432Z-live/raw/`, hashes in `CORPUS.sha256`) | **SEEDED** (replay of a real saved response; no network) |
| Day 2 | A live fetch of the same 6 boards on 2026-12-06 | **LIVE** |

The 12 days between them are real. Any posting that is in day 1 and not in day 2 really disappeared from the board's public listing in that time. It is not planted.

## 2. Steps

Each step lists its inputs, outputs and permissions. Permissions are enforced in `agent/policy.py` (code), not in a prompt.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | **Gate** | PLAN.md, `config/budgets.json`, `config/budgets-js4.json`, `git status` | go / refuse | read the folder; run `git` read-only |
| S1 | **Fetch** (live) or **replay** (seeded) the 6 boards | `config/boards.json`, budgets | `runs/<stamp>-<kind>/raw/*.gz`, `trace.jsonl`, `report.json` | GET only, https only, 3 hosts (§6); write `runs/` only |
| S2 | **Parse and recount** | S1's raw files and trace | the day's postings, per board | read `runs/` |
| S3 | **Memory update** (versioned, compare-and-swap) | S2 postings, per-board fetch status, `memory/seen.json` at version N | `memory/seen.json` at N+1, `memory/versions/vN+1.json`, `memory/diffs/vN-to-vN+1.json` | write `memory/` only; a write must name its base version |
| S4 | **Worker A: rule filter** (FILTER.md v1.1, unchanged) on day 2's **new** postings | S3 diff (new keys), S2 postings | notes from worker A → `memory/notes.json` | read; write `memory/notes.json` through compare-and-swap |
| S5 | **Worker B: Claude judge** (JS3 prompt `score-v2.md`, unchanged) on a sample of the same new postings | S3 new keys, S2 postings, a committed seed | raw replies `out/judge/*.json`; notes from worker B → `memory/notes.json` | run `claude -p` with tools off, from an empty temp folder outside the repo; write `out/`, `memory/notes.json` |
| S6 | **Claims** (the generator): Claude reads each shortlisted posting and states location/remote, sponsorship wording, pay | postings that A kept **and** B said `yes` to | `out/claims/*.json` (raw replies), `out/summary.md` | as S5 |
| S7 | **Checks** (§4): lookups against the source, not re-readings | S6 claims, S2 postings and raw files, S1 trace, S3 versions | `out/checks.json`, `out/checks.md` | read; up to 10 extra GETs to per-posting URLs (§6) |
| S8 | **Report** | everything above | `out/report.md`: what is checked, withdrawn and unknown | write `out/` |

The S5 sample is every new posting that worker A kept, plus up to 10 new postings A rejected. Those rejects are drawn with a seed committed before S5 runs. Without them, B would only ever see A's yeses and could never disagree in the other direction.

## 3. Dependencies

```mermaid
graph LR
  S0[S0 gate] --> S1[S1 fetch / replay]
  S1 --> S2[S2 parse + recount]
  S2 --> S3[S3 memory CAS write]
  S3 --> S4[S4 worker A: rule]
  S3 --> S5[S5 worker B: Claude]
  S4 --> S5
  S4 --> S6[S6 claims]
  S5 --> S6
  S2 --> S7[S7 checks]
  S3 --> S7
  S6 --> S7
  S7 --> S8[S8 report]
```

**Acyclic:** yes. No step reads an output of a later step. In particular, the checks (S7) never feed back into the claims (S6). A failed check withdraws a claim; it does not ask the generator again.

**Executable? Acyclic is not the same as runnable.** These are the conditions the order needs on the day:
1. **Day 1 must run before day 2.** S3 for day 2 needs memory v1 to exist. Run day 2 first and S3 will treat it as the baseline, so nothing will be "new" and nothing "gone". The gate refuses a live run when `memory/seen.json` doesn't exist.
2. **S1 needs the network, and S5 and S6 need a logged-in Claude Code CLI.** Neither is checked by the DAG. S0 checks `claude --version` before a run that includes S5 and S6. If the CLI is missing, the run stops after S4 and says so. It does not skip S5 silently.
3. **S4 and S5 both write `memory/notes.json`.** The graph says S5 comes after S4. But if they ever run at the same time, or B works from a copy of the notes read before A wrote, that is the shared-memory hazard in §7. Compare-and-swap on the notes version is what makes this order safe; the arrow alone does not.
4. **Ashby has no public per-posting endpoint,** so S7's direct liveness lookup (C1b) cannot run for OpenAI or Notion postings. For those, liveness rests on board-listing membership alone, and the report says so.

## 4. Evidence on the edges

Each condition is something a stranger can test from the files. If a condition fails, the next step does not run (§5).

| Edge | What must be handed over | Test a stranger can run |
|---|---|---|
| S0 → S1 | budgets equal this plan's §8 table; PLAN.md is committed with no uncommitted changes | `config/budgets*.json` values equal §8; `git status --porcelain PLAN.md` prints nothing |
| S1 → S2 | one `request` event per board in `trace.jsonl`, each with an outcome, plus an HTTP 200 raw file for each `ok` board | the sha256 of every raw file equals the `sha256` in its trace event, and the count of `ok` boards equals the report's `boards_counted` |
| S2 → S3 | postings per board | for every `ok` board, the parsed count equals the trace's `jobs` for that board; posting keys are unique |
| S3 → S4/S5/S7 | memory version N+1 and the diff | `version == base_version + 1`; `live_before − gone + new == live_after` per board; every `new` key is in today's raw file; every `gone` key is absent from today's raw file **and** its board's status today is `ok` |
| S4 → S5 | A's notes for every new posting | the number of A's notes equals the number of new keys; each note carries `filter_version: "1.1"` |
| S5 → S6 | B's verdicts | each verdict is one of `yes`/`no`/`cannot_tell` and parses as JSON, else it is `INVALID`; a non-empty quote is found verbatim in the posting (JS3 `evidence.norm`) |
| S6 → S7 | claims, each with a quote | every claim names its posting key and field; the raw reply is saved with its start time |
| S7 → S8 | one verdict per claim: `checked` / `withdrawn` / `unchecked (why)` | every claim from S6 appears exactly once in `out/checks.json` |

## 5. Stop conditions and refusal paths

| When | What the agent does | What it reports |
|---|---|---|
| S0: budgets differ from §8, PLAN.md uncommitted, a live run with no memory v1, or no Claude CLI for S5/S6 | **refuses to start** (exit `error`) | which condition failed |
| S1: a board fails (404, timeout after its one retry, bad body, empty) | continues with the other boards (JS2 GATE §4) | the board is `incomplete`. **Its postings are not marked gone;** they become `unknown since <stamp>` |
| S1/S2 edge check fails (hash or count mismatch) | **stops before S3**; memory is not written | the mismatch, with both numbers |
| S3: stale write, i.e. the base version is not the current version, **or** the observation is older than the board's last observation | **rejects the write**. The writer may re-read the current version, recompute its diff against it, and try once more. That is a different write, not an identical retry. A second conflict stops the run. | both versions and both observation times |
| S5/S6: Claude's reply is not the contract's JSON, or its quote is not in the posting | records `INVALID`; **no retry with the same prompt** | the raw reply file |
| S7: a check fails | **withdraws the claim** from the summary; the summary is never marked "checked" while any claim is withdrawn | the claim, the check, and both values |
| Posting text that looks like an instruction | stored as a quoted string field; never placed in an instruction position, never executed (§7) | — |
| Any budget runs out | stops; lists what was not done | which budget |
| Apply, email, message, log in | no code exists for these; the policy refuses any other action | — |

## 6. Permissions

The hosts are JS2's allow-list, unchanged: `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`. GET and https only.

**Per-posting liveness lookups (S7, C1b)** use the same two hosts and are counted in their own budget:
- Greenhouse: `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>`
- Lever: `https://api.lever.co/v0/postings/<board>/<id>`

**Writes** go only to `runs/`, `memory/` and `out/`. **Claude** gets the posting text and the persona summary JS3 already used; no contact details and no real résumé.

## 7. Memory, notes, provenance

**`memory/seen.json`** holds `{version, updated_at, boards: {<ats/board>: {last_observed_at, last_status}}, postings: {<key>: {...}}}`. Each posting records:
- `status`: `live`, `gone` or `unknown`;
- `first_seen` and `last_seen`, each `{run, kind, observed_at, raw_sha256}`;
- `gone_since` (when gone).

So every remembered fact says which run and which raw file it came from, and whether that run was **live** or **seeded**.

**`memory/notes.json`** holds `{version, notes: [...]}`. Each note is `{key, worker, verdict, reason, quote, source}`:
- `quote` and `reason` are strings that may contain posting text. They are data.
- Nothing ever reads a note's text back as an instruction. Worker B's prompt is built from the posting itself, never from the notes. The report shows quotes inside code spans.
- A note can only add or replace that worker's own note for its own posting key. The schema has no field that changes posting status.

**Revision rule (both files):** a write carries `base_version`. If `base_version != version`, the write is rejected (`StaleWrite`). A memory write also carries `observed_at`; if it is older than the board's `last_observed_at`, it is rejected even with the right version. Every accepted version is kept in `memory/versions/`.

**Two workers, one notes file: are they independent?** They are different mechanisms: a keyword rule I wrote, and Claude reading under a prompt. But they read **the same posting text**, so they share its errors. JS3 found that the Databricks footer gives every Databricks posting "agents" and "Unity Catalog", which pushes the rule toward keep and may push Claude the same way. And B's sample is chosen using A's output. I will report their agreement, not call it two independent opinions.

**Premortem:** to be written by me in my own words and committed **before** I trigger it (see `PREMORTEM.md`).

## 8. Budgets, and who may change them

| Budget | Per run | Where |
|---|---|---|
| Boards | 10 | `config/budgets.json` (JS2 GATE.md, unchanged) |
| Board requests, including retries | 20 | same |
| Seconds, wall clock for the fetch | 120 | same |
| Per-posting liveness GETs (S7) | **10** | `config/budgets-js4.json` |
| Claude calls (S5 + S6 together) | **40** | `config/budgets-js4.json` |
| Claude calls per posting | 1 per step, no retries | code |

**Who may change a budget:** only me, by a dated edit to this table with a reason. A test fails if `config/budgets-js4.json` and this table disagree. No command-line flag raises a budget.

## 9. Review

*(to be filled: reviewer, date, criticisms verbatim, and my decision on each)*

## 10. Changes after review

*(to be filled)*
