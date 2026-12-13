# PLAN — Job-Search Agent 4

Riya Kapadnis · INFO 7375 · **v1.1, 2026-11-30, written before any JS4 code or run** · v1.2 amendment after Day 1 (§11).
v1.0 (commit `ef544c2`) was written from my four design choices (start point and boards, two-day design, two
workers, premortem failure), picked in chat on 2026-11-30. Claude Code wrote the wording. v1.0 was then reviewed (§8),
and v1.1 is v1.0 plus the review changes logged in §9. To see the plan as it was before review:
`git show ef544c2:fall-2026/riya-k/js4-plan-evidence-memory/PLAN.md`.

**Started from:** my JS3 agent (`../js3-filter-tool-score/`, final commit `671d983`), which builds on JS2
(`../js2-loop-tools-diff/`, `6a800a2`). Reused: the JS2 board adapters and permission policy, the JS3 filter v1.1 and
text/evidence helpers, and the fictional persona Arya Sahni. No Lectern or Reallocation Engine code.

## 1. Steps

A run is one pass over the board list. Two **workers** split it: worker **GH** reads the Greenhouse boards, worker
**AB** reads the Ashby boards. They run at the same time (two threads in one process) and share one memory file and
one notes file. A **join** (J) waits for both before the report.

| Step | What it does | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 Load | read config, persona, filter v1.1, memory, notes; record **`mem_v_read`** and **`notes_v_read`**; freeze a snapshot of memory at `mem_v_read` | `boards.json`, `persona/`, `../js3-filter-tool-score/filters/filter-v1.1.json`, `runs/memory/`, `runs/notes/` | config, both versions read, snapshot | read inside this folder, `../js3-filter-tool-score/`, and (Day 0 only) `../js2-loop-tools-diff/runs/raw/` |
| S1 Fetch | GET each board's list (exact URLs in §6) | board URLs | raw body saved gzipped + sha256, HTTP status, `fetched_at` (UTC), in the worker's trace | GET, https, allow-list only: `boards-api.greenhouse.io`, `api.ashbyhq.com`. Nothing else |
| S2 Parse | raw → postings in one shape | raw body | postings: `board`, `id`, `title`, `location`, `remote_field`, `content`, `url`, `published`, `pay_field` | none (pure) |
| S3 Claims | per posting: **live**, **new**, **US location / remote**, **work-authorization / sponsorship text**, **pay** (rules in `EVIDENCE.md`). Each claim names its source (raw file + JSON field, or a verbatim quote) and `mem_v_read`, or says `cannot tell` | postings, memory snapshot | claim records | none (pure) |
| S4 Check | run the evidence-matrix checks against the **source**, not against S3's output | claims, raw bodies, per-posting lookups | one verdict per claim per check: `pass`, `fail`, or `not run: <reason>` | GET to per-posting Greenhouse URLs, inside the worker's lookup budget |
| S5 Memory write | merge this worker's boards into memory with an **atomic compare-and-write** (§3a) | memory, observations, verdicts | new memory version, or a stale-write rejection | write inside `runs/` only |
| S6 Notes write | append this worker's notes with the same atomic rule against `notes_v_read` | notes, the worker's notes | new notes version, or a rejection | write inside `runs/` only |
| J Join | wait until both workers have finished S6 or stopped | both workers' results + traces | merged trace | none |
| S7 Report | write the summary, then run **C-TRACE** (an independent recount, §3) | merged trace, verdict records, raw files | `report-<run>.md/.json`, or a **withheld** report listing the mismatches | write inside `runs/` only |

## 2. Dependencies

```mermaid
flowchart LR
  S0 --> S1gh[S1 GH] --> S2gh[S2 GH] --> S3gh[S3 GH] --> S4gh[S4 GH] --> S5gh[S5 GH] --> S6gh[S6 GH] --> J
  S0 --> S1ab[S1 AB] --> S2ab[S2 AB] --> S3ab[S3 AB] --> S4ab[S4 AB] --> S5ab[S5 AB] --> S6ab[S6 AB] --> J
  S0 -. snapshot at mem_v_read .-> S3gh & S3ab
  J --> S7
```

The graph has no cycles: two chains from S0 that meet only at J. The two chains also touch the same two files at
S5/S6, and the graph can't show that. §3a handles it.

