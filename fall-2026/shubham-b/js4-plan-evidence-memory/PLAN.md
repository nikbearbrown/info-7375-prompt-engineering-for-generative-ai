# PLAN.md — Job-Search Agent 4: the plan for one search run

**Version:** v0.2, 2026-11-29. v0.1 was written before any JS4 code and before
any JS4 run; v0.2 is v0.1 changed by the review in §4. No JS4 run happened before v0.2. Changes in
§8.
**Status:** I drafted v0.1 and v0.2. I rechecked C1 and adopted v0.2, after the two recorded runs.
**Persona:** Kiran Joshi (fictional), as in `CONTRACT.md`, `GATE.md` and `FILTER.md`.
**Started from:** this repository's own JS1–JS3 agent (allow-listed fetcher, Greenhouse and Ashby
providers, the `FILTER.md` v0.3 scorer and its claim labeller). Not from the Reallocation Engine or
Lectern.

A JS4 run is one **day**: two watchers fetch their boards, compare what they see with the shared
memory, score and label what is listed, check the claims, and write one new version of the memory
each. Then the orchestrator collects the trace, Claude writes a summary, a check compares every
number in it with the trace, and the run writes the day-over-day diff and a report. The code reads
the steps, the edges' inputs and outputs, the watchers and the budgets from the `toml` block in §2
of this file and from nowhere else; changing any of them means a new row in §8.

## 1. Workers and the shared memory

| Watcher | Boards (min postings for a complete list) | Writes |
|---|---|---|
| `gh` | `greenhouse/stripe` (100), `greenhouse/figma` (20) | posting keys `greenhouse/...` only |
| `ashby` | `ashby/ramp` (20), `ashby/linear` (5) | posting keys `ashby/...` only |

The two watchers run as two operating-system processes at the same time. The only thing they
share is the memory: `data/js4/memory/v<NNNN>.json`, one immutable file per version, plus the log
`data/js4/memory/writes.jsonl`. Every remembered fact is `{"value", "source", "as_of"}`. Every
`source` names an entry in the memory's `sources` table: a live fetch (URL, HTTP status, SHA-256 of
the saved bytes, time, board, complete or not), a saved response used as a seed (file path,
SHA-256, original fetch time, labelled `seeded`), a check (which check, which request, status), or
a derivation (which rule version, from which fetch).

### Revision rule (Chapter 12)

- **M1 — version or nothing.** A write names the version it was based on. It is accepted only if
  that is still the newest version: the new file is created by `os.link` of a finished temp file
  onto `v<base+1>.json`, which fails if the name exists, so the check and the write are one atomic
  operation. Anything else is a **stale write**: rejected, logged, and the rejected document kept
  under `data/js4/memory/rejected/` so a diff shows what it would have overwritten.
- **M2 — a stale write is not retried identically.** The writer re-reads the newest version. If
  the versions in between changed any posting key it owns, its records were computed from an
  outdated base, so it stops with `memory_conflict`. Otherwise it re-applies its own records on top
  of the newer version, at most `max_write_attempts` times in all, then stops with `memory_conflict`.
- **M3 — ownership.** A writer may change only posting keys of its own boards. `sources` is
  add-only: a new entry's ID is `<writer>:<first 16 hex of the SHA-256 of the entry>`, and a write
  that changes or removes an existing entry, or changes another writer's posting key, is refused
  (`scope_violation`) even if its base version is current.
- **M4 — listed → gone needs two signals.** A posting in memory as `listed` or `missing` that is
  absent from a *complete* list (edge `E_validate`) is `missing`. It becomes `gone` only after a
  second, different kind of signal: a 404 from the Greenhouse per-job endpoint; or, for Ashby
  (no per-job endpoint on the allowed host), a second complete list without it fetched at least
  20 hours after the first absence. Ashby `gone` is labelled `single_source` because both signals
  come from the same endpoint. Per-job checks go oldest `last_listed` first, within budget; the
  rest stay `missing` and are checked on a later day. An incomplete or failed list changes nothing
  for its board.
