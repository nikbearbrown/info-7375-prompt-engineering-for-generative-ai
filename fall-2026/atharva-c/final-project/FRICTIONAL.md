# FRICTIONAL: honest log

*The first section is Claude's factual record of this build session, with commits, written so Atharva can check it against `git log`. **The friction log the rubric grades is Atharva's own account. Write it in the second section.** Do not adopt Claude's entries as your experience.*

## Build session record (Claude, 2026-12-13/14)

| When (UTC) | What was tried | What happened | What changed | Trace |
| :--- | :--- | :--- | :--- | :--- |
| Dec 13 | Claude started the final on the JS5 job-search agent (not asked to) | Atharva corrected it: the final is Seeded Faults | JS5 work moved to branch `final-project-js5-attempt`; fresh `final-project` branch | branch names |
| Dec 13 | Use the `claude` CLI as the model proposer | `Failed to authenticate: OAuth session expired` | built `heuristic` and `replay` proposers; no model output claimed | README "What did not run" |
| Dec 13 | First two-way data split (Jan 1–15 / 16–31) and a profile | profile showed month-half drift (e.g. `extra` values) | changed to three slices so a reserve stays unseen after recovery; the profile look is disclosed in PREMORTEM | `1cb811f` |
| Dec 13 | Contract allowed `date_diff` in expressions | it needs a quoted unit, which the allow-list forbids | removed; durations use `epoch(a) - epoch(b)` (contract edited after commit) | `f8b6d76` message |
| Dec 13 | First test run of `sf/` | `unique_rows` reported 4,999 duplicates on clean data (grouped by nothing); loop required `uses_model` | SQL rewritten as count − count distinct; `getattr` default | `f8b6d76` |
| Dec 13 | Two test expectations | a range test had min/max inverted; the GOOD suite keeps 7 tests, not 8 (one is redundant) | tests corrected, code unchanged | `f8b6d76` |
| Dec 13 | Failure cases | FC10 predicted "missed", actually caught: the heuristic copies observed codes (0–4), not the dictionary (0–6) | kept as a wrong prediction | `fc09f0c` |
| Dec 13 | First real heuristic run | 2/8 dev faults: 30 proposals truncated to 12, never re-offered | heuristic hands tests over in batches; v0 run kept | `853e38b` |
| Dec 14 | Evaluate on held-out (the trigger) | 1/8 held-out; 3 noisy; the main cause was the loop pruning column tests as "redundant", which the premortem did not predict | recorded; recovery left to Atharva | `747001c` |
| Dec 14 | Independent reviewer subagent on `8957e8a` | 8 findings, including a high one: rationale text could inject SQL into exported dbt tests; also, FC08 had read the reserve slice | 9 regression tests committed failing, then fixes for 1–6 and the FC08/evaluate parts of 7–8; fingerprint v2 made the old proposal stale, so a fresh run was made (`run-20261214-heuristic-v2`) | `905392b`, `c7a14d2`, next commit |
| Dec 14 | Act on the film feedback (worked example, detectability, seeds, false-alarm denominator, targets) | the new tests caught a bug in `detectable()` (it reused an existing table); after the fix, 16/16 faults detectable; the seed spread was flat; the targets were not met | `--seeds`, `--baseline`, `sf.explain`, oracles | `29efd5a`, `7e84694` |

**Unresolved:**

- No model run.
- No human approval.
- The `redundant` rule is a design question, not fixed.
- FC09-type faults are invisible to per-column tests.

## My log (Atharva)

*TODO-ATHARVA: what you tried, what happened, what you checked or changed, and what you accepted, modified or rejected from Claude, with commits. An unsuccessful attempt counts. Invented struggle does not.*
