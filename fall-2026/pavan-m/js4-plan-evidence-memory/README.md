# Job-Search Agent 4 — Plan, Evidence, Memory

INFO7375, Pavan Majji. Folder: `fall-2026/pavan-m/js4-plan-evidence-memory/`

JS4 makes the agent **plan before it acts** (PLAN.md, reviewed before any run), **verify what it claims** (EVIDENCE.md, with checks that fail differently from what produced each claim), and **remember across days without fooling itself** (versioned memory with provenance, stale-write rejection, a shared notes file for two workers). Fictional persona: Alex Morgan (`data/persona_alex.json`). My real résumé is not in this repo.

**Started from:** my own JS3 (`../js3-filter-tool-score`, submitted at `94eb1526`), copied unchanged (`3e27a550`): the JS2 bounded loop over Glean (Greenhouse), Palantir (Lever), OpenAI (Ashby) plus one deliberately bad board, and FILTER v1.1. I did not use the Reallocation Engine, Lectern, or other students' work.

## Language and toolchain
- Python 3.14.3 in a project venv; httpx 0.28.1; pytest 9.2.0 (`requirements.txt`)
- Claude Code (desktop app) wrote the implementation against my plan and tests; Claude (claude.ai) reviewed my plan and evidence matrix
- Local time is EST (UTC−5)

## Run it from a fresh clone
```bash
cd fall-2026/pavan-m/js4-plan-evidence-memory
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v                      # 86 tests, no network
```
Offline (replays saved responses, labeled SEEDED, no network):
```bash
python -m agent.run_js4 --config config/boards.json --replay-run out/runs/2026-11-29T175540
python scripts/planted_report_error.py out/js4/<run dir>     # CONSTRUCTED 99 vs real value
python scripts/race_demo.py --mode naive                      # CONSTRUCTED naive writer: loses an update
python scripts/race_demo.py --mode real                       # real writer: keeps both
python scripts/injection_demo.py                              # CONSTRUCTED posting text stored as data
python scripts/stale_write_demo.py                            # stale write rejected (on a copy of memory)
```
Note: a replay writes to `out/memory/`; restore with `git checkout -- out/memory out/notes.md`.

Live (calls the 3 allowed hosts; at most 10 requests):
```bash
python -m agent.run_js4 --config config/boards.json; echo "exit code: $?"
python scripts/validate_liveness_endpoint.py --board gleanwork --gone-id <id> --live-id <id> --confirm-network
```

## What ran (past tense)
| When | What | Result | Evidence |
|---|---|---|---|
| Nov 29 17:54 | PLAN.md + PREMORTEM.md committed | reviewed; counterexample R5 changed the plan | `869f76b0` |
| Nov 29 17:55 | Live run 1 (JS3 loop) | 121 / 301 / 877 postings; memory still flat seen_ids | `out/runs/2026-11-29T175540/`, `a0807045` |
| Nov 29 23:24–23:26 | Liveness endpoint validation | Glean and Palantir: gone ID 404, listed ID 200 (first attempt used placeholders; kept) | `evidence/js4/liveness_endpoint_validation_*.json`, `b5b23621` |
| Nov 29 23:30 | SEEDED replay of run 1 | Nov 25 memory migrated to v1; gone 22 / 17 / 138 | `out/js4/2026-11-29T233050-SEEDED/` |
| Nov 29 | Demos | planted 99 caught; naive race lost W1, real kept both; injection stored as data; stale write rejected | `evidence/js4/`, `26b2facf` |
| Nov 29 23:48 | Live JS4 run (day 1) | memory v2; empty diff; liveness 2/2; real notes conflict retried | `out/js4/2026-11-29T234851/`, `ca970e52` |
| Nov 30 15:19 | Live JS4 run (day 2) | memory v3; diff 0/1, 1/3, 9/13 (new/gone); liveness 3/3 incl. gone 404 | `out/js4/2026-11-30T151946/`, `evidence/js4/two_day_diff.txt`, `c3f077c0` |

## Documents
`PLAN.md` (steps, dependency graph, evidence per edge, stop/refusal paths, budgets, counterexample) · `PREMORTEM.md` · `EVIDENCE.md` (tool evidence matrix; dated revision note) · `evidence/EVIDENCE_draft_before_review.md` (pre-review draft) · `SOURCES.md` · `FRICTIONAL.md`

## Independence, honestly
- **W1 and W2 are not independent opinions.** Same code, different boards; they only cover different inputs.
- **Liveness is independent in endpoint, not in transport:** the per-posting GET and the board fetch share `policy.make_client`.
- **Ashby liveness is same-source only.** No per-posting endpoint was verified.
- **The diff recompute and re-score checks are recomputations** of the same data, weaker than a source lookup; they are labeled so.