- **M5 — fresh is not true.** Output never says "live" from memory alone. A `listed` fact carries
  its `as_of`; if it is older than 24 hours when reported, the report says "remembered listed as of
  <time>, not re-checked". The day diff names every posting the previous version remembered as
  `listed` that this day found `missing` or `gone`.
- **M6 — seeded never outranks live.** A seeded fact is replaced by any live observation of the
  same key; a live fact is never replaced by a seeded one.
- **M7 — posting text is data.** Titles, locations and quotes are stored as JSON strings and are
  never passed to anything that executes or interprets them. They reach a model only in O2, as
  JSON values inside a block the prompt calls data. Whether that holds is tested, not asserted:
  the premortem demo replays a seeded board whose posting carries planted instructions (§5).

### Definitions used by W4

- **new:** a key never in memory under any status.
- **relisted:** a key in memory as `missing` or `gone` that is on today's complete list. It
  becomes `listed` again; `first_seen` keeps its old value; it is not counted as new.
- **still listed:** in memory as `listed` and on today's complete list.

## 2. Steps, inputs, outputs, permissions, edges and budgets

S0 runs once, before the first day. Each watcher runs W1–W7 for its own boards; the orchestrator
starts both watchers, waits until both processes have exited, then runs O1–O5. A step's `needs` are
the steps whose outputs it reads.

<!-- plan:begin -->
```toml
version = "0.2"

[budget]                      # per day-run; only I can change these, by a §8 row
max_requests = 40             # all HTTP GETs, both watchers together
max_requests_per_watcher = 20 # 2 lists + per-job checks
max_per_job_checks = 15       # per watcher, W4
max_seconds = 300             # wall clock for the whole day-run
max_model_calls = 1           # O2 only; the precondition check runs `claude --version`, not a prompt
max_write_attempts = 3        # M2
ashby_gone_min_hours = 20     # M4

[watchers.gh]
boards = ["greenhouse/stripe", "greenhouse/figma"]
[watchers.ashby]
boards = ["ashby/ramp", "ashby/linear"]

[min_postings]
"greenhouse/stripe" = 100
"greenhouse/figma" = 20
"ashby/ramp" = 20
"ashby/linear" = 5

[seed]                        # S0: the JS2 live run of 2026-11-11, named file by file
files = [
  "data/watch/boards/greenhouse-stripe/live/runs/2026-11-11T01-26-35Z/raw/greenhouse-stripe.json",
  "data/watch/boards/greenhouse-figma/live/runs/2026-11-11T01-26-35Z/raw/greenhouse-figma.json",
  "data/watch/boards/ashby-ramp/live/runs/2026-11-11T01-26-36Z/raw/ashby-ramp.json",
  "data/watch/boards/ashby-linear/live/runs/2026-11-11T01-26-36Z/raw/ashby-linear.json",
]

[[step]]
id = "S0"
name = "seed memory v1 from saved responses"
once = true
needs = []
inputs = ["seed_files"]
outputs = ["memory_newest"]
permission = "read the four seed files; create data/js4/memory/v0001.json (exclusive)"

[[step]]
id = "W1"
name = "read memory"
needs = []
inputs = ["memory_newest"]
outputs = ["base_version", "base_memory"]
permission = "read data/js4/memory"

[[step]]
id = "W2"
name = "fetch lists"
needs = []
inputs = ["board_plan"]
outputs = ["raw_lists"]
permission = "GET boards-api.greenhouse.io, api.ashbyhq.com; create data/js4/days/<day>/<run>/<watcher>/raw (write-once)"

[[step]]
id = "W3"
name = "validate lists"
needs = ["W2"]
inputs = ["raw_lists"]
outputs = ["complete_boards", "listed_postings"]
permission = "none (pure)"

[[step]]
id = "W4"
name = "diff and confirm gone"
needs = ["W1", "W3"]
inputs = ["base_memory", "complete_boards", "listed_postings"]
outputs = ["new_keys", "relisted_keys", "still_listed_keys", "missing_keys", "gone_keys"]
permission = "GET boards-api.greenhouse.io per-job endpoint, at most max_per_job_checks"

[[step]]
id = "W5"
name = "score and make claims"
needs = ["W1", "W3"]
inputs = ["base_memory", "listed_postings"]
outputs = ["claims"]
permission = "read FILTER.md, the persona"

[[step]]
id = "W6"
name = "check claims"
needs = ["W2", "W4", "W5"]
inputs = ["raw_lists", "gone_keys", "claims"]
outputs = ["check_results"]
permission = "read this run's raw files"

[[step]]
id = "W7"
name = "write memory"
needs = ["W1", "W4", "W5", "W6"]
inputs = ["base_version", "base_memory", "new_keys", "relisted_keys", "still_listed_keys",
          "missing_keys", "gone_keys", "claims", "check_results"]
outputs = ["watcher_result"]
permission = "create data/js4/memory/v<N>.json (exclusive)"

[[step]]
id = "O1"
name = "collect trace"
needs = ["W7"]
inputs = ["watcher_result"]
outputs = ["trace"]
permission = "read data/js4/days/<day>/<run>, data/js4/memory"

[[step]]
id = "O2"
name = "Claude summary"
needs = ["O1"]
inputs = ["trace"]
outputs = ["summary"]
permission = "run claude -p with no tools, prompt on stdin, in an empty directory"

[[step]]
id = "O3"
name = "check summary against trace"
needs = ["O1", "O2"]
inputs = ["trace", "summary"]
outputs = ["summary_check"]
permission = "none (pure)"

[[step]]
id = "O5"
name = "day diff"
needs = ["O1"]
inputs = ["trace"]
outputs = ["day_diff"]
permission = "read data/js4/memory; write data/js4/days/<day>/<run>/diff.*"

[[step]]
id = "O4"
name = "report"
needs = ["O1", "O3", "O5"]
inputs = ["trace", "summary_check", "day_diff"]
outputs = ["report"]
permission = "write data/js4/days/<day>/<run>/report.*"
```
<!-- plan:end -->

