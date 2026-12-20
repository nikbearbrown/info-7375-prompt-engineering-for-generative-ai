# PLAN — Job-Search Agent 4 (v1, after review, before any JS4 run)

**Author:** Lavanya R.

**Versions:**
- v0 was committed 2026-12-06 16:00 ET (`9184382`). Its header said "about 16:10"; the commit time is the true one.
- v0 was reviewed (§9). v1 is v0 plus the changes in §10.
- No JS4 run has happened before this version's commit.

**Provenance:**
- Claude Code (Opus 5.5) drafted v0 and v1 from my JS2 GATE.md and JS3 code. I chose the second worker (the Claude judge alongside the rule filter).
- The review is in `review/review-v0.md`, verbatim. I decided on every review point (§9).
- I chose the counterexample in §10. I can show it happened, because it happened to me today (`logs/js4-00-claude-cli-auth.md`).

**What I started from:**
- My JS3 folder (`../js3-filter-tool-score` at `f06442e`), copied unchanged in `4484358`. It includes the **real live collection of 2026-11-24 22:04:32 UTC**.
- JS2's board endpoints came from the instructor's Lectern `sources.json`.

**Persona:** Priya Nair (fictional). The agent never applies, emails, messages or logs in.

---

## 1. The two days

| Day | What | Label | Steps run |
|---|---|---|---|
| Day 1 | My JS3 live collection of 2026-11-24, **replayed** from its saved raw responses through the JS2 fetch code | **SEEDED** (a replay of a real saved response; no network) | S0–S3 only: day 1 is the baseline, so nothing is new |
| Day 2 | A live fetch of the same 6 boards on 2026-12-06 | **LIVE** | S0–S8 |

**`observed_at`:** for the replay this is the original capture time, 2026-11-24T22:04:32Z, not the time of the replay. For the live run it is the run's stamp.

A posting in day 1's listing that is not in day 2's is reported as **"absent from the day-2 listing"**. That is a fact about the listing, not about the job:
- the role may have been reposted under a new id (§4b C2 flags same-title gone/new pairs);
- or the API may have changed shape.

Only a direct per-posting lookup (C1b) can add "the posting URL now answers 404".

## 2. Steps

**The Claude command (S0 probe, S5, S6).** Every call is exactly:

```bash
claude -p --model claude-opus-5-5 --tools "" --strict-mcp-config --disable-slash-commands --no-session-persistence --output-format json
```

- The prompt goes on stdin. The call runs from a new empty temporary folder outside the repo, with the desktop app's `ANTHROPIC_*` variables removed, so my own claude.ai login is used.
- `tests/test_claude_call.py` asserts these flags.
- **Not excluded:** user-level `~/.claude` settings and `~/.claude/CLAUDE.md`. `--bare` would skip them, but `--bare` requires an API key, and I use my NEU login.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | **Gate** | PLAN.md, both budget files, `git` state, `memory/seen.json` | go, or refuse with reasons; `git HEAD` and dirty state go into the run trace | read the folder; `git` read-only; **one real Claude probe call** for runs that include S5/S6 (it counts against the Claude budget) |
| S1 | **Fetch** (live) or **replay** (seeded) the 6 boards | `config/boards.json`, `config/budgets.json` | `runs/<stamp>-<kind>/raw/*.gz`, `trace.jsonl`, `report.json` | GET, https, 3 hosts (§6); write `runs/` |
| S2 | **Parse and recount** | S1 raw files and trace | the day's postings | read `runs/` |
| S3 | **Memory write** (compare-and-swap) | S2 postings, per-board status, `memory/seen.json` at version N | `memory/seen.json` at N+1, `memory/versions/vN+1.json`, `memory/diffs/vN-to-vN+1.json` | write `memory/` |
| S4 | **Worker A: the rule** (FILTER.md v1.1, unchanged) on the **new** postings of a **named diff** (`--diff v1-to-v2`) | that diff file, S2 postings | A's notes → `memory/notes.json` | write `memory/notes.json` (compare-and-swap) |
| S5 | **Worker B: Claude** (JS3 `score-v2.md`, unchanged) on the S5 sample (§2a) | the diff, S2 postings, `config/seed-js4.txt` (committed before S5) | raw replies `out/judge/*.json`; B's notes → `memory/notes.json` | the Claude command; write `out/`, `memory/notes.json` |
| S6 | **Claims** (the generator): Claude states location, remote, sponsorship and pay, each with a quote | postings A kept **and** B said `yes` (§2a order) | `out/claims/*.json` (raw replies) | the Claude command; write `out/` |
| S7 | **Checks** C1–C6 (§4b) | S6 claims, S2 postings, raw files, trace, memory versions | `out/checks.json`, `out/liveness/*` (each response saved with its sha256) | read; up to 10 per-posting GETs (§6) |
| S8 | **Report** | all of the above | `out/summary.md` (the agent's claims as generated), `out/summary-checked.md` (with each claim's check verdict); S6's raw output is never overwritten | write `out/` |