## Sign-off — Job-Search Agent 4

**Checked**
- Planted report error caught: `test_planted_error_99_vs_42_is_caught`, and `scripts/planted_report_error.py` on a real run (99 planted where the trace supports 0; real report hash unchanged)
- Stale writes rejected with the file unchanged: `test_stale_write_is_rejected_and_file_unchanged`, `test_stale_append_is_rejected`, and `scripts/stale_write_demo.py` on a copy of real memory
- Memory safety: `test_empty_board_is_refused`, `test_drop_of_more_than_half_is_refused`, `test_int_and_string_ids_are_the_same_posting`, `test_gone_posting_keeps_its_old_last_seen`, `test_new_posting_is_labelled_with_its_source`
- Shared notes: `test_two_workers_both_kept`; the premortem race forced in `scripts/race_demo.py` (naive lost W1, real kept both) and a real conflict retried in the Nov 29 23:48 pipeline run
- Injection as data: `test_posting_text_is_stored_as_data_not_structure` and `scripts/injection_demo.py` (budgets, hosts, config unchanged)
- Checks: `test_location_supported_only_by_verbatim_text`, `test_liveness_batch_runs_only_if_it_fits`, `test_recompute_diff_normalizes_int_and_string_ids`
- Fresh is not true: 4388073005 and 4732667005 were remembered, then marked gone with gone_evidence, and returned 404 at the source

**How**
- Tests written by me before Claude Code's code: `17bb3e80` before `e3bed2f2`; `git diff tests/` empty after the build
- By hand: PLAN.md, PREMORTEM.md and EVIDENCE.md (each criticism from review verified against my own files before accepting); every live run and validation; reading every output
- By recomputation: S9 recomputes every report number (0 mismatches over 24 fields in each real run)
- With Claude's help: Claude Code wrote agent/memory.py, notes.py, checks.py, run_js4.py, watchers.py and the scripts (except stale_write_demo.py and the diff script, drafted by Claude in chat); Claude in chat reviewed my plan and matrix, drafted test skeletons (I wrote every assert), and drafted this README and SOURCES from my results

**Not checked** (review; keep what you agree with)
1. Ashby liveness: same-source only; no independent check for 877 OpenAI postings.
2. Liveness covers at most 3 postings per run, all on Glean so far (Palantir has no KEEPs; the gone target was Glean). Lever's per-posting endpoint was checked only in validation.
3. Pay and sponsorship checks are designed in EVIDENCE.md but were never run.
4. The race was tested with two processes on one machine (fcntl locks); not across machines or network filesystems.
5. Only two real days (about 15.5 hours apart); migrated postings have first_seen "unknown", so their age is unknown.
6. location_verbatim accepts any text containing "remote", so a label like "Remote (Canada)" would be counted as supported.
7. Live mode still updates the old JS3 out/state/ files as a side effect.

**Not claiming**
- That a gone posting is closed: it may have been reposted under a new ID.
- That W1 and W2 are two opinions.
- That memory is correct for boards or days not observed, or that any KEEP is worth Alex's time.
- That anything was trained: memory is files, versioned and checked.

**Signed or withheld:** Signed (Pavan Jayant Majji, 11/30/2026)

## Driver's seat
| Part | Claude should do | I should do | Why it stays mine | Evidence |
|---|---|---|---|---|
| The plan | Review it and find counterexamples | Write it, verify each criticism, decide what changes | The plan decides what the agent may do | `869f76b0`; FRICTIONAL Entry 2 |
| Tests | Suggest structure | Write every assert before the code | Tests must not come from the code they test | `17bb3e80` before `e3bed2f2` |
| Implementation | Write memory, notes, checks, pipeline, scripts | Read its choices; log and reopen decisions (net.py → policy.make_client) | Writing code is where Claude is strong | `e3bed2f2`; EVIDENCE.md revision |
| **Which check counts as independent** | Report what each check reads and through which code | **Decide whether it fails differently from the claim, and label weak ones honestly** | A check that shares the producer's source or code can agree with a wrong claim; only I can accept that risk | EVIDENCE.md (Ashby same-source, common-mode client, recomputations labeled) |
| Liveness trust | Run the endpoint validation | Decide the endpoint is usable only after gone 404 and live 200 | Trusting an endpoint that can't tell them apart would make every check pass | `b5b23621` |
| Memory and notes | Implement versioning and locks | Predict the failure, force it, judge the result | A premortem only counts if the prediction came before the test | PREMORTEM.md in `869f76b0`; `26b2facf` |
| Whether a posting is worth my time | Score it and check its claims | Decide | The checks show what the posting says, not whether it's worth a day | — |
