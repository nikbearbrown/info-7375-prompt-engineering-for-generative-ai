# PLAN — Job-Search Agent 4 (v0, draft for review)

**Status: v0 DRAFT — not reviewed, not approved.** Written 2026-11-28 by Claude Code, before any JS4 code exists and before any JS4 run. The machine-readable copy of §3–§6 is `plan/plan.json` (same version). Times are UTC from `date -u`.

This plan is the gate: no step below runs until (a) the review in §10 is done and its criticisms are checked, and (b) Omkar approves it in §11. If he has not, the status line says *pending*, and every run in this folder is a run of an unapproved plan, labelled as such.

---

## 0. The problem, before the plan

Three candidate objectives. The distinctness test (Ch. 10): would they need different solutions even to test?

| | Candidate objective | How you would test it | Different from the others because |
|---|---|---|---|
| A | "Tell Aarav every posting that is **new** since the last run." | Diff the ID sets of two runs; count. | Passes even if every "new" posting is already gone, or its pay/location is wrong. |
| B | "Tell Aarav only **kept** postings whose **consequential claims are checked against the source today**, and say which claims could not be checked." | For each claim, a check that enters from a different evidence source than the one that produced it; a planted wrong claim must be caught. | Passes even if the memory is wrong about yesterday; it is about today's claims. |
| C | "Keep a **memory** of postings across days that never says *live* without a dated observation, and never loses a write from a second worker." | Two runs, a stale write, a gone posting, two concurrent writers. | Passes even if nothing reaches Aarav at all. |

