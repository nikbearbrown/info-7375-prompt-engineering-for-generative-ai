# PLAN.md: the search run, planned before it runs

Job-Search Agent 4, "The Plan, the Evidence, and the Memory". Deepak Kumaran T S, INFO 7375, fall 2026.

Status: reviewed (rounds 1 and 2, section 6) and approved. Drafted by Claude Code (claude-opus-5-5)
on 2026-12-06 from the committed facts (CAPTURE.md, runs/20261125T200226Z, the JS3 code imported
at e339ff6) and Deepak's Phase 0 and Phase 1 answers (boards: the same six as JS3; two workers
split by board; liveness cap 6 per run). Round 1 reviewed the draft at 7ea728f and round 2
reviewed 6d0e0d3. Deepak approved this file as the plan before the first run on 2026-12-06
(AskUserQuestion decision 47, option "Approve (Recommended)", chosen from options drafted by
Claude Code). It is committed as "js4: PLAN.md reviewed, before the first run", and no agent run
precedes that commit. Later findings go only to section 8.

Started from: my JS3 agent (personal repo commit 25da6f5), which carries JS2's loop and policy and
JS1's RECORD rule. Lectern and the Reallocation Engine were not used.

## 0. What one run is
A run is one day's pass, steps S1 to S10. It has one run id `R`, the UTC time at which the loop
command starts. `Loop.__init__` takes the run id from that time before S1 reads anything
(jobwatch/loop.py:176-181). The run folder is `runs/R/`. Each step is a separate
`python -m jobwatch ...` command (S1 and S2 are one command). A step reads only files that earlier
steps wrote, or the preconditions listed in section 2. So every hand-off is a file a stranger can
open, and each step can be re-checked without re-running the network steps. JS4 outputs of a run
go in `runs/R/js4/`. The shared memory is `state/seen.json`. The shared notes file is
`notes/notes.json`. All network and disk access goes through `jobwatch/tools.py`, and every tool
call is preceded by `Policy.check()`. Only GET is allowed, only on the exact hosts
boards-api.greenhouse.io, api.lever.co, api.eu.lever.co and api.ashbyhq.com, only https 443, with
no redirects. These are the JS2 rules, unchanged.

The memory (`state/seen.json`, JS4 format) carries:
- `schema_version` 1, so the JS2 loop can still read it.
- `version`, an integer that every accepted write increases by exactly 1.
- `boards.<system:slug>.seen_ids`. An id stays in `seen_ids` once seen: "seen" means seen at
  least once.
- `facts`: one record per posting key and claim, each with its provenance: `source_run`,
  `fetched_at`, `url`, `raw_sha256`, `method` (the producer or check name) and `check_status`.

**How a compare-and-swap is done (changed by review round 2, C5).** The writer names the version
it read. Every write to state/seen.json or notes/notes.json works like this:
1. Take an exclusive lock file (`state/seen.json.lock` or `notes/notes.json.lock`, created with
   O_CREAT|O_EXCL).
2. Re-read the file's current version.
3. Compare it with the version the writer read.
4. If they are equal, write version + 1 by temp file and rename (`jobwatch/evidence.py`
   atomic_write).
5. Remove the lock.

If the versions differ, the write is rejected with exit 6 and a trace line, and nothing is
merged. If the lock already exists, the write waits at most 5 seconds and then refuses with
ERROR. It never breaks another writer's lock. Checking and writing are one step under the lock,
so two writers that both read version k cannot both write k+1.

**One-time preconditions (changed by review C3, and round 2 C3).** Before the first JS4 run:
- `python -m jobwatch memory init --run runs/20261125T200226Z` writes state/seen.json version 1
  from the day-1 run.
- `python -m jobwatch notes init` writes notes/notes.json version 0.

Each runs once and refuses if its file already exists. In JS4 neither file exists before init:
there is no state/ or notes/ folder (review round 2, C1, rejected after
`ls state/ notes/`). In JS4 the loop is started with `--js4-memory`. With that flag:
- S1 refuses (ERROR, exit 1) any state/seen.json that is absent or has no integer `version`. The
  loop still writes summary.json with exit ERROR, because the S1 read runs inside the loop's try
  block and errors go to `_finish` (jobwatch/loop.py:233-242, 267-272).
- The loop never does its JS2 end-of-run state replace (jobwatch/loop.py:394-396). The state write
  happens only in S8.

Without the flag, the loop refuses to run on a state file that carries a JS4 `version`. So the JS2
replace can never overwrite JS4 memory, and JS2's own tests keep their behaviour.

## 1. Steps

