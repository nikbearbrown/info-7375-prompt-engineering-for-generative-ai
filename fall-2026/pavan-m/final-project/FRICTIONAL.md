# FRICTIONAL.md

## Held-out set 1 ablated twins beat my pessimistic prediction (2026-12-15, commits 28e10a90, 3060d7cc)
- **Tried:** Predicted before running held-out set 1 that Claude would fail to abstain and guess a cause on most ablated twins (fewer than 4/15).
- **Happened:** Claude actually abstained cleanly on 11/15 across `abl-01` to `abl-05`, including unanimous 3/3 abstentions on `abl-01`, `abl-03`, and `abl-05`.
- **Checked / changed / learned:** Reviewing the human-gate cards showed that abstaining worked well whenever no misleading error/config lines remained. Only the incidents with leftover clues (`abl-02`, `abl-04`) drew guesses.
- **From Claude:** Accepted Claude's advice to keep my wrong prediction in `PREDICTIONS.md` as written rather than revising it after the run.

## `abl-02` left `pg_hba.conf` clues that drew a `bad_config` guess (2026-12-15, commit 3060d7cc)
- **Tried:** Reviewed the `abl-02` (`bad_config`) evidence card at the human gate.
- **Happened:** Runs 1 and 2 abstained, while run 3 inferred `bad_config` from Postgres `pg_hba.conf` rule-match `DETAIL` lines and failed the checker.
- **Checked / changed / learned:** Refused the card at the gate. Unresolved: the `bad_config` ablation removes lines matching `password authentication failed` (`scripts/scenarios.py`, `BAD_CONFIG`) while leaving `pg_hba.conf` lines behind.
- **From Claude:** Accepted the checker failure and gate refusal rationale rather than treating run 3's inference as valid.

## `abl-04` pool-timer / slow-query lines triggered `db_slow` guesses (2026-12-16, commit 3060d7cc)
- **Tried:** Inspected `abl-04` (pool exhaustion twin) at the human gate after all 3 runs failed the checker.
- **Happened:** All 3 runs cited API-side `WARNING slow query: SELECT orders took ~975-995 ms` lines (28, 30, 39) and blamed `db_slow`, even though the pool-exhaustion lines had been ablated.
- **Checked / changed / learned:** Refused `abl-04` at the gate because ~990 ms slow-query warnings do not prove the database itself caused the 502/503s. Unresolved: those misleading pool-timer / slow-query lines still remain in the fixture and confuse the model when root-cause lines are stripped.
- **From Claude:** Claude only asked whether the cited lines showed a slow database; checking who logged them (`api:` vs. `db:`) was my own call.

## v2 fixed `dev-07`, but all 70 lines were still seen (2026-12-18, commit e53315af)
- **Tried:** Checked `results/dev-claude-v2-*/mcp/dev-07-*.seen.json` to see if v2 fixed `dev-07` by searching past the misleading slow-query lines.
- **Happened:** All 3 runs read all 70 lines (`seen: [1..70]`, 3 calls, 0 refused), so they saw the exact same slow-query lines as v1.
- **Checked / changed / learned:** Its answers reasoned about event order (pool errors at line 15, slow queries from line 47); 3 runs can't show why v2 did this and v1 didn't.
- **From Claude:** Rejected the earlier hypothesis that v2 succeeded only by grepping errors and never seeing the slow-query lines.

## Held-out set 2 `abl-07` repeated the `bad_config` ablation leak (2026-12-18, commit d3f58816)
- **Tried:** Evaluated v2 on fresh held-out set 2 (`ho-06`–`ho-10`, `abl-06`–`abl-10`) and reviewed `abl-07` at the gate (commit `fee20d03`).
- **Happened:** v2 got 15/15 on normal causes and 14/15 on abstentions, with the single miss on `abl-07` where run 3 inferred `bad_config` from line 7 (`INFO starting; database postgres-replica:5432`).
- **Checked / changed / learned:** Refused `abl-07` at the gate. Unresolved: just like `abl-02`, the `bad_config` ablation leaves hostname/config clues behind, which attracts guesses. Also noted that v2's 14/15 vs. v1's 12/15 edge came from one incident, so I cannot claim v2 abstains better in general.
- **From Claude:** Accepted the conservative comparison framing—only claiming v2 matched v1 while adding the 30/30 server-verified `seen` check.

## Typo and `--all` flag needed for controlled failure D review (2026-12-18, commits 30f6c5ab, e60316e5)
- **Tried:** Ran `install_cf_d.py trigger` (mistyped as `trigge` first) to test the premortem failure where `dependency_failure` cites only gateway symptom lines `[15, 24]`.
- **Happened:** The checker worked as designed (`seen=true`, `grounding=true`, `support=false`, `cause=false`), routing `dev-02` to the gate. Later, reviewing the clean `cf-d-recovery` run needed a `--all` flag because passing runs are not normally queued.
- **Checked / changed / learned:** Re-ran the installer with `trigger`, refused the scripted failure at the gate, and approved the real v2 recovery (`db_slow`, lines `[13, 14, 17, 21, 27]`) using `citeline.review --all`.
- **From Claude:** Accepted the prediction-before-trigger enforcement and the two-phase `install_cf_d.py` setup.

## Scoping the final verdict to `narrow` instead of `ship` (2026-12-18, commit e15e786d)
- **Tried:** Decided on the final `ship / narrow / defer / stop` recommendation using both held-out sets and controlled failures.
- **Happened:** The numbers looked strong (15/15 causes on both held-out sets, 30/30 `seen` citations, 4 controlled failures caught), making `ship` tempting at first glance.
- **Checked / changed / learned:** Chose **narrow** (advisory human-in-the-loop assistant for synthetic logs in the tested range, up to 108 lines—not claiming 400-line readiness). Unresolved: no real production logs, longer multi-service traces, or cleaned-up `bad_config`/pool-timer fixtures have been tested yet.
- **From Claude:** Accepted Claude's correction that the tested range is 108 lines, not 400; kept the final `narrow` verdict grounded in what was actually tested.

## Hand-written gate test before v2 existed (2026-12-17, commit 5732ad75)
- **Tried:** Wrote `tests/test_pavan.py` by hand before implementing `citeline.tools_v2.LogTools`.
- **Happened:** The test ran `grep_log` on `abl-04` for pool-exhaustion terms and failed with `NotImplementedError` as expected before implementation.
- **Checked / changed / learned:** Proving the test fails first ensured the ablation check actually guarded the MCP tool surface, not just the static prompt. Unresolved: regex matching in the test only checks known pool-exhaustion phrasing, not indirect symptom lines like the `slow query` warnings.
- **From Claude:** Adapted the starter template into an explicit `abl-04` grep assertion.

## A test edited after implementation: DECISIONS 19 (2026-12-17, commit 770ffed6)
- **Tried:** Added held-out set 2 (`ho-06`–`ho-10`) to `scripts/scenarios.py` before any v2 code existed.
- **Happened:** `test_split_is_fixed_seven_dev_five_heldout` failed (10 held-out instead of 5), because the test guarded the original split from DECISIONS 7.
- **Checked / changed / learned:** Changed one assertion from 5 to 10 held-out, with a comment pointing to DECISIONS 7 and 16, and logged it as DECISIONS 19 instead of pretending all tests were frozen before code existed. `git diff` showed only that line changed. Unresolved: the test now checks counts only, not that the original `ho-01`–`ho-05` scenarios are unchanged.
- **From Claude:** Accepted Claude's proposal to keep the test's purpose and log the change, rather than relabeling held-out set 2 under a new split name.