**Rerunning a day.** S4–S8 always take the diff by name. A rerun of the same day reuses that diff and **does not write memory again**. A second live run would produce a new diff with nothing new in it, because everything was already seen. So S4–S8 for day 2 are rerun with `--diff v1-to-v2`, never with "the latest diff".

### 2a. Which postings get Claude calls, and in what order (budget 40)

1. **S0 probe:** 1 call.
2. **S5 sample:**
   - every new posting A kept, ordered by A's score (high first), then by key;
   - plus up to 10 new postings A rejected, drawn with the committed seed.
   - B records the notes version it sampled from (`sampled_from_notes_version`).
3. **S6:** postings in the S5 sample that A kept and B said `yes` to, in the same order.

**Before any Claude call**, the worst case `1 + |kept| + min(10, |rejected|) + |kept|` is computed. If it exceeds 40, `kept` is cut to its first K by the order above, with K chosen so the worst case fits. The postings left out are listed in the report as **"not judged: budget"**. The order is fixed here, so which postings get calls is not decided by file order.

## 3. Dependencies

```mermaid
graph LR
  S0[S0 gate + Claude probe] --> S1[S1 fetch / replay]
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

**Acyclic:** yes. No step reads a later step's output. Checks never feed back into the claims: a failed check withdraws a claim; it never asks the generator again.

**Is the order executable? These are the conditions the graph does not show:**
1. **Day 1 before day 2.** The gate refuses a live run when `memory/seen.json` doesn't exist. It also refuses a **replay** when it does exist. In addition, memory rejects any observation older than a board's last observation (§7), so replaying 11-24 after day 2 is refused twice.
2. **Network and a working Claude login.**
   - `claude --version` and `claude auth status` are **not** evidence of a working login. Both said yes today while no call could succeed (CE1, §10).
   - So the gate makes one real call that must return exactly `PROBE-OK`. If it doesn't, S5 and S6 do not start, and the report says "not judged: Claude unavailable". The day's diff is kept, so S4–S8 can be rerun by name later (§2).
3. **S4 and S5 share `memory/notes.json`.** The arrow S4 → S5 orders them, but only the notes version check makes that order safe (§7 and PREMORTEM.md). B must record the notes version it sampled from; the S5 → S6 edge checks it.
4. **Ashby has no per-posting endpoint.** Its documentation (checked 2026-12-06) lists only the whole-board GET. So C1b cannot run for OpenAI or Notion, and liveness there is listing membership only.

## 4. Evidence on the edges

**Normalization**, used wherever a quote is "found in the posting": JS3 `agent/evidence.norm`.
- Curly quotes and dashes become ASCII, and a no-break space becomes a space.
- Every run of whitespace becomes one space.
- After that, the quote must be a **substring** of `Title: … Location: … <text>`.

"Verbatim" in this plan means exactly that.

| Edge | Condition (a stranger can test it from the files) | On failure |
|---|---|---|
| S0 → S1 | `config/budgets*.json` equal GATE.md §2 and §8 below; `git status --porcelain` is empty for `PLAN.md FILTER.md agent/ config/ score/prompts/`; the probe call returned `PROBE-OK` (runs with S5/S6) | **halt**: refuse to start |
| S1 → S2 | **Seeded:** every replayed raw file's sha256 equals its line in the committed `CORPUS.sha256`. **Live:** every `ok` board has a `request` event whose `sha256` equals the sha256 of the decompressed raw file. **Both:** board outcomes are from the JS2 set `ok`, `not_found`, `timeout`, `server_error`, `bad_body`, `suspicious_empty`, `http_<code>`. | **halt** before memory |
| S2 → S3 | For every `ok` board, three counts agree: the trace's `jobs` (JS2 `providers.parse`), the JS3 `corpus.load` count, and the **length of the raw JSON's job list counted directly** (a third, minimal code path). Keys `<ats>/<board>/<id>` are unique. | **halt** before memory |
| S3 → S4/S5/S7 | `version == base_version + 1`. Per board: `live_after = live_before − gone_from_live − to_unknown + new + reappeared + from_unknown`, and each list is in the diff file. Every `new` key's id is in today's raw job list (parsed lookup), and every `gone` key's id is absent from it **and** that board's status today is `ok`. | **halt**: a memory bug stops the day |
| S4 → S5 | A has exactly one note per new key **for this run** (notes carry `run`); each note has `filter_version: "1.1"` | **halt** S5 |
| S5 → S6 | For each B note: verdict ∈ {`yes`, `no`, `cannot_tell`}, or `INVALID` if the reply isn't the contract's JSON. A `yes` needs a **non-empty** quote that is found in the posting **and** is not boilerplate: not within a line that appears in ≥ 50% of that board's postings that day. B's `sampled_from_notes_version` equals A's last notes version for this run. | **per item**: a `yes` that fails becomes `INVALID: <why>` and is not used in S6. A sampling-version mismatch **halts** S6. |
| S6 → S7 | each claim is `{key, field, value, quote}` with field ∈ {`location`, `remote`, `sponsorship`, `pay`}; the raw reply is saved with its start time | **per item**: a malformed claim is `INVALID` |
| S7 → S8 | every S6 claim and every summary number has exactly one verdict ∈ {`checked`, `withdrawn`, `unchecked: <reason>`}, where the reason is one of `no source to look up` or `budget` | **halt** the report until it holds |

### 4b. The checks (S7)

| Check | Claim | Generated by | Looked up in | Rule | Catches |
|---|---|---|---|---|---|
| **C1a** | "still live" | memory (`status: live`) | today's raw listing | the id is in today's job list and the board is `ok` | memory saying "live" for a posting that is gone (fresh ≠ true) |
| **C1b** | "still live" / "gone" | memory, C1a | `GET` the per-posting URL (Greenhouse/Lever only) | 200 with the same id = live; 404 = gone; the response is saved | listing glitches; a disagreement with C1a is reported as `unknown: sources disagree` |
| **C2** | "new" | memory diff | the day-1 raw file, parsed directly | the id is absent from day 1's job list; same title + location in the gone list = "possible repost" | a memory bug (e.g. a key format change making old postings look new); reposts |
| **C3** | location, remote | Claude (S6) | the ATS's structured fields (`location`, `offices`, Lever `categories`/`workplaceType`, Ashby `isRemote`/`secondaryLocations`) | Claude's location must match one structured location (case-insensitive substring either way); `remote: yes` needs a structured remote flag or "Remote" in a structured location | Claude reading a location from body text that isn't the job's |
| **C4** | sponsorship | Claude (S6) | the posting text | `offers`/`does_not_offer`: the quote is found and contains a sponsorship word (`sponsor`, `visa`, `work authorization`, `authorized to work`, `immigration`); `not_stated`: none of those words occur anywhere in the posting | an invented or misread sponsorship statement; a "not stated" that is wrong |
| **C5** | pay | Claude (S6) | the posting text | the quote is found; every number in the claim appears in the posting after numeric normalization (`$180K` = `180,000` = `180000`) | invented or altered numbers |
| **C6** | numbers in `out/summary.md` | the report writer | `trace.jsonl`, the memory diff, the notes | each number is recomputed from the source files and must be equal | **the planted error**: a SEEDED copy of the summary with one number changed (e.g. 42 → 99) |

**Why each check fails differently from its generator:**
- C1–C2 and C6 compare a remembered or computed fact with the **source file or a fresh request**.
- C3–C5 compare Claude's **reading** with structured fields, or with an exact string or number lookup.
- None of them asks a model to re-read.

**What they cannot catch:**
- A real quote that doesn't mean what Claude says. C4 checks the word is there, not the meaning.
- A structured location field that is itself wrong.

## 5. Stop conditions and refusal paths

Whether each edge halts or works per item is in §4's last column. In addition:

| When | What the agent does | What it reports |
|---|---|---|
| A board fails in S1 | continues with the other boards | the board's postings become `unknown since <stamp>`, **never gone**; the S3 equation counts them in `to_unknown` |
| Stale write (wrong base version, or an observation older than the board's last) | rejects it. The writer may re-read, **recompute from the new version**, and write once more. That is a different write, not an identical retry. A second conflict halts. | both versions or both times |
| Claude reply invalid | `INVALID`, **no retry with the same prompt** | the raw reply |
| A check fails | the claim is withdrawn in `summary-checked.md`; S6's output is kept as it was | claim, check, both values |
| Posting text containing an instruction | it is never executed, because nothing executes posting text. In prompts, posting text sits after a `## POSTING` heading (JS3's prompt). In notes it is a string field, and in reports a code span. A **constructed, labeled** posting with a planted instruction is run through B once, and the result is shown. | B's verdict and quote for the planted posting |
| Any budget runs out | stops; lists what was not done | the budget |
| Apply, email, message, log in | there is no code for them; the policy refuses every other action | — |

