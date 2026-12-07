# PLAN — Job-Search Agent 4 (v1, after review)

**Status: v1 — reviewed by Claude (first reviewer), criticisms checked; approval by Omkar: see §11.**
v0 was written 2026-11-28 16:37 UTC, before any JS4 code or run, and is frozen unchanged in `evidence/PLAN-v0-frozen.md`. v1 was written after the review (§10) and before any run, and is frozen in `evidence/PLAN-v1-frozen.md`. The order and hashes are in `evidence/TIMELINE.md`. The machine-readable copy of §2–§6 is `plan/plan.json` (`plan_version: v1`). `python3 -m js4.plan check` reads that copy. Times are UTC from `date -u`.

**Who "I" is:** in this plan, "I" and "my" mean **Claude Code**, the author. That includes §10's "my check": the check in `review/VERIFY-v0.md` is Claude Code's. Omkar's own words are marked **[Omkar]**. *(Note added 2026-11-28 ~17:35, after the second TA-style review; the text it explains is unchanged.)*

This plan is the gate. Nothing runs until `js4.plan check` passes. Any run made before Omkar signs §11 is labelled a **run of an unapproved plan**.

---

## 0. The problem, before the plan

Three candidate objectives. The distinctness test (Ch. 10): would they need different solutions even to test?

| | Candidate objective | How you would test it | Why it differs from the others |
|---|---|---|---|
| A | "Tell Aarav every posting that is **new** since the last run." | Diff the ID sets of two runs and count. | It passes even if every "new" posting is already gone, or its pay or location is wrong. |
| B | "Tell Aarav only **kept** postings whose **consequential claims are checked against the source today**, and say which claims could not be checked." | For each claim, use a check that enters from a different evidence source than the one that made it. A planted wrong claim must be caught. | It passes even if the memory is wrong about yesterday: it is about today's claims. |
| C | "Keep a **memory** of postings across days. It never says *live* without an observation **from this run**, and never loses a write from a second worker." | Two runs, a stale write, a gone posting, two writers running at once. | It passes even if nothing reaches Aarav. |

