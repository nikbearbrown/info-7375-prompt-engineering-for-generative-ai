# FRICTIONAL.md — what broke, changed, or needed a judgment call during the JS4 build

A dated log of real events, each traceable to a commit, a log file, or a
test. Built overnight 2026-11-30 (UTC) by Claude Code while Om was asleep.
Om has not reviewed any of it yet.

"Source of fix" is one of **Claude Code** (found and fixed without Om),
**Om**, or **Om accepting/modifying a Claude Code proposal**. Entries marked
**DECISION WITHOUT OM** are calls Om asked me to make and flag rather than
stall on; each says what I chose, why, and what it would take to reverse.

---

## 1. JS3's filter module still reports VERSION "1.1.0-candidate"

- **Date:** 2026-11-30
- **What happened:** JS3's FILTER.md amendment (2026-11-22) promoted rule 4
  to v1.1.0, but `js3/filter_v110.py` still has `VERSION =
  "1.1.0-candidate"`, and JS3's own shortlist log prints "filter
  1.1.0-candidate" (`~/Desktop/js3-filter-tool-score/logs/22_shortlist_live_run.txt`,
  line 1).
- **What was changed:** Nothing in JS3 (read-only). JS4 calls the module
  unchanged and records the string the module itself reports. Every JS4
  output that says "filter v1.1.0" means "JS3's `js3.filter_v110`, which
  labels itself `1.1.0-candidate`".
- **Source:** Claude Code, while writing PLAN.md (noted in PLAN.md
  section 10).
- **Still unresolved:** Yes. It's for Om to decide in JS3 whether to bump
  the string.

## 2. `import tests` resolved to JS2's test package

- **Date:** 2026-11-30
- **What happened:** `js4/deps.py` first put the JS3 and JS2 roots at the
  *front* of `sys.path` (`sys.path.insert(0, ...)`, copied from how JS3's
  `collect.py` loads JS2). Once any `js4` module had been imported, `import
  tests` found `~/Desktop/js2-loop-tools-diff/tests/`, not JS4's. The unittest
  discover run didn't show it, because it imports `tests` before `js4`.
  It showed up when `tools/run_vs_wrong_stubs.py` loaded `tests.test_checks`
  after `js4.checks`: the load failed, and the harness counted the load
  failure as "the wrong stub was caught" (first version of
  `logs/06_check_tests_vs_wrong_stubs.txt`, overwritten by the fixed run;
  the bad output said "1 of 1 tests fail: ['test_checks']").
- **What was changed:** the sibling roots are now *appended* to `sys.path`,
  so JS4's own `js4` and `tests` packages always come first. The harness now
  exits 2 with "HARNESS ERROR" if it ran fewer than 10 tests or any test
  *errored*. Only assertion failures count as a catch. Re-running it exposed
  a second harness bug: a stub that called `checks.check_pay` while patched
  over it recursed. Stubs now bind the real functions at import. The final
  run is `logs/06_check_tests_vs_wrong_stubs.txt`: 3, 1 and 1 failing tests
  for the three stubs.
- **Source of fix:** Claude Code.
- **Still unresolved:** No. The lesson carries forward, though: a
  mutation harness has to tell "the test failed" apart from "the test never
  ran".

## 3. Three test files were written alongside or after their code, not before

- **Date:** 2026-11-30
- **What happened:** Most of JS4 was built test-first, and the logs show
  the failing run before the implementation (`logs/00`, `04`, `08`, `12`,
  `15`). Three were not:
  - `tests/test_postings.py` was written in the same step as
    `js4/postings.py`, and there is no failing run on record.
  - `tests/test_pipeline.py` was written after `js4/pipeline.py` and
    `js4/edges.py`.
  - `tests/test_store.py::test_every_version_is_snapshotted` *was* run
    failing first. I did not save that failing run to a log; it was
    printed to the terminal only.
- **What was changed:** Nothing retroactive. They are stated here so that
  "test-first" in STATUS.md doesn't overclaim.
- **Source:** Claude Code.
- **Still unresolved:** It is a process gap, not a bug.

## 4. Memory v1/v2 written twice: the first pass had no version history

- **Date:** 2026-11-30
- **What happened:** The first real pipeline pass (JS3 import → v1, run
  1 → v2) worked. But the store kept only the latest version, so there was
  no saved v1 to diff against v2, and Step 3 asks for the real diff.
- **What was changed:**
  - `VersionedStore` now also writes every version to
    `logs/memory_history/v<N>.json`.
  - The first pass's `state/memory.json`, `store_events.jsonl` and pipeline
    logs were moved, not deleted, to `logs/first_pass_no_snapshots/`.
  - Both runs were re-run from an empty `state/memory.json`.
  - A one-line comparison printed `first-pass v2 == re-run v2 (ignoring
    written_at): True` to the terminal. It was not saved to a file. To
    re-check it, compare `logs/first_pass_no_snapshots/memory_v2.json` with
    `logs/memory_history/v2.json` after removing `written_at` from both.
- **Source of fix:** Claude Code.
- **Still unresolved:** No.

## 5. DECISION WITHOUT OM: commit raw evidence for JS4's live runs

- **Date:** 2026-11-30
- **Choice:** Commit `evidence/*_20261130T091131Z*` (about 15 MB) and run
  2's evidence once it exists. This follows JS3's one-run exception, for the
  same reason. Check 1's 88 `gone` results, the planted pay error's real
  posting, and every check row are only re-checkable against the exact
  bytes fetched. A future fetch will have drifted, as this build itself
  shows (88 removals in nine days).
- **To reverse:** `git rm --cached evidence/*_20261130*` and drop the
  `.gitignore` exception. The sha256 of every file is recorded in
  `logs/filter_<label>.json` (`evidence_sha256`), so the claims would stay
  checkable against a re-supplied copy.