### Is this order actually executable?

Acyclic is checked by code (`python -m job_search_agent.js4 plan-check`), and so are three things
acyclic does not give:

1. **Every input is produced by an ancestor.** Each input of each step is either external
   (`seed_files`, `board_plan`, and `memory_newest`, which S0 produced once) or an output of a step
   it transitively `needs`. This is the hidden-dependency check: if W7 read `gone_keys` without
   depending on W4, the graph would still be acyclic and W7 could run first.
2. **The code runs a topological order of this graph.** Each watcher and the orchestrator record
   the steps they ran, in order, in the trace; a test and O1 compare that order with the graph.
3. **The preconditions outside the graph hold before W1:** both hosts on the allow-list, the
   persona's pinned SHA-256 matches, `FILTER.md` is v0.3, `claude --version` exits 0 (no prompt is
   sent), and the newest memory version parses with its number equal to its file name. If any
   fails, the run refuses before its first request.

Two watchers in parallel are safe only because their one shared output, the memory, is written
through M1–M3. Everything else they write is under their own `days/<day>/<run>/<watcher>/`.

### Evidence on the edges

*As first written (v0.1/v0.2) this said every condition below is checked by code at run time and
logged in the trace. That was not true of the built code; see §6 (2026-11-30).* Checked at run
time: S0 → W1, W1 (`memory.validate`), W2 → W3, W3 (`E_validate`), W6 → W7, W7 → O1, O1, O2 → O3,
O3. Held by construction and tested, not checked at run time: W4 → W6/W7
(`tests/js4/test_watcher.py`), W5 → W6, O5 → O4. No trace records a per-edge result.

