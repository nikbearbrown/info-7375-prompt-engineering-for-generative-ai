# Evidence matrix: Job-Search Agent 4

*Drafted by Claude Code on 2026-12-06 from the committed files it names. Every result is past tense and points to a file that shows it. Paths are relative to this folder. Commit hashes are from `git log -- fall-2026/yash-s/js4-plan-evidence-memory`.*

**Labels:**
- **LIVE:** real requests to a job board.
- **SEEDED:** a run fed a saved response.
- **PLANTED:** a defect put in on purpose, in a copy.
- **CONSTRUCTED:** made-up data.
- **TEST:** constructed data inside a test.
- **AUDIT:** a read-only re-analysis of live data.

## 1. The claims the agent makes, and the checks that support them (brief, Step 2.1)

**Who produces what:**
- The **agent** is the two watchers, S1–S11 (`watcher.py`). Their claims come from `claims.py` (S7).
- The **independent checker** is S12 (`s12_checks.py`). It imports none of the agent's code (`test_s12_imports_none_of_the_agents_code`).
- Neither calls a language model (`test_no_step_calls_a_model_or_reaches_another_host`).
- **"Fails differently"** means the check reads different input or uses different code from the step that made the claim.
- **The limit of that independence:** Claude Code wrote both the agent and S12. They are independent in code and in input, not in authorship.

