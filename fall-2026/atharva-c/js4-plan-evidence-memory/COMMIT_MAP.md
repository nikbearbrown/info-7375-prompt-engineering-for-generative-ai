# COMMIT_MAP

The JS4 work was built in a local repository and copied onto this branch on 2026-11-30 with `git cherry-pick -x`. Cherry-picking gives every commit a new hash but keeps its original author date, message and content; the folder on this branch is identical to the local one. The documents in this folder (PLAN, REVIEW, FRICTIONAL, SOURCES, SIGNOFF, README, MEMORY, WORKERS, EVIDENCE_MATRIX, PREMORTEM) cite the **local** hashes. This table maps each one to its commit on this branch, and every commit message on this branch ends with `(cherry picked from commit <local hash>)`.

| Local hash (cited in docs) | This branch | Date | Commit |
|---|---|---|---|
| `3586d97` | `7bcfc5c5` | 2026-11-29 | JS4: PLAN.md v1.0 and plan.json before any JS4 code or run; JS3 modules and Nov 23 seed run copied unchanged |
| `bacab72` | `b70e7c8b` | 2026-11-29 | JS4: memory store tests, committed alone before agent/memory.py (fail on import) |
| `874f287` | `113e1e1d` | 2026-11-29 | JS4: agent/memory.py — versioned store with compare-and-swap, lock file, history, rejection log; 10/10 memory tests pass |
| `8f69606` | `150bfea5` | 2026-11-29 | JS4: PLAN v1.1 after Claude review (verbatim review + REVIEW.md verification); failed-board counterexample scopes S4 per ok board; edges derived from plan.json (27); budget keys; policy writes state/ notes/; liveness, scorers, plan_check + 14 tests (written after code) |
| `12b1f6d` | `95622a56` | 2026-11-29 | JS4: run-logic tests (diff scoping incl. failed board, edge checks, planted count, pay/sponsorship/live/location checks, notes rebase, injection) committed before the code; REVIEW.md wording fix |
| `b0d3239` | `0df5056f` | 2026-11-29 | JS4: diff (per-ok-board scoping), notes (two workers, rebase once), claims (generator), verify (checks from raw), edges (a condition per artifact); 46/46 tests pass |
| `1efc79b` | `1c79c20c` | 2026-11-29 | JS4: agent/run.py (S0-S9 with edge checks), end-to-end fake-world tests incl. failed-board counterexample and stale write; unique run ids (the notes edge check caught a fixed-id collision); PREMORTEM.md prediction committed before the trigger |
| `21ac964` | `684b91d1` | 2026-11-29 | JS4: Day 1 SEEDED run (replay of Nov 23 responses): 400 postings, 116 claims verified, memory v1, notes v1-v2 |
| `c6cdb4e` | `43da0dee` | 2026-11-29 | JS4: premortem triggered (lost update without CAS, rejection + rebuild with CAS, injection stored as data); results appended below the pre-committed prediction |
| `0525e5a` | `42d47975` | 2026-11-29 | JS4: Day 2 LIVE run run-20261130-044309Z: 399 postings, 22 new, 23 not listed, 20 liveness GETs (15 live, 5 gone), 123 claims verified, memory v2, notes v3-v4 |
| `6f87cda` | `451e5e2a` | 2026-11-29 | JS4: replays skip live liveness (fix after unplanned 20 GETs in the stale-write rerun); stale write rejected on real memory; planted errors (count:new 99 vs 22, listed:affirm 99 vs trace 218, pay, live, sponsorship) caught; sponsorship misreading gap shown; two-day memory diff (5 fresh-is-not-true); worker independence measured |
| `34c3401` | `3b56d412` | 2026-11-29 | JS4: write-ups drafted by Claude for my review (README, EVIDENCE_MATRIX, MEMORY, WORKERS, SOURCES, FRICTIONAL, SIGNOFF unsigned); PLAN v1.2 post-run log; failed claude -p attempt kept |
| `ba6267e` | `c3b65429` | 2026-11-30 | JS4: my rewrites and checks; SIGNOFF signed (Atharva C., 2026-11-30) |
| `b3b8b3e` | `49a7f343` | 2026-11-30 | JS4: FRICTIONAL dated entries in my own words (Claude's session record kept and labeled); SIGNOFF driver's seat — the decisions that were mine |
| `a333a03` | `fb2d06b9` | 2026-11-30 | JS4 v1.3: pay-tier tests committed before the code (real Affirm/Robinhood/Wealthfront excerpts; v1.2 first-range claim must fail the tier check) |
| `40fbc73` | `183faf4a` | 2026-11-30 | JS4 v1.3: pay claims list every tier with its label; check_pay_tiers counts $ ranges in the raw text (--strict-pay for old claims); agent.paytiers before/after on saved Day 2: v1.2 12/16 fail, v1.3 0/16; 62/62 tests |
| `a45ba4d` | `5461e52d` | 2026-11-30 | JS4 v1.3 docs: PLAN v1.3 changelog (after the runs), EVIDENCE_MATRIX row 8 + runs, SIGNOFF Not checked #4, README commands/counts, SOURCES counts, FRICTIONAL session record |
| `c383745` | `93274153` | 2026-11-30 | JS4: FRICTIONAL session record wording |
| `831abec` | `fce2abbc` | 2026-11-30 | Local copy of this branch's COMMIT_MAP/README commit (synced back after the push; same content as `fce2abbc`) |
| `fff21c2` | `726e4451` | 2026-12-05 | JS4: two more postings checked by hand (Dec 5: robinhood:7263592, wealthfront Backend Engineer; Lever one-city location gap -> SIGNOFF Not checked #8); FRICTIONAL Unresolved/still-open in my words; SOURCES 'My role' brought up to date |

The COMMIT_MAP commits were added on the branch after the cherry-picks (`fce2abbc`, and the one after the 2026-12-05 cherry-pick), so they have no separate local hash.