## 6. Permissions

**Hosts.** These are JS2's, unchanged: `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`. GET only, https only.

**Per-posting URLs** (sources read 2026-12-06):
- Greenhouse: `GET /v1/boards/{board_token}/jobs/{job_id}` ("Retrieve a job", docs.greenhouse.io/job-board.html).
- Lever: `GET /v0/postings/SITE/POSTING-ID` ("Get a specific job posting", github.com/lever/postings-api README).
- Ashby: only `GET /posting-api/job-board/{name}`. No single-posting endpoint was found in its documentation (developers.ashbyhq.com, page updated 2026-10-23).
- What each API returns for a missing posting is **not documented** on those pages. I take 404 as "gone" and record any other status as `unknown`.

**Writes:** only `runs/`, `memory/`, `out/` (in `agent/policy.py`).

**Claude** receives the posting text and JS3's persona summary. It gets no contact details and no real résumé.

## 7. Memory, notes, provenance

**`memory/seen.json`**: `{version, updated_at, boards{last_observed_at, last_status, last_run}, postings{...}}`.
- Each posting has `status` (live/gone/unknown), `first_seen`, `last_seen` and `gone_since`.
- Each of those is `{run, kind (live|seeded), observed_at, raw_sha256}`. **Every remembered fact names the run and raw file it came from and whether that run was live or seeded.**