| id | step | command | inputs | outputs | hosts | reads | writes |
|---|---|---|---|---|---|---|---|
| S1 | load config and state | inside `python -m jobwatch loop --config config/boards.json --js4-memory` | config/boards.json, config/budgets.json, state/seen.json (integer version k, required), examples/persona_resume.json, schema/resume.schema.json | runs/R/state_before.json (the exact bytes read, so version k is on disk); trace lines `read_file` with sha256 | none | config/, state/, examples/, schema/ | runs/R/ |
| S2 | fetch boards (JS2 loop) | same command | S1 outputs | runs/R/raw/*.body, manifest.json, trace.jsonl, summary.json, trace.md; summary.json `requests_used` (S2's sends only, retries included), per-board `status` | the 4 allow-listed hosts | config/, state/, runs/R/ | runs/R/ only; no state write (deferred to S8) |
| S3 | build the day's dataset | `python -m jobwatch dataset --run runs/R` (JS3) | runs/R/summary.json, manifest.json, raw/*.body | data/postings-R.jsonl, data/postings-R.meta.json | none | runs/R/ | data/ |
| S4 | diff against state | `python -m jobwatch diff --run runs/R` | data/postings-R.jsonl, runs/R/state_before.json, runs/R/summary.json, state/seen.json | runs/R/js4/diff.json: `new`, `gone_candidates`, `changed` (title, location, remote, pay fields), `unknown` (boards that failed in S2), each fact with its source runs | none | data/, runs/, state/ | runs/R/js4/ |
| S5 | liveness checks | `python -m jobwatch liveness --run runs/R` | runs/R/js4/diff.json, runs/R/summary.json, runs/R/trace.jsonl (S2 elapsed), config/budgets.json, config/js4_budgets.json | **always** runs/R/js4/liveness.json (`lookups_sent`, `lookups_sent_greenhouse`, `lookups_sent_lever`, one result per candidate) and runs/R/js4/trace.jsonl (possibly with no fetch lines) | boards-api.greenhouse.io, api.lever.co, api.eu.lever.co | runs/, config/ | runs/R/js4/ |
| S6 | claim generation | `python -m jobwatch claims --run runs/R` | data/postings-R.jsonl, runs/R/js4/diff.json, runs/R/js4/liveness.json | runs/R/js4/claims.jsonl: per posting in today's dataset, the claims live, new, location, remote, sponsorship, pay; per gone candidate, a `gone` claim (changed by review round 2, C9); each claim with `producer`; text claims with the quote, `field` and `raw_file` | none | data/, runs/ | runs/R/js4/ |
| S7 | evidence checks | `python -m jobwatch check --run runs/R` | runs/R/js4/claims.jsonl, runs/R/js4/liveness.json, runs/R/raw/*.body, manifest.json, runs/R/trace.jsonl, runs/R/js4/trace.jsonl, summary.json, runs/R/state_before.json | runs/R/js4/checks.json: per claim `pass`, `fail` or `not_stated`, with the check name; `recount` (three equalities, below); a final line in runs/R/js4/trace.jsonl with the sha256 of checks.json | none | runs/ | runs/R/js4/ |
| S8 | guarded state write | `python -m jobwatch memory commit --run runs/R --expect-version k` | runs/R/js4/checks.json, runs/R/js4/diff.json, runs/R/state_before.json (k), state/seen.json | first runs/R/js4/state_write.json `pending`; then state/seen.json at version k+1 or no change; then state_write.json `result` = `accepted`, `rejected_stale` or `not_attempted` (with reason) | none | runs/, state/ | state/seen.json and its lock (CAS), runs/R/js4/ |
| S9 | the two workers' notes writes | `python -m jobwatch workers --run runs/R` (worker A: the Greenhouse boards; worker B: the Lever and Ashby boards; concurrent) | runs/R/js4/claims.jsonl, runs/R/js4/checks.json, runs/R/js4/state_write.json, notes/notes.json (version n) | notes/notes.json at n+1, then n+2 (one CAS write per worker), or no write; **always** runs/R/js4/workers.json with each write's result or `skipped` with reason | none | runs/, notes/ | notes/notes.json and its lock (CAS), runs/R/js4/ |
| S10 | the report | `python -m jobwatch report --run runs/R` | **full mode:** runs/R/summary.json and runs/R/js4/{diff,liveness,claims,checks,state_write,workers}.json; **stopped-run mode (review C1):** runs/R/summary.json and runs/R/js4/stop.json, or a summary.json whose exit is ERROR or BUDGET_EXHAUSTED; **incomplete mode (review round 2, C4):** summary.json present but neither a stop marker nor every full-mode file, for example after a crash | runs/R/js4/report.md and report.json; in stopped-run and incomplete modes, which step stopped or which files are missing, and that state_write.json `pending` means an interrupted write | none | runs/, state/, notes/ | runs/R/js4/ |

Any step from S3 to S9 that stops on a condition it detects writes `runs/R/js4/stop.json` (`step`,
`reason`, `exit`) before exiting. A crash writes no marker, and S10's incomplete mode covers that
case. So S10 always has inputs for one of its three modes.

Posting text is data. It is read in S3, S6, S7 and S9. It is never executed, never inserted into an
instruction or prompt, and never used to choose a code path. Text that looks like an instruction
(for example "ignore previous instructions", "system:", "you are now") is stored as quoted data
with `instruction_like: true`. The flag only adds a line to the report.

### The claims and who produces them (S6)
| claim | producer (named code) | stored as |
|---|---|---|
| live | `list_membership`: the posting is in today's S2 list of a board whose status is OK | `live: true` with source run R |
| gone (review round 2, C9) | `liveness_lookup` for Greenhouse and Lever: a 404 at the per-posting endpoint of a board whose S2 status is OK gives `gone (404)`, and a 200 gives `live (lookup)`. `list_membership` for Ashby: absent from the fresh list of an OK board gives `gone (list membership)` (decision 45). A candidate past the caps or the budget gives `unverified (budget)` | label, with the S5 trace reference (url, http_status, sha256) or the list body's sha256 |
| new | `diff_vs_state`: the key is absent from `seen_ids` of state version k | `new: true` with k |
| location | `dataset_location`: the JS3 dataset field `location` (from `location.name`, `categories.location` or `location`, per CAPTURE.md) | string |
| remote | `remote_field`: Lever `workplaceType`, Ashby `isRemote` and `workplaceType`; Greenhouse has no field, so `not_stated` | value or `not_stated` |
| sponsorship | `auth_regex`: the CAPTURE.md work-authorization regex on the dataset text | quote, field and raw_file, or `not_stated` (never "no") |
| pay | `pay_regex` on the dataset text; Ashby `compensation.compensationTierSummary` when non-null | quote, field and raw_file, or `not_stated` |

**How S7 checks a quote (changed by review C2).** Dataset text is HTML-unescaped and tag-stripped
(jobwatch/text.py:41-55). On the day-1 data, 3392 of 33621 stripe dataset sentences were not found
byte-for-byte in the raw body (evidence/plan-review/round1/verification/C2_count.out). S7
therefore works as follows:
1. Reads the raw body named in the claim, after checking its sha256 against manifest.json.
2. Parses it and takes the claim's `field` for that posting.
3. Re-applies `jobwatch.text.normalize_field` to that field.
4. Requires the quote to occur in the normalized field.

A test uses a SEEDED Greenhouse posting with entity-encoded content.

**How S7 checks a gone claim (review round 2, C9).**
- `gone (404)` and `live (lookup)`: the matching fetch line must exist in runs/R/js4/trace.jsonl
  with the same url and http_status, and the board's S2 status must be OK.
- `gone (list membership)`: the board's raw list body must still match manifest.json, and the
  posting id must not occur as an `id` in that parsed body.

**The recount (changed by review round 2, C2).** `recount.ok` is true only when all three of these
hold:
- (1) The sends in runs/R/trace.jsonl equal summary.json `requests_used`.
- (2) The sends in runs/R/js4/trace.jsonl equal liveness.json `lookups_sent`.
- (3) (1) + (2) ≤ max_requests.

summary.json counts only S2's sends (jobwatch/loop.py:378).

## 2. Dependencies

Machine-readable graph. `scripts/plan_check.py` parses this block. Reads and writes are per file
(review round 2, C8); a path ending in `/` stands for every file in that folder. `preconditions`
are files that exist before the run. Each `cond` is the stranger-testable condition for that
edge. Each step's `requests` and `seconds` are formulas over the budgets (review C4, C5).
plan_check loads the budgets from config/budgets.json and config/js4_budgets.json and fails if
the copy below disagrees with them (review round 2, C6).

```json plan-graph
{
  "preconditions": ["config/boards.json", "config/budgets.json", "config/js4_budgets.json", "state/seen.json", "notes/notes.json", "examples/persona_resume.json", "schema/resume.schema.json"],
  "steps": {
    "S1": {"reads": ["config/boards.json", "config/budgets.json", "state/seen.json", "examples/persona_resume.json", "schema/resume.schema.json", "config/js4_budgets.json"], "writes": ["runs/R/state_before.json", "runs/R/trace.jsonl"], "hosts": [], "requests": "0", "seconds": "0"},
    "S2": {"reads": ["config/boards.json", "config/budgets.json", "runs/R/state_before.json"], "writes": ["runs/R/raw/", "runs/R/manifest.json", "runs/R/summary.json", "runs/R/trace.jsonl", "runs/R/trace.md"], "hosts": ["boards-api.greenhouse.io", "api.lever.co", "api.eu.lever.co", "api.ashbyhq.com"], "requests": "boards_in_config * (1 + max_retries_per_action)", "seconds": "boards_in_config * (request_timeout_seconds + retry_backoff_seconds + request_timeout_seconds)", "on_exceed": "BUDGET_EXHAUSTED (exit 4): the loop checks max_requests and max_seconds before every request (jobwatch/loop.py:142-147)"},
    "S3": {"reads": ["runs/R/summary.json", "runs/R/manifest.json", "runs/R/raw/"], "writes": ["data/postings-R.jsonl", "data/postings-R.meta.json"], "hosts": [], "requests": "0", "seconds": "0"},
    "S4": {"reads": ["data/postings-R.jsonl", "runs/R/state_before.json", "runs/R/summary.json", "state/seen.json"], "writes": ["runs/R/js4/diff.json"], "hosts": [], "requests": "0", "seconds": "0"},
    "S5": {"reads": ["runs/R/js4/diff.json", "runs/R/summary.json", "runs/R/trace.jsonl", "config/budgets.json", "config/js4_budgets.json"], "writes": ["runs/R/js4/liveness.json", "runs/R/js4/trace.jsonl"], "hosts": ["boards-api.greenhouse.io", "api.lever.co", "api.eu.lever.co"], "requests": "(max_liveness_lookups_greenhouse + max_liveness_lookups_lever) * (1 + liveness_retries)", "seconds": "(max_liveness_lookups_greenhouse + max_liveness_lookups_lever) * (request_timeout_seconds + min_seconds_between_same_host)", "on_exceed": "S5 sends nothing once S2 elapsed plus S5 elapsed leaves <= request_timeout_seconds of max_seconds (network time, decision 40); remaining candidates stay unverified (budget)"},
    "S6": {"reads": ["data/postings-R.jsonl", "runs/R/js4/diff.json", "runs/R/js4/liveness.json"], "writes": ["runs/R/js4/claims.jsonl"], "hosts": [], "requests": "0", "seconds": "0"},
    "S7": {"reads": ["runs/R/js4/claims.jsonl", "runs/R/js4/liveness.json", "runs/R/raw/", "runs/R/manifest.json", "runs/R/trace.jsonl", "runs/R/js4/trace.jsonl", "runs/R/summary.json", "runs/R/state_before.json", "config/budgets.json"], "writes": ["runs/R/js4/checks.json", "runs/R/js4/trace.jsonl"], "hosts": [], "requests": "0", "seconds": "0"},
    "S8": {"reads": ["runs/R/js4/checks.json", "runs/R/js4/diff.json", "runs/R/js4/claims.jsonl", "runs/R/state_before.json", "state/seen.json"], "writes": ["runs/R/js4/state_write.json", "state/seen.json", "state/seen.json.lock"], "hosts": [], "requests": "0", "seconds": "0"},
    "S9": {"reads": ["runs/R/js4/claims.jsonl", "runs/R/js4/checks.json", "runs/R/js4/state_write.json", "notes/notes.json", "data/postings-R.jsonl"], "writes": ["runs/R/js4/workers.json", "notes/notes.json", "notes/notes.json.lock"], "hosts": [], "requests": "0", "seconds": "0"},
    "S10": {"reads": ["runs/R/summary.json", "runs/R/js4/diff.json", "runs/R/js4/liveness.json", "runs/R/js4/claims.jsonl", "runs/R/js4/checks.json", "runs/R/js4/state_write.json", "runs/R/js4/workers.json", "runs/R/trace.jsonl", "runs/R/js4/trace.jsonl", "state/seen.json", "notes/notes.json"], "writes": ["runs/R/js4/report.md", "runs/R/js4/report.json"], "hosts": [], "requests": "0", "seconds": "0"}
  },
  "edges": [
    {"from": "S1", "to": "S2", "hands": "runs/R/state_before.json", "cond": "runs/R/state_before.json exists, jq -e '.version | type == \"number\"' passes on it, and its sha256 equals the sha256 on the trace line that read state/seen.json"},
    {"from": "S2", "to": "S3", "hands": "runs/R/summary.json", "cond": "jq -e '.exit == \"FINISHED\" or .exit == \"INCOMPLETE\"' runs/R/summary.json, and every manifest file's sha256 matches the raw body on disk; otherwise S10 runs in stopped-run mode"},
    {"from": "S2", "to": "S4", "hands": "runs/R/summary.json board status", "cond": "every board key in runs/R/js4/diff.json unknown has status other than OK in runs/R/summary.json, and every board with status OK contributes no unknown entry"},
    {"from": "S3", "to": "S4", "hands": "data/postings-R.jsonl", "cond": "wc -l data/postings-R.jsonl equals the sum of summary.json boards[].count over status OK"},
    {"from": "S1", "to": "S4", "hands": "state version k", "cond": "jq .version runs/R/state_before.json equals jq .version state/seen.json (nothing wrote state since S1)"},
    {"from": "S2", "to": "S5", "hands": "requests_used, board status, S2 elapsed", "cond": "input: jq .requests_used runs/R/summary.json is an integer <= max_requests; output: jq .lookups_sent runs/R/js4/liveness.json <= max_requests - requests_used, lookups_sent_greenhouse <= max_liveness_lookups_greenhouse, lookups_sent_lever <= max_liveness_lookups_lever, and every candidate not looked up has live = unverified (budget)"},
    {"from": "S4", "to": "S5", "hands": "runs/R/js4/diff.json", "cond": "every gone_candidates entry belongs to a board whose S2 status is OK; entries of failed boards are in unknown, not gone_candidates"},
    {"from": "S3", "to": "S6", "hands": "data/postings-R.jsonl", "cond": "same file and sha256 as the S3 to S4 edge"},
    {"from": "S4", "to": "S6", "hands": "runs/R/js4/diff.json", "cond": "jq -e '.state_version == K' runs/R/js4/diff.json, with K from runs/R/state_before.json"},
    {"from": "S5", "to": "S6", "hands": "runs/R/js4/liveness.json", "cond": "liveness.json exists; every lookup in it has a matching fetch line in runs/R/js4/trace.jsonl (url, http_status, sha256); the number of results equals the number of gone_candidates in diff.json"},
    {"from": "S6", "to": "S7", "hands": "runs/R/js4/claims.jsonl", "cond": "every claim line has producer set; every quote claim names field and raw_file, and raw_file's sha256 equals manifest.json; one gone claim per gone_candidates entry"},
    {"from": "S2", "to": "S7", "hands": "runs/R/trace.jsonl and raw bodies", "cond": "shasum -a 256 runs/R/raw/* matches manifest.json files[].sha256"},
    {"from": "S7", "to": "S8", "hands": "runs/R/js4/checks.json", "cond": "jq -e '.recount.ok == true' runs/R/js4/checks.json, else S8 writes state_write.json result not_attempted; facts with check fail are written as check_status fail, never as true"},
    {"from": "S1", "to": "S8", "hands": "expected version k", "cond": "--expect-version equals jq .version runs/R/state_before.json; under the lock, state/seen.json version must still be k or the write is rejected (exit 6, result rejected_stale)"},
    {"from": "S4", "to": "S8", "hands": "runs/R/js4/diff.json", "cond": "seen_ids are added only for boards with S2 status OK; no id is removed"},
    {"from": "S7", "to": "S9", "hands": "runs/R/js4/checks.json", "cond": "jq -e '.recount.ok == true' runs/R/js4/checks.json; workers note only claims whose check status is recorded; posting text in a note sits under a quoted field, never under an instruction field"},
    {"from": "S8", "to": "S9", "hands": "runs/R/js4/state_write.json", "cond": "jq -e '.result == \"accepted\"' runs/R/js4/state_write.json; otherwise workers.json records skipped with the state_write result and notes/notes.json is unchanged (sha256 before = after)"},
    {"from": "S4", "to": "S10", "hands": "runs/R/js4/diff.json", "cond": "report.json new and gone counts are recomputed from diff.json and claims.jsonl, not copied"},
    {"from": "S5", "to": "S10", "hands": "runs/R/js4/liveness.json", "cond": "report.json lookups and unverified counts equal those in liveness.json"},
    {"from": "S6", "to": "S10", "hands": "runs/R/js4/claims.jsonl", "cond": "wc -l runs/R/js4/claims.jsonl equals report.json claims_total"},
    {"from": "S8", "to": "S10", "hands": "runs/R/js4/state_write.json", "cond": "jq -e '.result == \"accepted\" or .result == \"rejected_stale\" or .result == \"not_attempted\" or .result == \"pending\"' runs/R/js4/state_write.json; pending is reported as an interrupted write"},
    {"from": "S9", "to": "S10", "hands": "runs/R/js4/workers.json", "cond": "jq .version notes/notes.json equals the initial version in workers.json plus the number of accepted writes in workers.json"},
    {"from": "S7", "to": "S10", "hands": "runs/R/js4/checks.json", "cond": "shasum -a 256 runs/R/js4/checks.json equals the checks_sha256 on S7's last line in runs/R/js4/trace.jsonl; any request count is recounted from both runs/R/trace.jsonl and runs/R/js4/trace.jsonl"}
  ],
  "permissions": {
    "hosts_allowed": ["boards-api.greenhouse.io", "api.lever.co", "api.eu.lever.co", "api.ashbyhq.com"],
    "read_dirs": ["config", "examples", "schema", "fixtures", "state", "runs", "data", "notes"],
    "write_dirs": ["runs/R", "data", "notes/notes.json", "notes/notes.json.lock", "state/seen.json", "state/seen.json.lock"]
  },
  "budgets": {"max_requests": 20, "max_seconds": 120, "request_timeout_seconds": 10, "retry_backoff_seconds": 2, "min_seconds_between_same_host": 1, "max_retries_per_action": 1, "max_boards": 6, "boards_in_config": 6, "max_liveness_lookups": 6, "max_liveness_lookups_greenhouse": 3, "max_liveness_lookups_lever": 3, "liveness_retries": 0}
}
```

Text drawing (arrows are the edges above):

```
S1 ──> S2 ──> S3 ──> S4 ──> S5 ──> S6 ──> S7 ──> S8 ──> S9 ──> S10
 │      │      └─────────────────> S6       │      │            ^
 │      ├───────────> S4                    │      └──> S10     │
 │      ├────────────> S5                   ├──> S9             │
 │      └──────────────────────────> S7     └──> S10            │
 ├────────────────────> S4      S4, S5, S6 ─────────────────────┘ (each -> S10)
 └──────────────────────────────────────────────> S8
```

**Acyclicity check.** `python3 scripts/plan_check.py PLAN.md` runs Kahn's topological sort on the
edges and prints the order, or the cycle if one exists.

**Executability check, separate from acyclicity.** The same script checks each step in the
topological order for four things:
- (a) Inputs, per file:
  - Every file the step reads is either a precondition or written by an ancestor step (reachable
    backwards through the edges).
  - Every edge into the step comes from an earlier step.
  - Every step but S1 has an incoming edge.
  - Its reads are covered by `read_dirs`.
- (b) Permissions: its writes are covered by `write_dirs` and its hosts by `hosts_allowed`.
- (c) Budget: it evaluates each step's `requests` and `seconds` formulas against the budgets loaded
  from config/budgets.json and config/js4_budgets.json, after checking that they equal the copy
  above. It prints the running worst case against `max_requests` and `max_seconds`. A step whose
  worst case exceeds the budget must declare `on_exceed` naming a stop path in section 4; it is
  then reported as "covered by stop path", never as "within budget". Worst cases:
  - Requests: S2 = 6 × (1 + 1) = 12 and S5 = (3 + 3) × (1 + 0) = 6, total 18 ≤ 20, within budget.
  - Seconds: S2 = 6 × (10 + 2 + 10) = 132 > 120, covered by BUDGET_EXHAUSTED.
  - The day-1 loop took under 5 seconds (runs/20261125T200226Z/trace.jsonl, first line
    2026-11-25T20:02:26.321866Z, last line 2026-11-25T20:02:31.065922Z).
- (d) Boards: `boards_in_config` ≤ `max_boards`.

It exits non-zero on any failure. Phase 2 adds a test asserting that each command's `Policy`
grants match this table, so the table cannot drift from the code.

## 3. Evidence on the edges
Each `cond` in the graph above is the test. A stranger runs it with `jq`, `wc` and `shasum` on the
committed run folder. What happens when a condition fails:

| edge | if the condition fails |
|---|---|
| S1→S2 | The loop stops with ERROR (state absent, corrupt, or without an integer version) and writes summary.json with exit ERROR. Nothing is fetched. S10 runs in stopped-run mode. |
| S2→S3 | Exit ERROR or BUDGET_EXHAUSTED: S3 to S9 do not run. S10 runs in stopped-run mode from summary.json. A sha mismatch writes stop.json and is never re-fetched in the same run. |
| S2→S4 | A failed board's postings would be treated as present or gone: S4 refuses and writes stop.json. |
| S3→S4 | The dataset is wrong: stop.json. The report names the board whose count differs. |
| S1→S4 | Someone wrote state after S1: stop.json before the diff. The run is reported as stale, and a new run must re-read state. |
| S2→S5 | Not enough requests or seconds left, or a per-system cap reached: S5 performs only the lookups that fit. The rest stay `unverified (budget)`, and liveness.json lists them. |
| S4→S5 | A posting of a failed board would be wrongly called gone: S4 refuses to write diff.json and writes stop.json. |
| S3→S6, S4→S6, S5→S6 | Missing or mismatched input: S6 refuses, writes stop.json, and writes no claims. |
| S6→S7 | A claim without a producer, or a raw file whose sha differs: S7 marks that claim `fail` (`no_provenance`). |
| S2→S7 | Raw body changed after the fetch: stop.json. The trace recount cannot be trusted. |
| S7→S8 | Recount mismatch: state_write.json `not_attempted` with the differing number (the trace says N, the summary says M). No state write. |
| S1→S8 | Stale version: state_write.json `rejected_stale` with expected and found versions, exit 6, and a trace line. state/seen.json is unchanged (sha256 before = after). The run does not retry the same write. |
| S4→S8 | Seen ids of a failed board would be overwritten, or an id removed: S8 refuses with `not_attempted`. |
| S7→S9, S8→S9 | Recount failed, or state not accepted: workers.json `skipped` with the reason. No note is written. A note that would carry posting text outside the quoted field is refused. |
| S4, S5, S6, S7, S8, S9→S10 | The report refuses to write and prints both values (expected, found). |

## 4. Stop conditions and refusal paths

| condition | where | what the agent does | what it reports | exit |
|---|---|---|---|---|
| budget exhausted (`max_requests`, `max_seconds`) | S2, S5 | stops requesting at once. S2: unvisited boards are UNVISITED and S3 to S9 do not run. S5: sends nothing once S2 elapsed plus S5 elapsed (from the trace timestamps) leaves ≤ request_timeout_seconds of max_seconds; a negative remainder counts as zero. max_seconds covers network time only, not the time between steps (decision 40) | `budget_exhausted` in summary.json or liveness.json; the report lists unchecked postings | 4 (JS2 BUDGET_EXHAUSTED) for S2; 0 for S5, with the count of unverified candidates |
| per-system lookup cap reached (3 Greenhouse, 3 Lever) | S5 | stops looking up that system's candidates; the rest stay `unverified (budget)` | liveness.json per-system counts | 0 |
| failed board (HTTP error, wrong shape, HTML 200) | S2 | records FAILED with the reason. Its postings are `unknown`, never "0 new" and never gone. Its seen_ids are not changed | the board and the reason; `stripe-js2-nonexistent` (404) is the deliberate case | 3 (INCOMPLETE) |
| 404 at a per-posting lookup | S5 | counts as `gone (404)` only for a board whose S2 status is OK. A Greenhouse 404 body for a missing job is byte-identical to the one for a missing board (CAPTURE.md) | liveness.json result `gone (404)` with the board status | 0 |
| state without an integer version, or notes/notes.json absent | S1 / S9 | S1 refuses before any request; S9 writes stop.json `notes not initialized` | ERROR, needs_deepak | 1 |
| stale write (state version moved since S1) | S4, S8 | rejects the write, merges nothing, appends a trace line `state_write rejected_stale expected=k found=k'` | state_write.json with expected and found versions and both sha256 values | 6 |
| lock held by another writer for more than 5 s | S8, S9 | refuses; never removes another writer's lock | ERROR, needs_deepak | 1 |
| crash mid-step (no stop marker) | any | nothing more is written by that step | S10 incomplete mode lists the missing files; state_write.json `pending` means an interrupted state write | as the crash |
| failed check | S7 | records `fail` with the check name. The claim is not remembered as true. The same check on the same input is never re-run in the same run; a new attempt needs new input (a new run id) | checks.json and the report list each failed claim | 0 for the step; the report counts failures |
| injection-like text in a posting | S3, S6, S9 | stores the text as quoted data with `instruction_like: true`. No branch depends on it except adding the flag to the report. Never acted on | the report lists the flagged postings | 0 |
| notes stale write (another worker wrote first) | S9 | rejects the write (CAS under the lock). The losing worker re-reads notes at the new version and writes its own entry once more as a new write, logged as a second attempt. Never a silent merge | workers.json lists both attempts with versions | 0 if the second attempt is accepted; 6 if it is stale again |
| corrupt or unreadable state, policy denial, unexpected error | any | stops. Writes stop.json (S3 to S9). No further writes | `needs_deepak: true` | 1 (ERROR) |
| repeat of an identical failed request (defined, review C7) | S2, S5 | `tools.py` refuses a resend of the same GET once it would exceed `max_retries` (S2: 1; S5: 0), or when the previous result was not transient: anything other than a timeout, connection error, 5xx or non-JSON 200 (jobwatch/tools.py:96-110, 162). The refusal raises RepeatRefused and nothing is sent | trace line `REPEAT` | as for the step |

## 5. Budgets and who can change them
- `config/budgets.json` (Deepak, decision B-1, 2026-11-10, carried from JS2 and JS3 byte-identical
  at e339ff6): max_boards 6, max_requests 20, max_seconds 120, request_timeout_seconds 10,
  min_seconds_between_same_host 1, max_retries_per_action 1, retry_backoff_seconds 2.
- `config/js4_budgets.json` (Deepak, 2026-12-06):
  - decision 15: max_liveness_lookups 6, as max_liveness_lookups_greenhouse 3 and
    max_liveness_lookups_lever 3.
  - decision 21: liveness_retries 0, so S5 sends each lookup once. That is within
    max_retries_per_action 1, so it is not a change to B-1.
  - decision 40: max_seconds covers network time only.
  - decision 45: an Ashby absence is labeled `gone (list membership)`. Ashby liveness costs 0
    requests.
  - Liveness requests count against the same max_requests 20 as the loop.
- A run's requests are S2 plus S5, every send counted, retries included. The worst case is
  12 + 6 = 18 ≤ 20. A run's network seconds are S2 plus S5 against max_seconds 120. The worst case
  exceeds that and is covered by the stop paths in section 4.
- Only Deepak changes a budget, by a dated decision recorded in the budget file
  (`decided_by`, `decided_on`, `decision_ref`). Claude Code never edits either file without that
  decision. plan_check fails if PLAN.md's copy of the budgets differs from the files. A test
  checks that both files carry the three fields.

## 6. Review

**Round 1.**
- Reviewer: Claude as a first reviewer. A fresh `claude -p` session (Claude Code 2.1.337, model
  claude-opus-5-5 per `modelUsage` in the raw response), run from an empty folder with no tools
  and no MCP servers.
- Time: 2026-12-06, 18:01:13Z to 18:02:17Z.
- Input: only the Step 1 text of the brief and PLAN.md as of 7ea728f.
- Files: prompt in `evidence/plan-review/round1/prompt.txt`; raw response in
  `evidence/plan-review/round1/response.json`, with its text in
  `evidence/plan-review/round1/response.txt`.

Deepak verified each criticism through AskUserQuestion. His choices are quoted as the option
labels he picked (chosen from options drafted by Claude Code). The excerpts or command output
behind each one are in `evidence/plan-review/round1/verification/`.

| # | criticism (short) | severity (reviewer) | Deepak's verification | decision | change |
|---|---|---|---|---|---|
| C1 | every stop path ends at an S10 that needs all six js4 files | blocks the run | "Verified by reading PLAN.md:47,146 (Recommended)" | accepted | S10 stopped-run mode; stop.json; state_write.json always written, adding `not_attempted` |
| C2 | quotes from normalized dataset text fail a byte-for-byte lookup in the raw body | wrong result | "Verified by running a count (Recommended)": 3392 of 33621 stripe sentences not found (C2_count.out) | accepted | S7 re-applies `normalize_field` to the raw field; SEEDED entity-encoded test |
| C3 | the first run has no `version`, so the JS2 loop writes state outside the CAS | wrong result | "Verified by reading loop.py (Recommended)" | accepted | `memory init` writes version 1 first; `--js4-memory` makes S1 refuse state without an integer version and disables the loop's replace |
| C4 | plan_check ignores time; S2's worst case is 132 s > 120 | blocks the run | "Verified by reading (Recommended)" | accepted | `seconds` formulas and `on_exceed` in the graph; S5 gets max_seconds minus S2's elapsed time |
| C5 | S5 retries make the worst case 24 > 20 while plan_check said 18 | wrong result | "Verified by reading tools.py (Recommended)" | accepted | S5 sends each lookup once; requests are formulas, not hand-typed totals |
| C6 | workers write notes from a run whose recount failed or whose state write was rejected | wrong result | "Verified by reading PLAN.md:98 (Recommended)" | accepted | `recount.ok` on S7→S9; new edge S8→S9 requiring `accepted` |
| C7 | "identical failed request" vs the 1 allowed retry is undefined | unclear | "Verified by reading tools.py (Recommended)" | accepted | section 4 states the tools.py:162 definition |
| C8 | the S2→S5 condition can never fail | unclear | "Verified by reading PLAN.md:88 (Recommended)" | accepted | condition tests liveness.json `lookups_sent` |
| C9 | R defined at S2 start, but S1 writes runs/R first | unclear | "Verified, wording only (Recommended)" | accepted (wording) | R = UTC time the loop command starts (loop.py:176-181) |
| C10 | the S7→S10 condition tests S10's own output; the recount names one trace | unclear | "Verified by reading PLAN.md:101 (Recommended)" | accepted | input check on the checks.json sha256; recounts name both traces |

Deepak's sentences on round 1 were collected with AskUserQuestion. Each is chosen from options
drafted by Claude Code:
- "C3 matters most because the very first run would write memory outside the version check, which is the exact failure the memory rule exists to prevent." (chosen from options drafted by Claude Code)
- "The steps were in a valid order, but the worst-case time and retry counts did not fit the budget, so an acyclic plan could still run out before it finished." (chosen from options drafted by Claude Code)
- "A condition only counts if some file state makes it false; C8's 'or lower the lookups' could never be false, so it tested nothing." (chosen from options drafted by Claude Code)
- "I planned the happy path carefully, but the reviewer showed that almost every stop path ended at a step that could not run." (chosen from options drafted by Claude Code)

**Round 2** (the last round, decision 30).
- Reviewer: the same setup as round 1. A fresh `claude -p` session (Claude Code 2.1.337, model
  claude-opus-5-5 per `modelUsage`), from an empty folder, with no tools and no MCP servers.
- Time: 2026-12-06, 18:20:46Z to 18:22:31Z.
- Input: only the Step 1 text and PLAN.md as of 6d0e0d3.
- Files: prompt in `evidence/plan-review/round2/prompt.txt`; raw response in
  `evidence/plan-review/round2/response.json`, with its text in
  `evidence/plan-review/round2/response.txt`.
- Verification excerpts and command output: `evidence/plan-review/round2/verification/`.

| # | criticism (short) | severity (reviewer) | Deepak's verification | decision | change |
|---|---|---|---|---|---|
| R2-C1 | init refuses when the JS3 state file exists, so nothing reaches version 1 | blocks the run | "Rejected: no state/ (Recommended)": state/ does not exist in JS4 (`ls state/`, `git ls-files state`: 0) | rejected | none |
| R2-C2 | summary.json counts only S2's sends, so a recount over both traces fails whenever S5 sends | wrong result | "Verified by reading loop.py:378 (Recommended)" | accepted | recount = three equalities (section 1) |
| R2-C3 | notes/notes.json has no init | blocks the run | "Verified by running ls notes/ (Recommended)" | accepted | `notes init` precondition; S9 refuses when the file is absent |
| R2-C4 | (1) S1 refusal leaves no input for S10; (2) a crash leaves no stop.json; (3) S8 crash after the swap | blocks the report | "Partly: (1) rejected, (2)(3) ok (Recommended)": (1) the loop writes summary.json via `_finish` (loop.py:233-242, 267-272) | partly accepted | S10 incomplete mode; state_write.json `pending` before the swap |
| R2-C5 | read-check-write without a lock loses an update; a temp file is outside write_dirs | wrong result | "Partly: race ok, permission no (Recommended)": tools.write_file checks the target, and atomic_write's temp file is internal (evidence.py:28-38) | partly accepted | O_EXCL lock held across read, check and rename; lock paths in write_dirs; two-writer test |
| R2-C6 | liveness_retries lives only in PLAN.md; plan_check reads its own copy | wrong result | "Verified by reading js4_budgets (Recommended)" | accepted | liveness_retries and per-system caps in config/js4_budgets.json; plan_check loads the config files and compares |
| R2-C7 | "max_seconds minus S2 elapsed" can be negative, and wall time is unbounded | unclear | "Verified; network time (Recommended)" | accepted | max_seconds covers network time (S2 + S5 from traces); a negative remainder is zero |
| R2-C8 | folder-level reads hide missing producers; S2→S4 edge and the S4, S5, S6 → S10 edges missing; S5 may write no trace | unclear | "Verified by running plan_check (Recommended)": exit 0 with no S2→S4 edge (evidence/plan-review/round2/verification/C8_run.txt) | accepted | per-file reads and writes, ancestor-producer check, new edges, S5 always writes both files |
| R2-C9 | liveness results feed no claim, check or memory write | wrong result | "Verified by reading PLAN.md (Recommended)" | accepted | `gone` claim from `liveness_lookup` or `list_membership`, checked in S7, recorded by S8 |
| R2-C10 | edge allows 6 lookups of one system while the decision says 3 + 3; Ashby evidence standard differs | unclear | "Verified by reading PLAN.md (Recommended)"; Ashby label "gone (list membership) (Recommended)" | accepted | per-system caps tested on the S2→S5 edge; Ashby label `gone (list membership)` |

Deepak's sentences on round 2 were collected with AskUserQuestion. Each is chosen from options
drafted by Claude Code:
- "I accept a criticism when its scenario can happen in my files; R2-C1 assumed a state file JS4 never had, so I rejected it after checking." (chosen from options drafted by Claude Code)
- "Putting a version number in the file is not enough; if the check and the write are not one step, two workers can both pass the check and one update is lost." (chosen from options drafted by Claude Code)
- "If the source says a posting is gone but memory still says live, the next run trusts the old fact; the gone result has to be written into memory with where it came from." (chosen from options drafted by Claude Code)
- "A plan is mostly about what happens when a step fails or runs out of budget; the happy path took one paragraph, the stop paths took most of the review." (chosen from options drafted by Claude Code)

No third round: anything found from here on goes to section 8.

## 7. The counterexample that changed the plan
Deepak named C3 (decision 29, chosen from options drafted by Claude Code).

**The counterexample (reviewer, round 1).** "On the first JS4 run, state/seen.json is still the
JS3 file (schema_version 1, no `version`). Because there is no `version`, the JS2 loop in S2 writes
seen_ids directly, before any check. The S1→S4 test compares `null == null` and passes. S4 diffs
against state_before, but the live file has already been changed outside the CAS. S8 then runs
`--expect-version null`, so k+1 is undefined."

**Verification.** Deepak verified it by reading jobwatch/loop.py:114-127 and 394-396. The excerpt is
in `evidence/plan-review/round1/verification/C3_read.txt`. `validate_state` accepts a file with no
`version`, and the loop replaces state/seen.json whenever the exit is FINISHED or INCOMPLETE.

**What changed in the plan:**
- Section 0 gained the one-time precondition (`memory init`, version 1 from the day-1 run) and the
  `--js4-memory` flag.
- S1 requires an integer version, and S2 never writes state.
- The S1→S2 condition checks that the version is a number.
- Section 4 gained the row "state without an integer version".

**Commits.** Before: 7ea728f (the draft the reviewer saw). After: the commit that applies round 1,
named in the line below once it exists.
After: 640116d ("js4: PLAN.md review round 1: prompt, raw response, Deepak's verifications, fixes C1-C10 applied").

## 8. Reopened decisions log
Findings made after the plan was committed (2357c98). The text above stays as reviewed. The only
edits to it are the two read lists named in entry 6, appended in the same commit as this log.

| # | date | finding | what changed | why | commit |
|---|---|---|---|---|---|
| 1 | 2026-12-06 | The existing test `tests/js2/test_source_scan.py::test_no_delete_call_in_package` forbids any delete call in jobwatch/, so the O_CREAT\|O_EXCL lock of review R2-C5 could never be removed | The CAS lock is `fcntl.flock(LOCK_EX)` on a persistent lock file (`tools.locked`), held across read, check and write; wait at most 5 s, then LockTimeout. Section 0's "remove the lock" no longer applies; the lock file stays | Tests may not be weakened (CLAUDE.md). The same guarantee holds (check and write under one exclusive lock), and the OS releases the lock if the holder dies, so a crash leaves no stale lock. Deepak chose this (decision 54) | bdb4ae3 |
| 2 | 2026-12-06 | The existing test `tests/js2/test_loop.py::test_no_command_line_flag_for_any_budget` requires the loop's flags to be exactly `--config` and `--interactive`, so `--js4-memory` fails it | The loop is in JS4 memory mode when config/js4_budgets.json exists (`JS4_MARKER`, jobwatch/loop.py). The day-2 command is `python -m jobwatch loop --config config/boards.json`. The C3 rules are unchanged | Same reason as entry 1. Deepak chose this (decision 55) | bdb4ae3 |
| 3 | 2026-12-06 | S6 reads no raw bodies (plan-graph S6 reads), so the `remote_field` producer in the claims table had no input | The remote producer is `remote_text`: the word "remote" in the dataset location or title. The S7 check reads the structured raw field (Lever `workplaceType`, Ashby `isRemote` and `workplaceType`) | Keeps S6 within its planned reads. It also makes the check read a different field from the producer, so they can fail differently (EVIDENCE.md) | bdb4ae3 |
| 4 | 2026-12-06 | The loop's Ashby URL has no `includeCompensation` (jobwatch/providers/ashby.py:11). CAPTURE.md shows the `compensation` keys appear only with `includeCompensation=true` | The pay producer is `pay_regex` only. Ashby `compensation.compensationTierSummary` is not used | The run's raw body cannot contain it. Changing the provider URL would change the JS2/JS3 fetch and make day 1 and day 2 differ | bdb4ae3 |
| 5 | 2026-12-06 | A recount mismatch needed an exit code. Section 4 lists "0 for the step" only for claim checks | `python -m jobwatch check` exits 7 when the recount fails. Claim check failures still exit 0 and are counted | A planted summary error should stop scripts and show in the exit code | bdb4ae3 |
| 6 | 2026-12-06 | Two reads were missing from the plan-graph. S1 reads config/js4_budgets.json (the marker of entry 2). S9 reads data/postings-R.jsonl to quote posting text in notes | Appended to the S1 and S9 `reads` lists in section 2. plan_check still passes: one file is a precondition and the other is written by S3, an ancestor of S9 | The graph must match what the code reads (review R2-C8) | d4bd669 |
| 7 | 2026-12-06 | The planted-error demonstration recounts a SEEDED summary file kept outside the run | `check --summary FILE` (S7 Policy reads fixtures/) writes runs/R/js4/recount_FILE and does not touch checks.json | The brief asks for a planted error; the real summary.json of a run is never edited | bdb4ae3 |
| 8 | 2026-12-06 | Phase 5 TA review: S4's outputs promise `changed` for "title, location, remote, pay fields", but memory version 1 holds only live, title and location facts (from day 1) | diff.json `changed` compares title and location only. Remote and pay changes can first be computed when a run diffs against version 2, which holds remote and pay facts | Version 1 was built from the day-1 dataset, which carries no remote or pay claims. Nothing is claimed about remote or pay changes between the two days | 5fd024a |
| 9 | 2026-12-06 | Phase 5 edge check: the S7→S10 condition says "the checks_sha256 on S7's last line". `check --summary` (entry 7) appended a later S7 line naming the recount file, so the literal reading no longer names checks.json | The condition is read as "the last `checks_end` line whose `file` is checks.json". scripts/edge_check.py checks it that way and prints the literal reading too | The S7 trace now holds two kinds of `checks_end` lines; the condition predates entry 7 | 5fd024a |
| 10 | 2026-12-06 | Phase 5 edge check: three conditions can be tested only at hand-off time, because they read a file a later step changed (state/seen.json for S1→S4 and S1→S8) or a value nobody recorded (the dataset sha256 at S4 for S3→S6) | scripts/edge_check.py reports these as HANDOFF-ONLY and checks recorded evidence instead (PROXY): diff.json `state_version`, state_write.json `expected_version`/`version_before`, the dataset meta. The other 20 conditions passed directly on runs/20261206T190004Z (evidence/plan-review/edge_check_20261206T190004Z.txt) | A stranger re-checking later can only test what was recorded. Recording the dataset sha256 in diff.json would make S3→S6 directly testable; this was not built | 5fd024a |