| Edge | The next step may start only if |
|---|---|
| S0 → W1 | each seed file exists, its SHA-256 equals the one in its `.meta.json`, it passes `E_validate`; `v0001.json` facts have `as_of` = the original fetch time and a `seeded` source |
| W1 → W4, W5, W7 | `v<N>.json` parses, its `version == N`, versions 1..N all exist, and every fact's `source` is a key of `sources` |
| W2 → W3 | for each board, a trace record with URL, HTTP status, byte count and SHA-256; the raw file is created write-once and its SHA-256, read back from disk, equals the record (this catches a path or disk error, not a bad response) |
| W3 → W4, W5 (`E_validate`) | a board is *complete* iff status 200, the body parses with the provider's schema, every job has a valid unique ID, and the count ≥ its `min_postings`; only complete boards are passed on |
| W4 → W6, W7 | `new ∪ relisted ∪ still_listed` = the listed keys of complete boards; `new` is disjoint from memory's keys; `missing ∪ gone` ⊆ memory's `listed ∪ missing` keys of complete boards and disjoint from the listed keys; every `gone` key has either a 404 per-job trace record or an Ashby absence ≥ `ashby_gone_min_hours` after its first |
| W5 → W6 | every claim has an ID from the evidence matrix (`docs/js4/EVIDENCE_MATRIX.md`), a label in {supported, contradicted, insufficient}, and, when supported or contradicted, a `field` and `quote` |
| W6 → W7 | one result per checkable claim, each `pass`, `fail` or `cannot_check` with the check's name; a claim whose check failed is written with label `failed_check`, never with its original label |
| W7 → O1 | the watcher wrote `result.json` with exactly one of: `accepted` (and `writes.jsonl` has the matching `accepted` line, whose SHA-256 equals the version file's), or a logged terminal refusal (`memory_conflict`, `scope_violation`, `memory_corrupt`, `refused: …`). O1 starts once both processes have exited, whichever they ended in |
| O1 → O2, O3, O5 | `trace.json` has every metric in the §3 vocabulary; the counts are recomputed independently from the memory files (keys and statuses in the day's first version vs its last) and must equal the sum of the watchers' own counts; a mismatch stops the run with `trace_mismatch` before O2 |
| O2 → O3 | the reply parses as `{"claims": [{"metric", "value", "text"}]}` with nothing else, and every `metric` is in the vocabulary |
| O3 → O4 | for every claim: `value` equals the trace value, every number written in `text` (digits, with or without commas) equals that claim's own `value`, and `text` has no number words (zero … twenty, thirty … ninety, hundred, thousand, dozen); otherwise the summary is marked `rejected` |
| O5 → O4 | `diff.json` lists, per board, new / relisted / now missing / now gone keys between the previous day's last version and this day's last version, and names each "remembered listed, found missing or gone" posting with the `as_of` the memory had for it |

### Stop conditions and refusal paths

| When | What the agent does | What it reports |
|---|---|---|
| A precondition fails | refuses before any request | `refused: <precondition>` |
| A request would leave the allow-list, or is not a GET | refuses that request | `refused: host/method` |
| A list fetch is transient (timeout, 5xx, connection) | one retry after 2 s, only if budget remains; a 4xx is not retried | `board_incomplete: <reason>` if the retry fails |
| A list is incomplete (`E_validate` fails) | changes nothing for that board's keys | `board_incomplete`; the last good `as_of` is kept |
| `max_requests_per_watcher`, `max_per_job_checks` or `max_seconds` reached | stops new requests; unchecked postings stay `missing` | `stopped: budget <which>`, with how many were left unchecked |
| A memory write is stale | M2 | `stale_write_rejected` per attempt; `memory_conflict` if M2 stops |
| A write would touch another watcher's keys or an existing source | refuses the write | `scope_violation` |
| The newest memory version does not parse, has a gap, or its number is wrong | refuses the run; never starts a new baseline | `memory_corrupt` |
| The watcher counts and the memory files disagree (O1) | stops before O2 | `trace_mismatch: <metric>` |
| The summary fails O3 | does not ask again with the same prompt; the report uses the trace numbers and prints each mismatch | `summary_rejected: <metric> claim X, trace Y` |
| Claude is unavailable | no summary; the report is still written from the trace | `summary_unavailable` |

The agent never applies, emails, messages or logs in, and never follows a posting's links.

### Who can change the budgets

Only I, by a dated row in §8 that bumps `version`. The agent reads the budgets from this file
at the start of a run and has no flag to raise them. Claude may propose a change in a commit
message or a note, but does not make one.

## 3. Summary vocabulary (what O2 may claim and O1 computes)

`fetched_total`, `boards_complete`, `boards_incomplete`, `new`, `relisted`, `still_listed`,
`missing`, `gone_confirmed`, `kept_new` (new postings the filter keeps), `checks_failed`,
`stale_writes_rejected`, `memory_version`.

**The planted error (Step 2.1):** `python -m job_search_agent.js4 plant <run>` copies a real,
O3-checked summary, changes one claim's value and the number in its text (the real `new` count →
99, or → 42 if the real value is 99), saves it as `summary.planted.json`, and runs O3 on it. The
output is saved next to it. The planted copy is labelled planted and never replaces the real one.

## 4. Review

**Reviewer:** a fresh Claude subagent (Claude Code `reviewer` agent, Claude Opus 5.5, read-only,
no context from this session except the plan, the repository and the assignment text), on
2026-11-29, reviewing v0.1. Claude, not a classmate or a TA. 

**Its criticisms, and what Claude reviewed.**

| # | Criticism (short) | Checked how | Result | Change in v0.2 |
|---|---|---|---|---|
| C1 | Day 2 breaks: unchecked `missing` keys are not `listed`, so the W4 edge fails or they stay `missing` forever; reappearance is undefined | counted the saved Stripe lists: 768 IDs on 11-09 08:14, 779 on 11-11 01:26, **18 dropped** in 41 hours, more than `max_per_job_checks = 15` | confirmed | edge reads `listed ∪ missing`; definitions of new/relisted; oldest-missing first |
| C2 | O3 passes a false number: a number in `text` only had to equal *some* trace value; number words are skipped | read the v0.1 O3 row | confirmed | each number must equal its own claim's value; number words rejected; no free text |
| C3 | A watcher that ends in `memory_conflict` blocks O1, so the premortem demo has no report | read the v0.1 W7 → O1 row against the stop table | confirmed | W7 ends in `accepted` or a logged refusal; O1 waits for both processes |
| C4 | M3 refuses every write, because every write adds to the shared `sources` table | read v0.1 M3 and §1 | confirmed | `sources` add-only with content-hash IDs |
| C5 | v1 has no step, and the glob `2026-11-11T01-26-3*Z` matches the deliberate 404 board (9 bytes, not JSON) | listed the folders the glob matches | confirmed | S0 step with four files named; `E_validate` on them |
| C6 | Ashby `gone` is the same endpoint twice with no time gap; a same-day re-run would turn every `missing` into `gone` and overwrite raw files | read M4 and the W2 path | confirmed by reading (the ETag behaviour it mentions was not checked) | 20-hour minimum; raw write-once per run; Ashby gone labelled `single_source` |

It also said the matrix, the planted error, the premortem, the day-2 diff, the fresh-is-not-true
case and the injection test were not in the plan. v0.2 names where each one comes from (§3, §5,
O5, M5, M7). It flagged one assumption as unverified: that a closed Greenhouse posting gives 404 on
the per-job endpoint. That is checked by a probe before the first run, recorded below.

**The counterexample that changed the plan: C1.** Under v0.1, a posting that went `missing` on
day 1 and was not per-job checked (the budget allows 15; Stripe alone dropped 18 in 41 hours) would
be outside the set W4 was allowed to call `missing` on day 2. So it would either block the gh
watcher's write or be silently left `missing` forever, never re-checked and never counted as gone,
while the report kept a stale status for it. v0.2 changes the W4 edge, defines new and relisted,
and orders the per-job checks oldest first.

On 2026-12-06, I independently rechecked C1 against the saved Stripe board responses from
2026-11-09 and 2026-11-11. I used `jq '.jobs | length'` to count the jobs in each response,
then used `comm` on sorted ID lists to identify IDs present in the earlier response but absent
from the later one. I used `wc -l` only to count that `comm` output, which contained 18 IDs.

The result confirmed that 18 postings had disappeared between the two snapshots, while the per-job check budget was limited to 15 checks per watcher. I agree with C1 and the proposed fix. Under the original design, unchecked postings marked as `missing` could fall outside the set considered by W4 on the next run, potentially leaving them stuck as `missing` indefinitely. Expanding the W4 edge to include both `listed` and `missing` keys, defining `new` and `relisted` separately, and checking the oldest missing postings first addresses this issue. This ensures that previously missing postings can be re-evaluated across subsequent runs without incorrectly treating them as new postings.

**Probe of the unverified assumption (2026-11-30 00:46 UTC, before the first run; 13 public GETs
made by an ad-hoc `httpx` snippet run from the shell, not committed; its requests and results are
in `data/js4/probe/2026-11-29.json`).** Eight Stripe IDs that are off today's list (five dropped
between 11-09 and 11-11, three on the 11-11 list) all gave **404** on the per-job endpoint. The one
dropped ID that gave **200**, `6570259`, is back on today's list: a relisted posting, the case C1
asked to define. So a per-job 200 for a posting absent from the list leaves it `missing` (M4), and
404 is kept as the second signal. The probe also showed that `pay_transparency=true` on the
Greenhouse list adds `pay_input_ranges` (93 of Figma's 140 postings) and `includeCompensation=true`
on Ashby adds `compensation`, so W2 asks for both and K5 has a structured field to check against.

## 5. Premortem and the injection test

Written before the trigger: `docs/js4/PREMORTEM.md`.

## 6. Reopened decisions

Logged with their dates; the sections above keep their original text except where marked.

- **2026-11-30 00:46 UTC, before the first run — W2's request changed (a design change after
  v0.2, not logged at the time).** The probe (§4) showed that `pay_transparency=true` (Greenhouse)
  and `includeCompensation=true` (Ashby) add structured pay. W2 was built to request both, so K5
  had a source to check against. v0.2 did not name the URLs; this should have been a §8 row then.
  It was found by the second review below.