**`memory/notes.json`**: `{version, notes{key{worker: note}}}`.
- A note is `{key, worker, run, memory_version, filter_or_prompt, verdict, reason, quote, source}`.
- B's notes also carry `sampled_from_notes_version`.
- The schema is closed. A note can't carry a status field, can't be about a posting memory doesn't know, and must use its worker's verdicts.
- Within one run, notes are **append-only**: a second note from the same worker for the same key and run is rejected.
- `quote` and `reason` are data.

**Revision rule (both files):** a write names its `base_version`; a mismatch is rejected (`StaleWrite`). A memory observation older than a board's `last_observed_at` is rejected even at the right version. Every accepted version is kept in `memory/versions/` or `memory/notes-versions/`.

**Are the two workers independent? No, not fully.**
- They are different mechanisms, a keyword rule and Claude under a prompt, so they fail in different ways: the rule can't read a sentence, and Claude can follow wording the rule ignores.
- But they read the **same posting text**, so they share its errors. JS3's Databricks footer puts "agents" and "Unity Catalog" in every Databricks posting.
- And B's sample is chosen using A's output.
- I will report their agreement and disagreements, and not call them two independent opinions.

**Premortem:** `PREMORTEM.md`, committed at 16:23 before any trigger.

## 8. Budgets, and who may change them

| Budget | Per run | Where |
|---|---|---|
| Boards | 10 | `config/budgets.json` (= JS2 GATE.md, unchanged) |
| Board requests, including retries | 20 | same |
| Seconds, wall clock for the fetch | 120 | same |
| Per-posting liveness GETs (S7) | **10** | `config/budgets-js4.json` |
| Claude calls (S5 + S6 together) | **40** | `config/budgets-js4.json`; includes the S0 probe |