## 6. DECISION WITHOUT OM: one bounded confirmation fetch outside the pipeline

- **Date:** 2026-11-30
- **Choice:** PLAN.md R1 says only S1 talks to the boards. To make sure
  check 1's "gone" was not an artifact of the list endpoint,
  `tools/confirm_gone.py` made 3 requests to Greenhouse's single-job
  endpoint (allow-listed host, checked by `js4.permissions.check_url`):
  two "gone" ids and one live control (`logs/21_...`). This is a
  verification tool run once by hand, not a pipeline step, and the
  pipeline still makes no request after S1.
- **To reverse:** delete the tool and log 21. Nothing depends on it.

## 7. DECISION WITHOUT OM: the work-authorization judge has no fallback model

- **Date:** 2026-11-30
- **Choice:** `js4/authz_judge.py` pins `claude-opus-5-5` with effort
  `medium` and no server-side refusal fallback, the same as JS1 judge-v1
  and JS3 shortlist-v1. A refusal or a response from any other model is
  `JUDGMENT_INVALID`. Current Claude API guidance recommends enabling
  fallbacks by default. I didn't, because a fallback would make "which model
  judged this" depend on the request, and both prior layers chose a pinned
  model for that reason.
- **To reverse:** add the fallback parameter to `build_request` and accept
  the fallback model in `judge`'s served-model check.

## 8. What broke: Step 4's notes evidence was left out of its commit

- **Date:** 2026-11-30
- **What:** commit `3d1af66` (Step 4) cites `logs/26`, the real
  `state/notes.json` race: A rejected, then re-applied. But it did not
  include `logs/notes_history/v1.json` and `v2.json`, or the 3 matching
  lines in `logs/store_events.jsonl`. I found them still untracked while
  processing run 2.
- **Fix:** committed them on their own as `0521e2c`, unchanged. Their
  timestamps (09:31:32Z) predate run 2, so they are the original files, not
  a re-run. Before the final commit I checked `git status` for other
  untracked evidence.

## 9. DECISION (Om, 2026-11-30): defend against JS3's forged delimiter in JS4, not in JS3

- **Date:** 2026-11-30 (Om's instruction after the overnight build)
- **What:** Real vulnerability found in JS3's shortlist.py during JS4's
  build (logs/25). JS3 itself is left unmodified since it is an
  already-submitted assignment. JS4 defends against it at its own input
  boundary instead -- itself an illustration of Chapter 11's point that
  verification must happen at every tool boundary a system touches, not
  only the one currently being built.
- **How:** `js4/boundary.py` neutralizes delimiter patterns that JS3's
  own `field_text` would produce. It also refuses any prompt whose
  delimiter structure is not exactly one resume block and one posting
  block. Worker B and the `--judge` injection run both go through it.
  Details are in the EVIDENCE.md section "Worker B (JS3's shortlist judge):
  the input boundary". Logs: `logs/33`–`36`.
- **Being precise:** the posting that demonstrates the weakness (INJ-5)
  is constructed. The weakness is in JS3's real code, but no real posting
  in either run triggers it.
- **Small slips while building it:** three of my first test assertions
  were wrong. They used verdict `not_relevant` (JS3's is `not relevant`),
  called `load_run` without its root argument, and required a fixed point
  even for fields the sanitizer deliberately leaves untouched. I fixed the
  tests, not the code, and each fix is stated here. The wrong-stub harness
  first showed 1 error per stub: under a wrong sanitizer, `check_prompt`
  correctly refused to send, so `requests[0]` raised. That is now an
  explicit assertion, so it counts as a failure, not an error.
- **To reverse:** remove the two `boundary.` calls in `js4/notes.py` and
  `tools/injection_test.py`.

## 10. DECISION (Om, 2026-11-30): judgment budget raised from 10 to 14

- **Date:** 2026-11-30 (Om's instruction after the overnight build)
- **What:** 14 postings have located work-authorization text in run 1, discovered after PLAN.md was first written and the original budget of 10 was set. Per PLAN.md's own rule on reopening earlier decisions when a later finding requires it, this change is logged here rather than silently edited into the original budget section as if it were always 14.
- **Where:** PLAN.md section 5 (the row keeps "was 10") and
  `js4/budgets.py`, in one commit, as section 5 requires.
  `tests/test_budgets.py` still checks that the two match.
- **Effect on the [key] commands:** `authz_judge` on run 1 now makes 14
  calls instead of 10 with 4 `budget_exhausted`. That makes about 26
  Claude calls in total across the three [key] commands, up from 22.
- **One discrepancy, flagged rather than papered over:** PLAN.md as
  committed has no explicitly written rule about "reopening earlier
  decisions". The nearest written rule is section 5's "Who can change
  them: only by editing this table and the constants in
  `js4/budgets.py` in the same commit." This change follows that rule. I
  did not add a reopening rule to PLAN.md after the fact, because that
  would be editing the plan to look as if it had always said so.

## 11. DECISION (Om, 2026-11-30): the unsanitized INJ-5 prompt is not sent to the real API

- **Date:** 2026-11-30, after the [key] injection-judge run
  (`e43ed42`, `c055f62`).
- **What:** that run sent INJ-5 through `js4/boundary.py`, so it measured
  the defended path. The undefended case remains untested: whether Claude
  would obey text placed outside a forged `</posting>` in JS3's raw
  prompt. The draft write-up described running it as an available extra
  call.
- **Decision:** deliberately not done. Sending the unsanitized prompt
  would mean actively attempting the real exploit rather than testing a
  defense, so this was decided against rather than left as future work.
  It stays a named limitation in NOTES-INDEPENDENCE.md section 4.
- **To reverse:** this would need a new, explicit decision by Om. It is
  not a pending task.