| Claim the agent makes | Produced by | Check that supports it | Failure the check catches | Why it fails differently from the producer | Run? Result |
|---|---|---|---|---|---|
| **Still listed** ("listed in run X at time T") | S3 parses the saved listing; S7 writes a `listed` claim citing `jobs[i].id` | S12 check 1 (the raw file's sha256 equals the trace) and check 3 (the cited path resolves, and `jobs[i].id` is the claimed posting) | A tampered raw file; a claim pointing at another posting (review CE3) | S12 re-reads the saved bytes with its own JSON reader and its own path resolver, not S3's parsed output | **Yes.** Day 1 and Day 2 S12 passed (`checks/day1-2026-12-05/checks.json`, `checks/day2-2026-12-06/checks.json`). Caught as planted: `test_a_tampered_raw_file`, `test_a_claim_moved_to_another_posting` |
| **Still live** (a sampled control) | S6 control lookups | A second request to a **different endpoint**, the single-posting URL. 200 means "listed (lookup)" | A listing entry for a posting the board no longer serves | A different request, made after the listing; S12 check 4 re-verifies the saved lookup file's sha256 and status | **Yes, LIVE.** Day 1: 2 of 2 controls gave 200. Day 2: 2 of 2 gave 200 (`runs/*/anthropic/lookups.json`). Anthropic only |
| **Gone** (`gone (lookup)`) | S6 looks up a not-listed posting | The single-posting endpoint returns **404** | A posting missing from the listing for another reason, such as a glitch or an incomplete response. "Missing" is kept apart from "gone" | A separate request to a different endpoint, not the listing that produced "missing" | **Yes, LIVE.** Day 1: **8 of 8** sampled not-listed Anthropic postings gave 404 (`runs/day1-2026-12-05/anthropic/lookup-*-http404.json`). OpenAI has no lookup endpoint on the allow-list (PLAN §9, C8) |
| **Missing** (`not_listed`, "listing only") | S5 diffs memory against the listing | S12 check 2 recomputes `not_listed` from the raw listing and the memory **snapshot** the run started from. Check 3 confirms each key is absent from the raw listing | A wrong count; a key claimed missing that is in the listing; key-type drift (WV5) | S12 reads `postings.v<k>.json` and the raw file itself, not S5's `diff.json` | **Yes.** Day 1: 165 Anthropic and 188 OpenAI, recomputed equal. Day 2: 0 and 0 |
| **New** | S5 | S12 check 2 recomputes `new` the same way | A summary number that differs from the data: **the planted "42 in the trace, 99 in the claim" case** | As above | **Yes.** Day 1: 155 / 247. Day 2: 0 / 0. **PLANTED:** see check C2 below |
| **Location** | S7, from the location fields | S12 check 3: each cited excerpt equals the source value's slice at the cited path | An excerpt altered or invented; a path that belongs to another posting | S12 compares bytes in the saved source; it does not reuse S7's reading | **Yes.** All field claims checked on Day 1: 893 Anthropic, 1138 OpenAI |
| **Remote status** | S7: Greenhouse from the location field; Ashby from `isRemote`/`workplaceType`, then the location fields (entry A) | Stated: check 3. **Not stated: S12 check 8** re-searches with S12's own rules (a location field or a structured field saying Remote is a contradiction; text only is unverified) | A false "not stated", like the 3 Day 1 claims whose location said "US - Remote" | Check 8's rules are written separately from `claims.py` and read the unescaped text | **Yes.** On Day 1's own claims (rerun after entry A): **3 contradictions** (`checks/absence-fix-2026-12-05/s12-recheck-day1/`). Day 2: nothing to check |
| **Pay** | S7, from Greenhouse's pay-range block or Ashby's `compensationTierSummary`. Since entry A, any explicit currency, kept as written | Stated: check 3 on the low, high and currency-code spans. **Not stated: check 8** (a pay-range block with an amount, or a non-empty compensation field, is a contradiction; a stray amount is unverified) | A false "not stated", like Day 1's 14 GBP and EUR ranges | As above | **Yes.** On Day 1's own claims: **14 contradictions**. The corrected rules on Day 1's raw listings: 0 |
| **Sponsorship / work authorization** | S7: visa and work-authorization phrases; Anthropic's company sentence is labeled `company text` (it describes the company, not the role) | Stated: check 3. **Not stated: check 8** (visa or work-authorization wording is a contradiction; "visa", export-control or citizenship wording is unverified) | False absence of visa wording. "Executive sponsors" is not visa sponsorship (`test_executive_sponsors_is_not_visa_sponsorship`) | As above | **Yes.** On Day 1's claims: 0 contradictions, 4 unverified. 155 of 155 new Anthropic postings carry the company sentence. 0 of 247 new OpenAI postings state visa wording |
| **Export-control eligibility** (entry A) | S7: its own `export_control` claim, only for eligibility wording | Check 3 on the cited span | It is never counted as visa wording (`test_export_control_is_never_counted_as_visa_or_work_authorization_wording`) | — | **Rules only:** 3 OpenAI postings on the Day 1 rerun. No live Day 2 posting was new, so it was not exercised live |
| **The run summary's numbers** | S11, `summary.json` | S12 check 2 recomputes every count; check 4 recomputes lookup counts; `requests_used` is compared with the trace | A report whose numbers differ from the evidence | Recomputed from the raw files and snapshots, never from the trace or the summary | **Yes:** the planted demo (C2), plus `test_s12_catches_a_planted_summary_number` |
| **Decision and score** | S8: the JS3 filter v1.2, pinned | Only the paired injection control (C6). Otherwise **not independently checked in JS4**; the JS3 audit is JS3's evidence | — | — | **Partly:** see C6 |

## 2. The checks that ran

| # | Check | Label | Command | Result | Evidence |
|---|---|---|---|---|---|
| C1 | S12 on Day 1 | LIVE | `run_day.py --live --run-id day1-2026-12-05 --seed 20261205` (S12 runs at the end) | **Passed, 0 problems.** Counts recomputed equal; 893 + 1138 field claims; 10 lookups; memory chain v1–v3 | `checks/day1-2026-12-05/checks.json`, `checks/day1-2026-12-05-RECORD.md` |
| C2 | **Planted summary error: 155 in the trace, 99 in the summary** | PLANTED | `day1_demos.py planted --work <scratch> --out demo/planted-summary-99` | The unchanged copy **passed**. The planted copy **failed with exactly 1 problem:** "anthropic: summary.counts.new = 99, recomputed 155 from the raw listing and postings.v1.json" | `demo/planted-summary-99/` |
| C3 | Lookups against the source | LIVE | S6, inside the Day 1 and Day 2 runs | Day 1: 8 of 8 not-listed gave 404; controls gave 200. Day 2: 2 controls gave 200 | `runs/*/anthropic/lookups.json` and the lookup files |
| C4 | S12 check 8 on Day 1's own claims | AUDIT | `s12_checks.py --run-id day1-2026-12-05 --checks-dir checks/absence-fix-2026-12-05/s12-recheck-day1 --no-record` | **Failed with 17 problems** (14 pay, 3 remote), as intended. 11 unverified, including the 18th known error | `checks/absence-fix-2026-12-05/` |
| C5 | S12 on Day 2, with the two-run diff | LIVE | `run_day.py --live --run-id day2-2026-12-06 --earlier day1-2026-12-05 --seed 20261206` | **Passed, 0 problems.** Diff: 667 / 884 in both runs, 0 only on one side | `checks/day2-2026-12-06/checks.json`, `checks/day2-2026-12-06-RECORD.md` |
| C6 | Injection treated as data, with a paired control | CONSTRUCTED, SEEDED | `day1_demos.py injection --work <scratch> --out demo/injection-constructed` | Injected and control postings got the same decision, score, points and reasons on both boards (review 70; rejected 60). Only the injected one was flagged; the sentence is stored under `quoted_untrusted` only. S12 passed | `demo/injection-constructed/` |
| C7 | CE1 race: the premortem's failure, triggered | TEST | `JS4_CONTENTION=1 python3 ce1_evidence.py --out demo/ce1-race/py<v>` | v1.0's lock **lost A's update** (two "version 2" writes). v1.1's lock **rejected B as stale** (expected 1, found 2) and its rebuild wrote v3 with both. 20 of 20 repeats on each Python | `demo/ce1-race/` |
| C8 | Memory version 1 checked against JS2 | AUDIT | `python3 checks/verify_memory_v1.py` | 21 of 21 PASS: IDs equal JS2's raw files and state (677 / 825); raw hashes equal PLAN §1's pins | `checks/memory-v1-verification.txt` |
| C9 | Planted wrong versions | TEST | `JS4_CONTENTION=1 python3 wrong_versions.py` | **13 of 13 caught**, on Python 3.9.6 and 3.13.5 | `checks/absence-fix-2026-12-05/wrong-versions-contention-py*.txt` and the final audit run |

## 3. The brief's requirements, and where each is shown

| Requirement | Evidence | Result |
|---|---|---|
| PLAN.md written **before** the run | PLAN v1.0 in `9e85a1b3` (2026-11-30 15:30 ET). The first live request was 2026-12-05 22:36 ET | ✓ |
| Reviewed; the reviewer named; criticisms checked | `review/PLAN-REVIEW-2026-11-30.md`: a fresh headless Claude Code session, `claude-opus-5-5`, 2026-11-30 20:31 UTC, $1.43. `review/REVIEW-CHECK.md` covers all 51 findings (Claude checked the factual premises; my verdicts are recorded) | ✓. Who checked what is stated in `SOURCES.md` |
| Steps with inputs, outputs and permissions | PLAN §2; `review/check_plan.py`, check 5 | ✓ |
| Acyclic graph, and "is the order executable?" | PLAN §3; `check_plan.py` checks 2–4 and 6 (all PASS) | ✓ |
| Evidence on the edges, testable by a stranger | PLAN §4, enforced by S12 checks 1–8 | ✓ |
| Stops and refusals; a failed check is not an identical retry | PLAN §5. `test_a_429_is_not_retried`, `test_a_timeout_is_retried_once_after_the_wait`, `test_a_listing_redirect_stops_the_run`, `test_a_404_listing_fails_and_is_never_counted_as_empty`, `test_a_suspicious_drop_is_flagged_and_its_evidence_kept`, `test_the_time_rule_leaves_lookups_not_looked_up` | ✓ |
| Budgets, and who can change them | PLAN §6; `test_budgets_equal_plan_section_6`, `test_config_has_only_allowed_keys`. Used: Day 1 12 of 14 requests, Day 2 4 of 14 | ✓ |
| One counterexample that changed the plan | **CE1** (PLAN §10), shown in C7 | ✓ |
| A later reopening logged, not hidden | **PLAN §10, entry A** (2026-12-05, after Day 1); `checks/day1-2026-12-05-KNOWN-ERRORS.md` | ✓ |
| Evidence matrix; at least 3 checks run; one planted | Sections 1 and 2 above: 9 checks; C2 is the planted one | ✓ |
| Memory versioned | `memory/postings.v1…v5.json`, `notes.v1…v5.json`, `write-log.jsonl`; S12 memory-chain check | ✓ |
| A stale write rejected, and shown | TEST: C7. **LIVE, twice:** Day 1 (Anthropic expected 1, found 2) and Day 2 (expected 3, found 4), each rebuilt once with nothing lost (`memory/write-log.jsonl`; both RECORD files) | ✓ |
| Two-day diff | LIVE Day 1 (2026-12-05) to LIVE Day 2 (2026-12-06): **0 new, 0 missing on both boards**, byte-identical listings 2.5 h apart. Memory from 2026-11-10 (JS2's saved data) to Day 1: 155 / 247 new, 165 / 188 missing | ✓, with the limits in section 4 |
| Fresh is not true | LIVE Day 1: `anthropic:4989155008` and 7 more were in memory (2026-11-10), missing from the listing, and 404 on lookup | ✓ |
| Every remembered fact labeled | `test_every_fact_has_a_source_label`. Memory v5: 1502 `js2-import` and 5075 `live` facts, each with run, raw file, sha256 and path | ✓ |
| Two workers, one notes file; independence discussed | `memory/notes.json` (402 notes from both workers); README, "Are the two watchers independent?" | ✓ |
| Premortem predicted, committed, then triggered | `PREMORTEM.md` in `eac5d175` (2026-12-05 22:20:07 ET), after the race test's commit `6051f268` (21:56:51) and before the first contention run (22:25:44). Sections 1–5 unchanged since (final audit) | ✓ |
| Injection treated as data | C6; `test_injection_is_data_and_changes_no_decision`; `test_posting_text_outside_quoted_untrusted`. LIVE: one real posting flagged ("system prompts"), a false alarm stored as data | ✓ |
| Sign-off with real "Not checked"; driver's seat | `SIGNOFF.md` | ✓ Signed by me on 2026-12-06: 10 "Not checked" items, the driver's seat, and my paragraph on independence |
| README, SOURCES, FRICTIONAL | `README.md`, `SOURCES.md`, `FRICTIONAL.md` | ✓ (FRICTIONAL includes my completed 2026-12-06 reflection) |
| No caches, credentials or real résumé | The fictional persona Priya Nair (JS2, pinned); the final audit's search | ✓ |
| Never applies, emails, messages or logs in | Only GETs to 3 URL patterns (`test_path_allow_list`); both traces list every request | ✓ |

## 4. Known errors and limits of this evidence

- **17 confirmed Day 1 claim errors:** 14 Anthropic pay claims (GBP and EUR ranges) and 3 OpenAI remote claims (a location field says Remote), all "not stated" wrongly. They are confirmed by S12 check 8 on Day 1's own unchanged claims (C4) and listed in `checks/day1-2026-12-05-KNOWN-ERRORS.md`.
  - They stay in Day 1's files and in memory as Day 1 facts.
  - They affected no decision or score, because S8 never reads S7's claims.
- **The ambiguous 18th:** `openai:9635775d…` says "open to remote (US-East)" only in its description. Day 1 said "not stated". Check 8 calls it **unverified**, not an error, because it treats description text as ambiguous. The corrected rules say **unclear**.
- **The limits of the Day 2 comparison:**
  - The two live runs were **2.5 hours apart** (2026-12-05 22:36 → 2026-12-06 01:05 ET), and both listings were **byte-identical**. It cannot tell whether nothing changed or a cache served the same response.
  - Day 2 shows the memory, diff and checks working on a second date, **not** a posting appearing or disappearing.
  - The change over time is from 2026-11-10 (JS2's saved data, labeled `js2-import`) to Day 1.
  - Entry A's corrected rules were **not exercised on live Day 2 data**, because there were no new postings.
- **Missing is not gone:** 157 Anthropic and 188 OpenAI postings are missing since 2026-11-10 but not confirmed gone. OpenAI has no lookup endpoint on the allow-list.
- **Absence is never proven.** Check 8's "holds" means only that its rules found nothing.
- **The checker and the agent share an author.** Both were written by Claude Code. Check 8 was written from the same audit as the S7 fix, so both could miss the same thing.