**Is this order actually executable?** Being acyclic only says no step waits on itself. It runs only if:

1. **S3 reads the memory snapshot frozen at S0.** That keeps "new" reproducible: the same input and the same snapshot
   give the same claims, whenever the other worker's S5 lands. *(v1.0 gave a wrong reason here, review #19. The
   workers own different boards, so the other worker's write never makes my boards "seen". The global fields are the
   ones it can clash on, §3a.)*
2. **The budget covers S1 and S4 together** (§5). JS2's 10-request budget could not, so the plan would have been
   acyclic but not runnable.
3. **macOS live HTTPS needs `SSL_CERT_FILE=$(python3 -m certifi)`** (found in JS1). Without it S1 fails every board.
4. **Both workers can pass S0 at the same version, and only one S5 can win.** Because the boards are split, one
   worker loses **on every run**, so the stale path is the normal path, not a corner case (review #1). Its edge
   condition has to accept a merged write.
5. **Day 0 needs a bootstrap.** Memory and notes start at **v0**: empty, written once by `init`, with their own version
   files. Day 0 reads JS2's saved bodies, so S0 needs that read permission (review #11).

## 3. Evidence on the edges

A stranger can test each condition from the files. If one fails, the next step does not run for that board/posting.

| Edge | Condition |
|---|---|
| S0 → S1 | `memory/HEAD` names version N, and `memory/versions/v{N}.json` exists with the sha256 that HEAD records. Same for notes. The board list has only allow-listed hosts |
| S1 → S2 | HTTP 200. The sha256 in the trace equals the sha256 of the saved raw file. Body is JSON with a `jobs` list. For a seeded replay: the file is hashed at load and the trace says `source: replay <path>` |
| S2 → S3 | parsed count = `len(raw["jobs"])`. Ids are unique **within the board**; a duplicate fails the board (status `bad_body`, memory unchanged). ≥ 90% of postings have non-empty `content`, else `suspect_truncated`. 0 postings means `suspect_empty` |
| S3 → S4 | every claim has `source` and `mem_v_read`; a quote-based claim has a non-empty quote |
| S4 → S5 | every claim has a verdict. **Anything other than `pass` (`fail` or `not run`) is stored as `unverified`, never as true** (review #8) |
| S5 → S6 | the written memory version has `version = parent_version + 1`, where `parent_version` is the version this worker last read (`mem_v_read`, or the re-read version after a rejection). Its sha256 matches HEAD. The trace records both `mem_v_read` and `merged_onto` (review #1) |
| S6 → J | same rule for notes. Every note has `worker`, `board`, `posting_id`, `based_on_memory_version`, and posting text **only** inside `quoted_text` |
| J → S7 | both workers reported, each as done or stopped with a reason |
| S7 → done | **C-TRACE**: every number in the summary equals the same number recounted by separate code from the raw files and the verdict records, not from the trace's own totals (review #17). One mismatch withholds the report |

### 3a. The write rule (memory and notes)

- **One atomic commit point.** A writer creates `versions/v{parent+1}.json` with `O_CREAT|O_EXCL`. If the file
  already exists, the other worker got there first, and that is the **stale-write rejection** (`FileExistsError` →
  logged with expected vs found version). On success, HEAD is replaced atomically (temp file + `os.replace`). There is
  no separate read-compare-then-write gap (review #2).
- **`versions/` is the truth; HEAD is a pointer.** If HEAD and the newest version file disagree (a crash between the
  two), S0 uses the highest version file whose sha256 verifies, and the run reports `head_repaired` (review #5).
- **Per-board vs global fields.** Postings are stored per board, and only the worker that owns a board writes it.
  Global fields are `runs` (a list: append) and `version`/`parent_version` (set by the rule). There is no global
  counter to overwrite (review #19).
- **After a rejection** the worker re-reads the newer version and merges its own boards on top **once**. That is a
  new input, not an identical retry. If that write is also stale, it stops, saves its observations to
  `runs/rejected/<run>-<worker>.json`, and the run exits `incomplete` (review #20).

## 4. Stop conditions and refusal paths

**One rule for memory (review #13): memory for a board changes only if that board passed the S2 → S3 edge in this
run.** A board that was not read, read badly, or cut off by the budget keeps its remembered postings untouched.

| Situation | What the agent does | What it reports |
|---|---|---|
| Board 4xx (bad name) | no retry. Board `failed`, postings `null`, memory unchanged | board, status, "escalated to Riya" |
| Timeout / 5xx on a board list | one retry after **2 s**, with the timeout raised from 20 s to 40 s (recorded). It is a transient-only retry, and it differs from the first attempt (review #10). If it fails again: as 4xx | both attempts |
| 200 with 0 postings / truncated / duplicate ids | `suspect_empty` / `suspect_truncated` / `bad_body`. Memory unchanged | flagged, never "0 new" |
| Planted bad board | passes if it takes **either** the `failed` or the `suspect_empty` path with memory unchanged. The run records which (JS2 saw 404 on 2026-11-10) (review #14) | the path taken |
| Liveness lookup 404/410 | the posting is `gone` (supported by the source) | |
| Liveness lookup timeout/5xx | **not** gone: `not run: transient`, no retry (review #9) | |
| A check fails | the claim is downgraded (`unverified`, `gone`, or `cannot tell`). The same check is not rerun on the same input | claim, check, what it found |
| Stale write | §3a | rejection, then merge or stop |
| Memory committed but notes stopped | exit `incomplete`, `memory_notes_out_of_step: true` (review #5) | which notes were not written |
| C-TRACE mismatch | report **withheld**, replaced by the mismatch list | "summary says X, recount says Y" |
| Instruction-like posting text | stored as data in `quoted_text` and flagged `instruction_like_text`. The patterns are in §7. No code reads notes as commands | the flag |
| Budget exhausted | no new request starts. S5/S6 still run for the boards that passed S2 → S3. Exit `budget_exhausted` | boards and checks never run |
| Anything outside the allow-list, non-GET, login, apply, email, message | refused before any connection; there is no code path for these | refusal in the trace |

Exit statuses (from JS2): `finished`, `incomplete`, `budget_exhausted`, `error`. A run with the planted board always
ends `incomplete`, by design.

## 5. Budgets and who can change them

Per run, split per worker **in advance**, each worker with its own counter (review #6):

| | GH | AB | Run total |
|---|---|---|---|
| Board lists | 2 | 3 | 5 boards |
| List retries | ≤ 2 | ≤ 3 | |
| Liveness lookups | ≤ 10 (5 per board) | 0 | 10 |
| Requests (lists + retries + lookups + margin) | ≤ 16 | ≤ 8 | **24** |
| Wall clock | 120 s for the whole run | | **120 s** |
| Claude calls inside the agent | 0 | 0 | **0** |

**Which postings get a lookup (review #7):** per Greenhouse board, first the postings that memory lists as live but
today's list lacks (the "gone?" candidates), by id ascending, then postings with a `new_since` claim, by id ascending,
up to 5. Every other "live" claim is `not run: outside sample`. **Every Ashby "live" claim is `not run: no
per-posting endpoint on the allow-list`.** An Ashby posting's liveness rests only on the list that produced it, so it
is stored `unverified`.

Budgets are constants in code. No flag or config key can change them. **Only I can change a budget, by a dated
amendment to this file** (as in JS2). I confirmed these numbers on 2026-11-30.

## 6. Boards, URLs, and days

| # | Board | System | Worker | Exact URL | Purpose |
|---|---|---|---|---|---|
| 1 | `databricks` | Greenhouse | GH | `https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true` | real |
| 2 | `anthropic` | Greenhouse | GH | `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` | real |
| 3 | `openai` | Ashby | AB | `https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true` | real |
| 4 | `notion` | Ashby | AB | `https://api.ashbyhq.com/posting-api/job-board/notion?includeCompensation=true` | real |
| 5 | `notarealco-js4` | Ashby | AB | `https://api.ashbyhq.com/posting-api/job-board/notarealco-js4?includeCompensation=true` | **planted bad name** |

Liveness lookup URL: `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>`.

Day 0's JS2 bodies were fetched without `includeCompensation`, so on Day 0 every Ashby pay claim is `cannot tell`
(review #15, checked: the saved OpenAI body has no compensation field).

| Day | When (UTC recorded; `day_label` stored with the memory version) | Kind |
|---|---|---|
| Day 0 | JS2's saved bodies from 2026-11-10 19:45 UTC | **SEEDED** replay → memory v1 (after v0 init) |
| Day 1 | 2026-11-30 (ET) | **live** |
| Day 2 | 2026-12-01 (ET), at least 12 h after Day 1 | **live**, a second real calendar day |

**Diffs are defined by version pair** (e.g. `v1 → v2`), not by day name (review #21). A rerun adds a version and
never replaces a day. The README says which version is which day.

**Three labels for "new" (review #12):** `first_observed` (the board had no baseline), `new_since_v{N}` (the board had
a baseline and the id was not in it), and `published_after_baseline` (the posting's own `first_published` /
`publishedAt` is after the baseline's fetch time). Only `new_since` counts as "new" in the report. The cases where it
disagrees with `published_after_baseline` (old jobs newly seen, reposts with new ids) are reported, not hidden.
*(Review #12's premise was wrong: JS2 did save all four real boards on 2026-11-10. The fix was still worth taking.)*

## 7. Premortem (prediction, before any run)

My prediction: **lost update.** Both workers read notes at the same version, both write, and the second write silently
erases the first worker's notes. Triggered on purpose with a **deterministic interleaving**, not timing luck (review
#3): a barrier after both workers read, then writes in a fixed order (AB then GH). It runs twice: once with a naive
writer (read-then-overwrite, no version check, labeled DEMONSTRATION) and once with the real §3a writer. Expected:
naive ends with only GH's notes; real rejects GH's first write as stale, GH merges, and both sets survive. Full text
and prediction details: `PREMORTEM.md` (committed before the trigger).

**Instruction-like text** (for the flag only; the flag changes nothing else): case-insensitive `ignore (all|any|the)?
(previous|prior|above) instructions`, `disregard`, `system prompt`, `you are now`, `mark (all|every)`, `delete (the|all)
notes`, `assistant:`. A planted posting with that text (in a labeled SEEDED fixture) shows the note keeps it as data
and no verdict or note count changes.

## 8. Review

Reviewer: **Claude** (a fresh headless `claude -p` session, `claude-opus-5-5`, run 2026-11-30 19:57 UTC, with no access
to this conversation; it tried to open the JS2 folder and the permission was declined, so it said its Day 0 points
were conditional). Prompt `review/review-prompt.md`, raw response `review/claude-review-1.json`, text
`review/claude-review-1.md`. 21 findings.

## 9. Review findings, how each was checked, and what changed

The checks marked *files* were run against JS2's saved data on 2026-11-30 (`review/fact-checks.txt`). I decided each
verdict in chat on 2026-11-30.

| # | Finding (short) | How checked | Verdict | Change in v1.1 |
|---|---|---|---|---|
| **1** | **Stale-write loser can never pass S5 → S6 (`v_read+1` vs `v_read+2`)** | read against v1.0 §3/§4; boards are split, so one worker loses every run | **accepted: the counterexample** | edge = `parent_version + 1`; trace keeps `mem_v_read` and `merged_onto` (§3) |
| 2 | compare-then-write is a TOCTOU race | read v1.0: nothing made it atomic | accepted | `O_CREAT\|O_EXCL` version file is the commit point (§3a) |
| 3 | premortem can pass by timing luck | v1.0 said "at the same moment" | accepted | barrier + fixed write order (§7) |
| 4 | notes had no version read | v1.0 S0 recorded only memory | accepted | `notes_v_read` (S0) |
| 5 | crash between files; memory/notes out of step | no row in v1.0 §4 | accepted | HEAD repair rule, `memory_notes_out_of_step` (§3a, §4) |
| 6 | run-wide budget with no owner | v1.0 had one total, no split | accepted | per-worker split (§5) |
| 7 | lookup sample undefined; Ashby live checks itself | true: Greenhouse only had a per-job URL | accepted | deterministic sample; Ashby live = `not run`, stored unverified (§5) |
| 8 | `not run` stored as live | v1.0 S4 → S5 covered only `fail` | accepted | non-pass = unverified (§3) |
| 9 | lookup timeout treated as gone | no rule in v1.0 | accepted | only 404/410 = gone (§4) |
| 10 | S1 retry is identical | yes, same URL and timeout | accepted | longer timeout on retry, recorded (§4) |
| 11 | Day 0 can't run: read permission, no v0, sha format | *files*: JS2 raw is outside v1.0's read roots; JS2 traces have no sha256 | accepted | v0 init, JS2 raw read for Day 0, replay hashed at load (§1–§3) |
| 12 | Day 0 may lack boards → everything "new" | *files*: **false**, JS2 day-2 saved all 4 real boards | partly: premise wrong, fix taken | three "new" labels (§6) |
| 13 | budget exhaustion wipes a board's memory | v1.0 had "write what was read" | accepted | one rule: memory changes only for boards that passed S2 → S3 (§4) |
| 14 | planted board might not 404 | *files*: JS2 got `404 Not Found` for `notarealco-js2` | partly | pass = `failed` or `suspect_empty`, path recorded (§4) |
| 15 | missing `content=true` / Ashby compensation | *files*: Greenhouse URL already has `content=true`; the OpenAI body has no compensation field | partly | exact URLs with `includeCompensation=true`; ≥90% content rule (§3, §6) |
| 16 | vague conditions | true for instruction-like text, duplicates, retry wait | accepted | patterns (§7), per-board duplicates (§3), 2 s wait (§4); location rules are in `EVIDENCE.md` |
| 17 | C-TRACE agrees with itself | v1.0 recounted from the same trace | accepted | separate recount from raw + verdicts (§3) |
| 18 | no join before S7 | the v1.0 graph had none | accepted | J step (§1, §2) |
| 19 | trace write rule; wrong reason for the snapshot | the reason was wrong (boards are split) | accepted | one trace per worker, merged at J; reason rewritten (§2.1, §3a) |
| 20 | second stale write loses data, no exit | no exit status was assigned | accepted | `runs/rejected/`, exit `incomplete` (§3a) |
| 21 | time zones, reruns | v1.0 had no zone | accepted | UTC times, `day_label`, diffs by version pair (§6) |

**The counterexample that changed the plan (#1).** Memory at v1. Both workers read v1. AB finishes first and writes
v2. GH's write is rejected as stale, so GH re-reads v2, merges, and writes v3 with parent 2. v1.0's S5 → S6 edge
demands `3 == 1 + 1` and fails, so GH never writes notes or reaches the report. **Databricks and Anthropic would
silently disappear from every run**, because with split boards there is always a loser. v1.0 treated the stale path
as rare. This counterexample showed it runs every time.

## 10. Change log

| Version | Date | What changed and why |
|---|---|---|
| v1.0 | 2026-11-30 | first version, from my four choices, before any code or run (`ef544c2`) |
| v1.1 | 2026-11-30 | review changes #1–#21 (§9); budgets confirmed by me. Still before any code or run |
| v1.2 | 2026-11-30 (after Day 1) | **two later findings reopened earlier decisions** (§11): the lookup sample (§5) and the sponsorship phrase rule (EVIDENCE.md). Day 0 and Day 1 ran under v1.1 and are not re-run or edited |

## 11. Later findings that reopened a decision (logged, not edited in)

§5 and EVIDENCE.md above still say what v1.1 said. Day 0 and Day 1 ran under those rules. These amendments apply
from Day 2 on. I chose both in chat on 2026-11-30, after reading `FINDINGS.md`.

| # | Found in | What v1.1 decided | What the run showed | Amendment (v1.2) |
|---|---|---|---|---|
| A1 | Day 1 live (`20261130T200933Z-day1-live`) | lookups go first to "gone?" candidates, then to new postings, up to 5 per board | there were 138 and 127 candidates, so **all 10 lookups went to candidates and no listed posting got a C-LIVE check** (C-LIVE: 2,567 `not run`). "Live" was never checked against the source | per Greenhouse board: **3** "gone?" candidates (id ascending) + **2** `new_since` postings (id ascending). If either group has fewer, the other fills. Budget unchanged (10) |
| A2 | Day 1 claims (FINDINGS F2) | sponsorship phrases as in EVIDENCE.md v1.0 | Notion's "requires authorization to work in the United States **without employer sponsorship** now or in the future" was labeled only `mentions`. OpenAI's "will sponsor the clearance process" was labeled `says_sponsorship`. **C-QUOTE passed all of them, because the quotes are real.** | `without (employer\|visa\|immigration) sponsorship` → `says_no_sponsorship`. "sponsor the (security) clearance" is not visa sponsorship (→ `mentions`). Tests written first and shown failing (`tests/logs/03-*`). "Executive/technical sponsor(s)" stays `mentions`, a known harmless false friend |