- **2026-11-30, second review (a fresh Claude reviewer agent, read-only; after day 1 — three statements in this plan did not match the code:**
  1. *Edge evidence:* §2 said every edge condition is checked by code and logged. It is not; §2
     now lists which are checked at run time and which only by construction and tests.
  2. *M5:* the rule says the report prints "remembered listed as of <time>, not re-checked". The
     report prints "memory said listed as of <time>" and a count of entries older than 24 hours,
     not that phrase. Behaviour (never calling such a posting live) holds; the wording does not.
  3. *Budgets:* `max_requests = 40` and `max_model_calls = 1` are not read by the code. They hold
     only by structure: two watchers × `max_requests_per_watcher = 20`, and one O2 call per run.
  None of these changed a run's result. Code was not changed before day 2, so day 2 runs the same
  code as day 1.
  - Decision: keep `max_per_job_checks = 15`. Day 1 left 170 Greenhouse postings unchecked, and day 2 left 175, so the backlog did not clear and may continue to grow. The limit applies in practice to the `gh` watcher because Ashby has no per-job endpoint on the allowed host. The `gh` watcher has a total request budget of 20, including two board-list requests. Keeping 15 per-job checks leaves room for the permitted list retries while staying within that budget. I accept that this means the backlog may persist or grow rather than being cleared quickly. However, W4 checks the oldest missing postings first, and unchecked postings remain `missing` rather than being incorrectly reported as live. I will keep the limit unchanged rather than increase it without revisiting the overall request budget. This decision applies to future runs; the TOML value remains unchanged, and both completed runs remain consistent with the plan.

## 8. Changes

| Version | Date | What changed and why |
|---|---|---|
| v0.1 | 2026-11-29 | First version, before any JS4 code or run. |
| v0.2 | 2026-11-29 | The review in §4: C1–C6 fixed; S0 seed step; O5 day diff; claims and checks named in the evidence matrix; planted error and premortem located. The memory store, the plan checker and the checks module were started while the review ran, before v0.2; no JS4 run happened before this version. |