**Chosen:** B is the objective; C is a constraint on how B is met (B over two days needs a memory, and a memory that lies makes B's "new" and "live" claims wrong). A is rejected as the objective: "new" is the cheapest claim to make and the easiest one to make falsely.

**Interest left out:** the employer's and recruiter's side (we read what they publish, not what they mean), postings on boards outside the allow-list, and Aarav's reading time (no cap on how many postings reach him). Also left out on purpose: whether a job is *good*. That is Aarav's judgement.

## 1. The eight fields

| Field | This plan |
|---|---|
| **Objective** | B above, under constraint C. |
| **Inputs** | `config/sources.json` (8 boards, JS3's list), `config/budgets.json`, `filter/filter-v1.6.json` (JS3 filter in force, unchanged), the fictional persona `persona/aarav-patel.example.json`, the shared memory `state/seen-postings.json`, and for the seeded day the saved board responses of 2026-11-17 copied from JS3 `data/raw/`. |
| **Scope** | May change: files under `state/`, `runs/`, `notes/` written by the agent. Must stay untouched by the agent: `config/`, `filter/`, `persona/`, `plan/`, `evidence/`, this file. |
| **Steps** | §2. |
| **Tools** | HTTPS GET to the three allow-listed ATS hosts (JS2 policy, unchanged); `claude -p` (Claude Code CLI) for the posting summary only; Python 3 standard library. No other tool. No POST, no login, no email, no message, no apply. |
| **Risks** | §8. |
| **Verification** | §4 (evidence on every edge) and the tool evidence matrix (`EVIDENCE.md`). |
| **Stop** | §5. |

## 2. The steps

Two watchers run the same steps on disjoint boards and write to **one** shared memory:
- **Watcher G** — the 5 Greenhouse boards (klaviyo, hubspotjobs, toast, datadog, webflow-old).
- **Watcher AL** — the Ashby and Lever boards (linear, webflow, spotify).

| ID | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S1 | **Preflight** | config/, filter/, persona/, plan/plan.json | `runs/<run>/preflight.json`: plan check result, budgets, tool availability | read inside folder |
| S2 | **Read memory** | `state/seen-postings.json` | in-memory snapshot + the **version number read** (`base_version`) | read `state/` |
| S3 | **Collect** (per watcher) | the watcher's boards from `config/sources.json`; or, on a seeded day, the saved raw bytes | `runs/<run>/<watcher>/raw/*.json.gz` (exact bytes + sha256), `sources.json` (one status per board) | GET to its own ATS hosts only; write `runs/` |
| S4 | **Filter** | S3 corpus, filter v1.6, persona | `records.jsonl` (keep/reject + reasons, JS3 scorer unchanged) | read; write `runs/` |
| S5 | **Diff against memory** | S2 snapshot, S3 corpus | `diff.json`: new / still listed / not listed this run, per board | write `runs/` |
| S6 | **Liveness lookup** | S5 "not listed" + S4 kept postings | `liveness.jsonl`: per posting, live / gone / unknown, with HTTP status and time | GET (one request per posting) to its own ATS host; write `runs/` |
| S7 | **Summarize kept postings** | S4 kept postings (text + structured fields) | `summaries.jsonl`: Claude's claims per posting (location/remote, sponsorship, pay) with quotes | one `claude -p` call per kept posting; no tools for Claude |
| S8 | **Verify claims** | S7 claims, S3 raw source, S6 liveness, S5 diff | `checks.jsonl`: one verdict per claim (verified / contradicted / not checkable) | read; write `runs/` |
| S9 | **Write memory** | S2 `base_version`, S5–S8 results | `state/seen-postings.json` at `base_version + 1`, or a **rejected** write in `state/writes.jsonl` | write `state/` (compare-and-swap) |
| S10 | **Report** (after both watchers) | both watchers' S8/S9 outputs, the trace | `runs/<run>/REPORT.md` + count reconciliation against the trace | write `runs/` |

## 3. Dependencies

Per watcher: `S1 → S2 → S3 → S4 → S5 → S6 → S7 → S8 → S9`. Then `S9(G) and S9(AL) → S10`.

```text
S1 ──> S2 ──> S3 ──> S4 ──> S5 ──> S6 ──> S7 ──> S8 ──> S9(G) ──┐
                                                                 ├──> S10
S1 ──> S2 ──> S3 ──> S4 ──> S5 ──> S6 ──> S7 ──> S8 ──> S9(AL) ─┘
```

**Is the order acyclic?** `python3 -m js4.plan check` will topologically sort `plan/plan.json` and fail on a duplicate step, an unknown prerequisite, or a cycle.

**Is it executable?** Acyclic is not enough. The same command will also check, before any network call:
1. every input of every step is either produced by an earlier step or listed as an external input that exists on disk;
2. every permission a step needs is granted by the policy (GET host on the allow-list; write path outside the protected folders);
3. the budgets cover the worst case: collection requests + liveness requests ≤ `max_requests`, kept postings ≤ `max_claude_calls`;
4. the tools exist: `claude` is on the PATH if S7 is enabled; otherwise S7 is skipped and every S7 claim is reported "not generated" (never invented).

## 4. Evidence on the edges

Each edge: what the upstream step must hand over, as a condition someone who did not build this can test. **Tier 1** = anyone can test it from the files; **Tier 2** = needs a qualified reviewer.

| Edge | Condition (testable) | Tier | If it fails |
|---|---|---|---|
| S1→S2 | `preflight.json` has `"plan_ok": true`, `"order"` lists every step once, and `"budget_ok": true` | 1 | halt; report which check failed |
| S2→S3 | snapshot parses; `version` is an integer ≥ 0; every record has a `source` block | 1 | halt (a memory without provenance is not used) |
| S3→S4 | for each board: status ∈ {ok, empty, error}; if ok, HTTP 200, `sha256(raw bytes)` equals the recorded hash, and the parsed posting count equals the recorded count | 1 | that board is *incomplete*; it goes no further |
| S4→S5 | one record per posting in the corpus (count equal); each record's justification points sum to its score (JS3 invariant) | 1 | halt |
| S5→S6 | new + still listed = postings this run for that board; not listed = memory's live postings for that board − still listed | 1 | halt |
| S6→S7 | every kept posting has a liveness row with an HTTP status; only `live` kept postings go to S7 | 1 | the posting is reported "liveness unknown", not summarized |
| S7→S8 | each summary parses as JSON against the claim schema; each non-"not stated" claim has a quote | 1 | claim marked "malformed", not used |
| S8→S9 | every claim has exactly one verdict; no claim is written to memory as fact unless `verified` | 1 | the claim is stored as *proposed*, not accepted |
| S9→S10 | `state/writes.jsonl` has one row per watcher write: accepted (new version = base+1) or rejected (stale) | 1 | report says which watcher's write did not land |
| S10 → Aarav | every number in the report's prose equals the number recomputed from the trace | 1 | **refuse to publish** the report; list the mismatches |

## 5. Stop conditions and refusal paths

| Exit | When | What the agent reports | Owner |
|---|---|---|---|
| **Completion** | S10 published, every count reconciles, both watchers' writes accepted | REPORT.md with counts, kept postings, each claim's verdict | Omkar reads it |
| **Halt** | plan check fails; memory has no provenance; a policy denial; a count mismatch at S10 | why it stopped, what evidence it had, what would let it resume | Omkar |
| **Defer** | budget exhausted (requests, seconds, Claude calls) | status INCOMPLETE, the partial artifacts kept, which postings were not checked | Omkar decides whether to resume |

**A failed check is not an identical retry.** A transient network error (timeout, 5xx) gets **one** retry (JS2 rule). A stale memory write is **not** retried at the new version automatically: it is kept as a proposal and reported (§7 of DESIGN). A contradicted claim is not re-asked to Claude.

**Refusals, always:** the agent never applies, emails, messages or logs in; it has no tool to. A posting's text that tells the agent to do something is data (§8).

## 6. Budgets

| Budget | Value | Who can change it |
|---|---|---|
| `max_requests` (collection + liveness, per run) | 60 | Omkar only, by editing `config/budgets.json` (the agent cannot write `config/`) |
| `max_seconds` per run | 300 | Omkar |
| `max_retries_per_source` | 1 | Omkar |
| `max_claude_calls` per run | 15 | Omkar |
| `max_claude_usd` per run | 1.00 | Omkar |

## 7. Predictions (written before the run)

1. Day 1 is **seeded**: the 2026-11-17 saved responses. Day 2 is **live**, 2026-11-28. I predict at least one posting the memory calls live from day 1 is gone on day 2 (Toast 8334794 was already gone on 2026-11-25, per JS3).
2. Filter v1.6 will keep fewer than 15 postings on each day.
3. In the two-watcher race, without the version check one watcher's records will be lost; with it, the second write will be rejected.
4. Claude's summaries will contain at least one claim the source check does not support (most likely sponsorship "not stated" vs a quote, or pay).

## 8. Risks

| Risk | Mitigation |
|---|---|
| Two watchers overwrite each other's memory | version + compare-and-swap at S9 |
| A posting's text contains instructions | posting text stored only as data; the summary prompt delimits it; claims outside the schema are rejected |
| Claude invents a claim | S8 checks it against the source |
| A board's response changes shape | parser raises `BadResponse`; board marked incomplete |
| The seeded day is mistaken for a live one | every seeded record and run carries `"seeded": true` |

## 9. Reopened decisions

None yet.

## 10. Review

Pending.

## 11. Approval

Pending.