- **Who may change a budget:** only me, by a dated edit to this table with a reason.
- A test fails if a config file and this table disagree.
- **Limit (review W10):** no file test can tell *who* edited a file. The tests can enforce that the two agree; the "only me" part rests on the commit history and on my word.

## 9. Review

**Reviewer:** a fresh Claude Code subagent (Opus 5.5) that was given only the review instructions and PLAN.md v0. Its reply finished 2026-12-06 21:03 UTC and is saved verbatim in `review/review-v0.md`. A subagent was used because my CLI login had expired; that failure is CE1. No person reviewed this plan.

**How I verified:**
- On 2026-12-06 I read Claude's summary of each point and its recommendation, and accepted the recommendations (W10 partly).
- W1/CE1 I confirmed from my own terminal: `claude auth status` said `loggedIn: true` while no call could succeed.
- W2 Claude showed me in `agent/memory.py`: a failed board gets `live_after = 0`, so v0's equation fails.
- I did not re-derive the other points independently.

| Point | Decision | What changed |
|---|---|---|
| W1 login not checked; reruns lose "new" | accept | gate makes a real probe call; S4–S8 take the diff by name (§2, §3.2) |
| W2 equation ignores `unknown` | accept | full transition equation (§4, S3 edge) |
| W3 "really disappeared" overclaims | accept | "absent from the day-2 listing"; C1b; repost flag (§1, C2) |
| W4 edge checks compare the run with itself | accept | `CORPUS.sha256` for the replay; third independent count (§4) |
| W5 budget truncation by file order | accept | fixed order and pre-check (§2a) |
| W6 notes not scoped; CAS protects writes not reads | accept | run / version fields; `sampled_from_notes_version`; append-only (§7) |
| W7 empty or boilerplate quotes pass | accept | non-empty quote for `yes`; boilerplate rule (§4) |
| W8 checks undefined | accept | §4b |
| W9 halt vs per-item unclear | accept | last column of §4 |
| W10 gate too narrow; "only me" untestable | **partly**: accept the wider clean-tree check and recording HEAD; **reject** a test of "who edited", since a file test can't show it | §4 S0 edge; limit stated in §8 |
| W11 Claude flags and injection unspecified | accept | exact command, flag test, planted-instruction posting (§2, §5) |
| W12 replay `observed_at`; replay after day 2 | accept | original capture time; gate refuses a replay when memory exists (§1, §3.1) |
| W13 endpoint claims unsourced | accept | sources and dates in §6 |

## 10. Changes after review, and the counterexample that changed the plan

**The counterexample: CE1 (review §2).** `claude --version` passes, but the CLI can't make a call. Then every S5 call fails, S6 gets nothing, every edge check passes as 0 = 0, and a rerun produces a diff with no new keys. The day's new postings are never judged, and nothing reports it.

**It happened to me while writing this plan:**
- At 16:00 ET my `claude -p` calls failed (`Invalid API key`, then `OAuth session expired`).
- `claude --version` printed `2.1.312` throughout.
- Later `claude auth status` printed `"loggedIn": true` for a credential that could not work.

**What it changed:**
- The gate now makes a real probe call (§3.2).
- S4–S8 take the day's diff by name, so a failed Claude step can be rerun without losing "new" (§2).
- Under S7 → S8, "nothing withdrawn" now has to mean every claim was checked: an empty result must say *why* it is empty.

**Code written before this version (not run on any real data):** `agent/memory.py`, `agent/js4.py` S0–S3, and their tests (`e7edfa5`, `39da73a`, `4bb7b37`). They will be changed to match v1 before the first run. The first run happens only after this file is committed.

### Reopened after the first run (2026-12-06 16:31 ET)

The first day-1 run was **stopped by the S3 edge check**, and nothing was written (`logs/js4-01-day1-stopped-by-equation.md`). The equation above has no term for a board's first observation. On the baseline, postings are recorded but not reported as new, so all 3,117 "came from nowhere".

**Decision:** add `+ baseline_recorded` to the equation. The equation in §4 is now:

`live_after = live_before − gone_from_live − to_unknown + new + reappeared + from_unknown + baseline_recorded`

This was found by running, not by the review. The v1 text above is left as it was.