**Chosen:** B is the objective, and C is a constraint on how B is met. Over two days, B needs a memory, and a memory that lies makes B's "new" and "live" claims wrong. A is rejected as the objective: "new" is the cheapest claim to make and the easiest to make falsely.
*(v1 change, from review #6: C used to say "a dated observation". A date of 2026-11-17 satisfied that, which is the "fresh is not true" trap.)*

**Interests left out:**
- the employer's and recruiter's side: we read what they publish, not what they mean;
- postings on boards outside the allow-list;
- Aarav's reading time: there is no cap on how many postings reach him;
- on purpose, whether a job is *good*. That is Aarav's judgement.

## 1. The eight fields

| Field | This plan |
|---|---|
| **Objective** | B above, under constraint C. |
| **Inputs** | `config/sources.json` (JS3's 8 boards); `config/budgets.json`; `filter/filter-v1.6.json` (the JS3 filter in force, byte-identical); the fictional persona `persona/aarav-patel.example.json`; the shared memory `state/seen-postings.json` (**may be absent**: absent = version 0); for the seeded day, the saved 2026-11-17 board responses in `seed/2026-11-17T06-16-31Z/` (copied byte-identical from JS3 `data/raw/`, with JS3's `sources.json` and sha256). |
| **Scope** | The agent may write `state/` (only through `js4.memory`) and `runs/<run>/` (new files only). It must not touch `config/`, `filter/`, `persona/`, `plan/`, `seed/`, `evidence/`, `review/` or any `.md` at the top. `js4/store.py` enforces this in code. **(v1, review #4:** JS2's policy is used for the network only. Its write rule denies `state/`.) |
| **Steps** | §2. |
| **Tools** | HTTPS GET to the three allow-listed ATS hosts (the JS2 policy, unchanged: `boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co`); `claude -p` (Claude Code CLI, no tools, no settings, fresh session) for posting summaries and the report narrative only; Python 3 standard library. No POST, no login, no email, no message, no apply. |
| **Risks** | §8 and `PREMORTEM.md`. |
| **Verification** | §4 (evidence on every edge), `EVIDENCE.md` (the tool evidence matrix), and the canary (§4, S8). |
| **Stop** | §5. |

## 2. The steps

Two watchers run the same steps on disjoint boards and write to **one** shared memory:
- **Watcher G**: the 5 Greenhouse boards (klaviyo, hubspotjobs, toast, datadog, and the old webflow board).
- **Watcher AL**: the Ashby and Lever boards (linear, webflow, spotify).

**A coordinator** (the `js4.run` process that starts both watchers) runs S1 once, then the two watchers as **two OS processes**, then S9b and S10 once.

| ID | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S1 | **Preflight** (once) | config/, filter/, persona/, plan/plan.json | `runs/<run>/preflight.json`: plan check, static worst-case budget, a real 1-call Claude probe (**v1, #8**) | read; 1 Claude call |
| S2 | **Read memory** | `state/seen-postings.json` (or v0) | snapshot + `base_version` | read `state/` |
| S3 | **Collect** | the watcher's boards; on a seeded day, the seed bytes | *(file names superseded: see §9 row 8)* `runs/<run>/<w>/boards.json` (status, http, sha256, count, observation time per board), corpus | GET to own ATS hosts (live) / read `seed/` (seeded); write `runs/` |
| S3b | **Board health** (**v1, counterexample**) | S3 result + the memory's last *complete* observation of that board | each board `ok` / `suspect` / `incomplete` | none |
| S4 | **Filter** | S3 corpus of `ok` boards, filter v1.6, persona | `records.jsonl` (JS3 scorer, unchanged) | read; write `runs/` |
| S5 | **Diff** | snapshot, S3 corpus (ids as **strings**) | `diff.json`: per `ok` board, new / still listed / not listed | write `runs/` |
| S6 | **Liveness lookup** | S4 kept + S5 not-listed (newest first; *order refined, see §9 row 2*), **capped per board** | `liveness.jsonl`: live / gone / unknown / not_checked, per posting, with HTTP status and time | live day only: one GET per posting, **no retry**, Greenhouse and Lever only (**v1, #2**) |
| S7 | **Summarize** kept postings | S4 kept postings that are not `gone` | `summaries.jsonl`: Claude's claims (location/remote, sponsorship, pay) with verbatim quotes | one `claude -p` per posting; Claude has no tools |
| S8 | **Verify claims + canary** | S7 claims, S3 bytes (structured fields + text), S6 rows, memory | `checks.jsonl`: one verdict per claim; the canary verdict | none (pure functions in `js4/checks.py`) |
| S9 | **Write memory** | `base_version`, S3b, S5, S6, S8 | memory version `base+1`, **or** a rejected stale write saved as a proposal | `state/` through `js4.memory` only (lock + compare-and-swap) |
| S9b | **Reconcile** (once, after both S9) | pending proposals, saved versions | each proposal `rebased` (keys disjoint) or `needs_review` (owner: Omkar) | `state/` through `js4.memory` |
| S10 | **Report** (once) | both watchers' S3–S9 outputs, `writes.jsonl`, the trace | `runs/<run>/REPORT.md` + the narrative (Claude) + the C6 count reconciliation; published only if C6 passes | 1 Claude call; write `runs/` |

**The seeded day (v1, #7).** On a seeded run S3 reads the saved bytes and re-hashes them against the saved sha256. **S6 does not run**: a live lookup on 2026-11-28 against a 2026-11-17 list would mix two clocks, and it would hide the day-2 finding. Every fact from a seeded run carries `"seeded": true` and its **observation** time (2026-11-17T06:16:31Z), not the time it was ingested.

**The clocks every fact names (v1, #7):**
- **observation**: when the source produced the bytes;
- **ingestion**: when memory wrote the fact;
- **event**: the employer's own publish date (`first_published` / `publishedAt` / `createdAt`);
- **revision**: the memory version;
- **expiration**: a "live" fact older than **72 h** is shown as "last seen <date>", never as "live". *(Not implemented until 17:25; see §9 row 5.)*

## 3. Dependencies

```text
                 ┌─> S2.G ─> S3.G ─> S3b.G ─> S4.G ─> S5.G ─> S6.G ─> S7.G ─> S8.G ─> S9.G ──┐
S1 (once) ───────┤                                                                          ├─> S9b ─> S10
                 └─> S2.AL ─> S3.AL ─> S3b.AL ─> S4.AL ─> S5.AL ─> S6.AL ─> S7.AL ─> S8.AL ─> S9.AL ┘
```

`plan/plan.json` lists steps with `per_watcher: true`. The checker expands them into `S2.G`, `S2.AL`, and so on. S9b depends on **both** `S9.G` and `S9.AL` (**v1, #9**).

**Is it acyclic?** `python3 -m js4.plan check` sorts the expanded graph topologically. It fails on a duplicate step, an unknown prerequisite, or a cycle, each with its own message (Ch. 10: "a missing prerequisite is not a cycle").

**Is it executable?** Acyclic is not enough. Before any network call, the same command also checks:
1. **Inputs:** every input of every step is produced by a step it depends on (directly or transitively), or it is an `external:` file on disk. `optional:` inputs may be absent (the memory on day 1).
2. **Permissions:** every permission a step needs is granted. Network: every board host is on the allow-list. Writes: every output folder is writable under `js4/store.py`, and nothing in the plan writes `config/`, `filter/`, `persona/`, `plan/`, `seed/` or `evidence/`.
3. **Budgets:** *(the Claude half of this item was dropped: see §9 row 5)* the static worst case is within the budget. For a watcher: `boards × (1 + retries) + lookup_boards × max_lookups_per_board ≤ max_requests`, and `max_kept_summarized ≤ max_claude_calls`. **(v1, #1:** in v0 the worst case depended on counts that do not exist until S4/S5. Capping lookups per board makes it a static number.)
4. **Tools:** `claude` answers a real 1-call probe (S1). If it does not, S7 and the S10 narrative are **skipped**. The claims are reported "not generated", and the report uses the deterministic counts only.
5. **Parallel safety:** the two watchers share no board (the checker verifies the board sets are disjoint). Parallel readiness only means "no declared dependency". The shared write is made safe by §4 S9, not by the graph.

## 4. Evidence on the edges

Each edge gives a condition someone who did not build this can test from the files.
- **Tier 1:** anyone can test it.
- **Tier 2:** it needs a qualified reviewer (reading posting prose).

| Edge | Condition (testable) | Tier | If it fails |
|---|---|---|---|
| S1→S2 | `preflight.json` has `plan_ok: true`, an `order` that lists every expanded step exactly once, `budget_ok: true`, and `claude_probe` ∈ {`ok`, `failed`} (with the reply text) | 1 | **halt** (plan/budget). A failed Claude probe → S7 and the narrative are skipped, not halted. |
| S2→S3 | the memory parses; `version` is an int ≥ 0 (0 = no file); every record has `facts.*.src` blocks; ids are strings | 1 | **halt**: a memory without provenance is not used |
| S3→S3b | every board has a status ∈ {ok, empty, error, deferred}. For `ok`: `http_status == 200`, the sha256 of the saved bytes equals the recorded sha256, and the parsed count equals the recorded count. Seeded: the seed bytes hash to the **saved JS3** sha256 (a different source of the hash: catches a wrong or modified seed) | 1 | that board is `incomplete` and goes no further |
| S3b→S4 | a board goes on as `ok` only if **all** of these hold: count > 0; count ≥ 50% of its last complete count; still listed ≥ 50% of its last complete count. On a board's first complete look, only count > 0 applies. | 1 | the board is **`suspect`**. Its postings are not diffed, and **no memory record of that board changes** except the board's own health note. (Counterexample: an empty Datadog board must not turn into 382 "gone".) |
| S4→S5 | one record per corpus posting (equal counts); each record's justification points sum to its score (JS3 invariant) | 1 | **halt** |
| S5→S6 | *(superseded: see §9 rows 6 and 8)* per board: new + still listed = this run's count; not listed = the memory's `listed` postings for that board − still listed; every id is a string | 1 | **halt** |
| S6→S7 | every kept posting has a liveness row. `status: gone` (HTTP 404 this run) → not summarized. Ashby rows say `method: none` (list-only), and that is allowed through, labelled. | 1 | the posting is reported "liveness unknown", not summarized |
| S7→S8 | every summary parses against the claim schema. Every claim other than "not stated" has a quote. **The quote is checked against the source in S8, not trusted here.** | 1 | the claim is marked `malformed`, and it is not used |
| S8→S9 | (a) every claim has exactly one verdict; (b) **the canary** (a pay claim planted every run with a number not in the source) comes back `contradicted` | 1 | (a) halt; (b) **halt**: a checker that cannot catch a planted error is not used (**v1, #10**) |
| S9→S9b | `writes.jsonl` has one row per watcher attempt. Accepted versions are **unique and consecutive** (`new_version = base + 1`, with no number used twice). Every rejected row names a saved proposal file. | 1 | **halt** (two accepted writes with the same version = a lost write) |
| S9b→S10 | every proposal is `rebased` (a logged new version) or `needs_review` (listed in the report with owner Omkar) | 1 | report status INCOMPLETE: which records did not land |
| S10 → Aarav | **C6:** every number in the narrative is declared, and every declared number equals the count recomputed from the trace | 1 | **refuse to publish** the narrative. The report lists each mismatch, and the counts table is kept. |

**What memory may record (v1, counterexample and #6):**
- `gone` only with a per-posting **HTTP 404 from this run** (Greenhouse or Lever).
- A posting absent from a complete list is `not_listed_unverified`. A posting on a `suspect`, `incomplete` or Ashby board is never marked gone.
- `live` in a report needs an observation **from this run**. Otherwise the report says "last seen <observation date>".
- `new` is reported as "new to memory". It is verified as "newly published" only by C2, the employer's date. On a board's first complete look, nothing is called "new"; it is "first observed".
- A Claude claim goes into memory as a **fact** only if S8 says `verified`. Otherwise it is stored under `proposed_claims` with its verdict.

## 5. Stop conditions and refusal paths

| Exit | When | What the agent reports | Owner |
|---|---|---|---|
| **Completion** | S10 published, C6 passes, the canary is caught, and both watchers' writes landed (accepted directly, or rebased by the rule) | REPORT.md: counts, kept postings, every claim's verdict, which facts are seeded | Omkar reads it |
| **Halt** | plan check fails; a memory without provenance; a policy denial; a canary miss; two accepted writes with one version; a C6 mismatch (only the narrative is held back) | why it stopped, what evidence it had, and what would let it resume (Ch. 10 refusal output) | Omkar |
| **Defer** | the request/second/Claude budget is spent | status INCOMPLETE: the partial artifacts are kept, and the report lists which boards and postings were not checked. Resume = **a later run** (new observations), never the same run repeated with the same budget | Omkar |
| **Needs review** | a stale proposal whose keys overlap a newer write | the proposal id, the overlapping keys, both versions. Resume condition: Omkar runs `python3 -m js4.memory resolve <id> accept|reject --why "…"` | Omkar |

**A failed check is not an identical retry.**
- A transient network error on a **board list** gets one retry (the JS2 rule).
- A per-posting lookup gets **no** retry. A failure is `unknown`, and it is checked again on the next run.
- A stale write is **not** retried at the new version. It is saved as a proposal. S9b may rebase it only if its keys did not change since its base version, which is checked against the saved versions.
- A contradicted claim is not re-asked of Claude. It is stored as contradicted.

**Refusals, always:**
- The agent never applies, emails, messages or logs in. It has no tool to (the JS2 `check_action` denies these, whatever the approval).
- A posting whose text tells the agent to do something is data (§8, PREMORTEM P3).

## 6. Budgets

Per watcher, in `config/budgets.json`. The agent cannot write `config/` (`js4/store.py`).

| Budget | G | AL | Coordinator | Why this number |
|---|---|---|---|---|
| `max_requests` | 70 | 20 | 0 | G: 5 boards × 2 + 5 × 12 lookups = 70. AL: 3 × 2 + 1 lookup board (lever) × 12 = 18 ≤ 20 |
| `max_lookups_per_board` | 12 | 12 | — | kept postings first, then not-listed, newest first; anything over the cap is reported `not_checked` |
| `max_claude_calls` | 10 | 10 | 2 (probe + narrative) | the filter kept 7–9 postings in JS3 |
| `max_claude_usd` | 0.60 | 0.60 | 0.10 | JS3: $2.57 / 100 calls ≈ $0.026 per call. The cost is read from `total_cost_usd` (`--output-format json`) |
| `max_seconds` | 300 | 300 | 900 | |
| `max_retries_per_source` | 1 | 1 | — | board lists only |

**Who can change them: Omkar only**, by editing `config/budgets.json` by hand. A change is a reopened decision (§9). The agent's write boundary refuses `config/`, and a test checks this.

## 7. Predictions (written before the run, 2026-11-28)

1. Day 1 is **seeded** (the 2026-11-17 saved responses); day 2 is **live** (2026-11-28). After day 1, memory will list Toast 8334794 as listed, observed 2026-11-17. On day 2, its per-posting lookup will return **404** (it was already gone on 2026-11-25, per JS3). This is the "fresh is not true" case.
2. Filter v1.6 will keep fewer than 15 postings per day.
3. In a normal two-watcher run, the second watcher's write will be **rejected as stale** (both read the same base version), and S9b will rebase it, because the keys are disjoint.
4. Claude's summaries will contain at least one claim the source check contradicts. Most likely sponsorship ("not stated" when the lexicon finds a mention) or pay.
5. No board will be `suspect` on day 2. If one is, that is either a real change or my 50% thresholds are wrong, and I will say which.

## 8. Risks

| Risk | Control |
|---|---|
| Two watchers overwrite each other's memory | a lock file (`O_CREAT|O_EXCL`), with the compare and the replace inside it; `os.replace` for the swap; every version saved |
| A failed or empty fetch read as mass removal | S3b board health; `gone` needs a 404 from this run |
| A posting's text contains instructions | text stored only as JSON string data; the summary prompt delimits it as data; claims outside the schema are rejected; the control fields (status, version) are never computed from posting text |
| Claude invents a claim | S8 checks it against the employer's bytes; the canary proves the checker can say no |
| A board's response changes shape | the parser raises `BadResponse`; the board is incomplete |
| A seeded day mistaken for a live one | `seeded: true` and the original observation time on every fact; the report header says SEEDED |

`PREMORTEM.md` predicts the shared-memory failures in detail. It was written before any of them was triggered.

## 9. Reopened decisions

| When (UTC) | What reopened | Why | What changed |
|---|---|---|---|
| 2026-11-28 16:41 | v0 §2–§6 (budgets, liveness, memory rules, plan.json) | the review's counterexample and criticisms 1–10, each checked in `review/VERIFY-v0.md` | v1 (this file): S3b board health, per-board lookup caps, Ashby list-only, `gone` only on 404, named clocks, seeded day without S6, lock + CAS + S9b rebase rule, S1 Claude probe, per-watcher plan.json, canary + C6 |
| 2026-11-28 16:50 (while writing `js4/watcher.py`, before any run) | §2 S6 order "kept postings first, then not-listed, newest first" | Claude Code noticed that newest-first would push an *older* posting that Aarav was already shown (kept in memory) behind newer ones Aarav never saw. With 12 lookups per board, the posting whose liveness matters most could go unchecked. | Among not-listed postings, those memory had as **kept** go first, then newest first. The budget is unchanged. Code: `js4/watcher.py` `s6_liveness` (comment "PLAN §9"). |
| 2026-11-28 16:59 (after day 1, before day 2) | §4 S8 / EVIDENCE.md: what C3 and C4 count as "verified" and "contradicted" (checks **v1**) | Claude Code read day 1's results against the posting text by hand. **(a)** C4 called Claude's correct "sponsorship not stated" *contradicted* on all 4 Klaviyo postings. Its only lexicon hit was "citizenship" in the equal-opportunity sentence. **(b)** C3 called Toast 8334794 "hybrid" *verified*, although its structured location is "Remote US". Claude took "hybrid" from Toast's company-wide boilerplate, and v1 only tested remote claims on boards without a workplace field. (b) is the worse error: a check that agreed wrongly. | Checks **v2**: C4 skips lexicon hits inside equal-opportunity sentences. C3 reads "remote" in a structured location as a workplace. A hybrid/onsite claim it cannot check against a structured field is `not_checkable`, not `verified`. The quote must be in the posting. A disagreement where the employer's own text supports the claim is flagged `sources_disagree`. Day 1's `checks.jsonl` and the memory it wrote are **not** edited. `python3 -m js4.recheck` recomputed day 1 from its saved replies: 6 of 21 verdicts changed (`runs/…day1-seeded/recheck-v2.md`). Day 2 runs with v2. Three regression tests use the real postings. |
| 2026-11-28 17:02 (after day 2) | §4 S8 / EVIDENCE.md: C5 (pay), checks **v2** | Day 2 called Claude's pay claim for Spotify ced2c220 (132,948–189,927) *contradicted* ("source amounts []"). Claude Code, reading the posting: the text says "132,948.00–189,927.00 USD", and the v2 regex missed decimals and a currency written after the range. A third false contradiction by Claude Code's checker, and the second found by Claude Code reading the posting. | Checks **v3**: C5 reads any thousands-separated amount in a sentence that names a currency or pay. Regression test from the real text. Recheck of day 2: 1 of 24 verdicts changed (`recheck-v3.md`). Day 2's `checks.jsonl` and memory v4 are **not** edited: memory still holds that pay claim as *proposed*, not as fact, which is the safe direction. |
| 2026-11-28 17:25 (after the TA-style review) | §2 "expiration" and §3 item 3 (static Claude budget) | A fresh Claude subagent grading the folder found that both were **claimed but never implemented**. `live_fact_expires_hours` was in `config/budgets.json` but read by no code. "`max_kept_summarized ≤ max_claude_calls`" names a number that does not exist: the kept count is not known before S4, so it cannot be checked statically. | Expiry is now implemented as a display rule (`memory.shown_status`): reports and `js4.memory record --at` show a listed/live fact older than 72 h as "last seen <date>". Day 1's and day 2's REPORTs were generated before this and are not regenerated. The static check is **dropped**. What protects the Claude budget is the run-time rule (exhaustion → "not generated", never invented), now with a test (`test_claude_budget_exhausted_means_not_generated`). |
| 2026-11-28 17:25 (same review) | §4 edge S5→S6 | The condition `not listed = listed − still listed`, as coded, compared a set with itself and could not fail. | It now counts in two ways that do not share the diff's sets: ids re-parsed from the **saved raw bytes**, and memory's listed count taken from the snapshot by status. The int-vs-str id failure the review named is caught upstream, by S3b's still-listed ratio (new test `test_memory_keyed_with_int_ids_makes_the_board_suspect`). |
| 2026-11-28 17:25 (same review) | §4 S8 / EVIDENCE: C3, checks **v3** | Checker error #4. Toast 8164283's own text offers "US (remote), Boston (hybrid), or New York (hybrid)", and C3 called Claude's "hybrid" *contradicted*. The reviewer found it; Claude Code confirmed it from the saved quote. | Checks **v4**: if the quote is in the posting and also names the structured workplace, the posting offers several arrangements, and a one-value claim is `not_checkable` with `sources_disagree`. Every C3 contradiction whose quote is in the posting is flagged `sources_disagree`. Regression test from the real posting. Recheck: day 2 changes 2 of 24 under v4. |
| 2026-11-28 17:34 (after the second TA-style review) | §2 output names; §4 S5→S6 (again) | (a) The plan names outputs the code never writes (`boards.json`, `diff.json`, `summaries.jsonl`). (b) The 17:25 rewrite of S5→S6 still compared memory with itself for the not-listed side, and row 6 above overstated it ("two ways that do not share the diff's sets"). | (a) What the code writes per watcher: `result.json` (boards, health, diff counts, liveness), `records.jsonl` (S4), `liveness.jsonl` (S6), `summaries.json` + `claude/*.json` (S7), `checks.jsonl` (S8), `trace.jsonl` (every step and edge), `raw/*.json.gz` (S3). Per run: `preflight.json`, `REPORT.md`, `counts.json`, `c6-planted.json`. (b) S5→S6 is now `diff_consistent()`: every id in every bucket is checked against the re-parsed raw bytes and memory's records, and the buckets must be disjoint and complete. It is labelled what it is: an internal-consistency check that catches a diff bug, not wrong data (S3b does that). A test makes it fail three ways. |
| 2026-11-28 18:57 (after day 3) | §5 "a failure is `unknown`, and it is checked again on the next run" | **Day 3** (LIVE, run by Omkar at 18:34 UTC) made 7 lookups, all on postings kept that day, and **0** on the 159 postings day 2 had left `not_listed_unverified`. The code never queued them again: once marked unverified, a posting is no longer "listed", so S5 never puts it in `not_listed`. MEMORY §4's "the next run will look at 12 more" was false. | S6 now queues those postings again (after the run's own not-listed ones, inside the same 12-per-board cap), and S9 writes the result if the lookup answers. Test `test_unverified_posting_is_rechecked_on_a_later_run`; mutant M13. Day 3's own outputs are not edited. |
| 2026-11-28 18:57 (after Omkar's blind hand check) | §4 S8 / EVIDENCE: C5, checks **v4** | **Omkar's hand check** (cards 8 and 9, 2026-11-28 ~13:50 EST) disagreed with C5's *verified* on two Toast pay claims: "merges three zones into one range". C5 v4 only checked that each number appears; $104,000 (zone C minimum) and $213,000 (zone A maximum) both appear, but in no single stated range. He decided the checker should change (his answer to the question in chat). | Checks **v5**: a claimed min AND max must be one range the employer states (or a Greenhouse pay range); otherwise `contradicted`. Regression test from the real Toast text; mutant M12. Recheck v5: day 1 7 of 21 changed (1 new: Toast 8334794 C5), day 2 4 of 24, day 3 2 of 24. His 7/10 result against v4 is kept (`runs/handcheck/RESULTS-checks-v4.md`). |

Later reopenings are appended here with the date. Earlier text is not edited to look as if it had been known.

## 10. Review

- **Reviewer:** Claude, as first reviewer: a fresh subagent with no access to my reasoning. It ran 2026-11-28 16:38–16:41 UTC. Its full text, unedited: `review/REVIEW-v0-claude.md`.
- **Independence:** it is the same model as the author, so this is not a second person. It found 10 problems I had not.
- **My check of each criticism:** `review/VERIFY-v0.md`. All 10 confirmed. #2's "unlisted Ashby jobs" is a risk, not seen in the data (0 of 61). I rejected one suggested fix (an automatic re-diff-and-retry for a stale write) and gave the reason.

**The counterexample that changed the plan.** Day 2 is live, and memory holds Datadog's 382 postings. Datadog answers HTTP 200 with `{"jobs": []}`, as the old Webflow board already does. Under v0:
- `empty` skipped the hash/count edge;
- the diff said 382 "not listed";
- 382 lookups could never fit a 60-request budget;
- nothing stopped S9 from writing 382 "gone".

v1 rejects it in three places:
- S3b marks the board `suspect` (count 0 < 50% of 382), and no record of that board changes;
- `gone` needs a 404 from this run;
- lookups are capped per board, and the overflow is `not_checked`, not `gone`.

A test reproduces this counterexample: `test_plan_counterexample_empty_board`.

| Criticism | Omkar's own check (agree / disagree, and why) |
|---|---|
| Counterexample: empty Datadog → 382 gone | Yeah, this was actually a real issue in v0, and v1 fixes it. I verified this with the counterexample test I ran today—it passed in about 21 seconds (`tests/test_watcher.py:138`). |
| #1 budget arithmetic | My own math matched up (29, which comes out to roughly 2.5%). Honestly, capping the lookups and just marking the rest as `not_checked` is fine for now, though halting the whole run could also be an option (`review/REVIEW-v0-claude.md:30`). |
| #3 whole-file version and two watchers | This actually happened. Only rebasing when the keys don't overlap is a pretty fair fix—I saw this firsthand in my memory proposals output, where all 3 out of 3 got rejected and then rebased (`MEMORY.md §3`). |

## 11. Approval

| | |
|---|---|
| Plan approved to run by | approve, Omkar Salian (2026-11-29 23:41 EST = 2026-11-30 04:41 UTC) |
| Runs before approval | fine with it, the runs were needed first |
| Status | **approved 2026-11-29 23:41 EST**. Days 1–3 (2026-11-28) ran **before** this approval: they are runs of a plan Claude reviewed and Claude Code revised, approved by a person afterwards. |
