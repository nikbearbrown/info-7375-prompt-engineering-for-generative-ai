# VERIFICATION — DayThread final project

One block per important claim. A claim is listed only once a check has actually run. Claims about
the DayThread system will be added as it is built. Field labels follow the Frictional tool's
VERIFICATION fields (`course_evidence.py` @ ad1df6f); the course repo has no VERIFICATION
template. Related: [FRICTIONAL.md](FRICTIONAL.md) · [packet/](packet/brief.md).

External revisions in this file. Two identifiers here are not commits of this folder, so a history check
run on `fall-2026/aditya-r/final-project` does not find them. The course base is
`5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c`, the commit of the course repository's `origin/main`
(2026-12-16 14:20 −05:00) from which branch `aditya-r/final-project` starts
([course repository at that commit](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c)). Links from this folder to the earlier
films and to course pages are pinned to it. The Frictional revision is
`ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (version 0.2.0), a commit of the separate Frictional
repository, used only as an external review tool ([nikbearbrown/frictional at that commit](https://github.com/nikbearbrown/frictional/tree/ad1df6f110f1aa4a0853dd769cd9fefd281c1be4)).
Every other hash in this file is a commit on branch `aditya-r/final-project`. That branch has
not been pushed yet, so those commits resolve only in a clone that has the branch.

---

## V-01 — The October replay records are unchanged since their pre-run hashes (2026-12-16)

**Claim:** The replay inputs and Aditya's recorded review, which this project cites as historical evidence, are the files that existed at the time.

**Candidate revision or content identifier:** content hashes (SHA-256) of the files in `../final-project-film/replay/`, read from the Film 1 submission folder on Aditya's machine and the posted copy at course-repo `5a2d1cb`.

**Input sources / fixtures:** `fixture/day1_transcript.txt`, `fixture/fixture.json`, `PRE-RUN.md`, `runs/20261025T135900/aditya_review.json`.

**Environment and exact commands:** macOS 27.2.1 arm64; `shasum -a 256 fixture/* PRE-RUN.md` in `final-project-film/replay/`.

**Acceptance criteria:** fixture hashes equal the values listed in PRE-RUN.md §6; the PRE-RUN.md hash equals the prefix `dd451892…793b` recorded in RESULTS.md.

**Expected result:** `9e73fda7…a6c3` (transcript), `09be31de…e617` (fixture.json), `dd451892…793b` (PRE-RUN.md).

**Observed result:** `9e73fda76992b78cac705d1ede044958fec259174f8304f2fe1f911af5d2a6c3`, `09be31de5aaa426cd387989216ea32d20442191adaa6189fa897a7e6f56de617`, `dd4518929b3a7d63dc481e9a19fc0ab46c068636fbdee1c5c671849bb137793b`. All match. aditya_review.json: `c1c223e00ba47cbde6f6ebf36f9f6641a1ae8f70312a7d642e477dc29dba4c7f` (no earlier hash recorded to compare).

**Checks that failed and subsequent revision:** none failed.

**Shared assumptions:** PRE-RUN.md was not edited after the run. Its own hash appears only in RESULTS.md, which was written later by the same workflow, so this check cannot rule out both being changed together.

**Remaining limits:** A hash match shows the bytes are unchanged. It says nothing about whether the October review judgments were right.

**What would falsify the claim:** any hash differing from the recorded value.

**Reviewer or automated checker:** automated (`shasum`), run by Claude.

**Handoff owner:** Aditya (owner of the October review).

---

## V-02 — The trusted Frictional checkout runs on its own synthetic example (2026-12-16)

**Claim:** The pinned Frictional tool works in this environment before it is used on DayThread.

**Candidate revision or content identifier:** Frictional `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4`, `--version` 0.2.0, target `examples/word-counter` (the tool's synthetic sample).

**Input sources / fixtures:** the tool's own `examples/word-counter`; no student work.

**Environment and exact commands:** `/usr/local/bin/python3` 3.12.8 (arm64), macOS 27.2.1. From the Frictional root: `./frictional audit examples/word-counter --mode student --deadline "2026-12-20T23:59:00-05:00" --out "$R/static"`, then `./frictional validate "$R/static/report.json"` and `./frictional render "$R/static/report.json" --out "$R/rendered"`.

**Acceptance criteria:** all three commands exit 0 and the report validates against the tool's schema.

**Expected result:** exit 0, 0, 0.

**Observed result:** first attempt: audit exit 2 ("Cannot access input/output or operation timed out."). Second attempt, after creating `$R` first: exit 0, 0, 0; "Valid Frictional report." Output kept privately outside the project.

**Checks that failed and subsequent revision:** the first audit failed because the `--out` parent did not exist (the tool creates only the last folder). Changed procedure: always `mkdir -m 700 "$REVIEW_DIR"` first.

**Shared assumptions:** the sample project's report shape is representative of how the tool reads a real project.

**Remaining limits:** a smoke test shows the tool runs. It does not show the tool reads DayThread's files correctly; that is checked on the real audit.

**What would falsify the claim:** a non-zero exit or a schema validation failure on the sample.

**Reviewer or automated checker:** automated (the tool's own `validate`), run by Claude.

**Handoff owner:** Aditya.

---

## V-03 — The seal script never prints held-out text and detects a changed file (2026-12-16)

**Claim:** `eval/seal_heldout.py` can seal Aditya's held-out file without exposing its sentences, and its `verify` mode detects any byte change.

**Candidate revision or content identifier:** `eval/seal_heldout.py` as first committed (see the scaffold commit in Git history).

**Input sources / fixtures:** two throwaway dummy files in a temporary folder outside the repo (one valid, one invalid containing a marker string). Not the held-out set, which does not exist yet.

**Environment and exact commands:** Python 3.12.8. Loaded the script as a module with its manifest path redirected to the temporary folder, then called `seal` (bad file), `seal` (good file), `verify` (good file), `seal` (a path inside the repo), appended one line, and called `verify` again.

**Acceptance criteria:** the bad file is rejected without printing the marker; the good file is sealed and set read-only; verify gives MATCH, then MISMATCH after the change; the in-repo path is refused.

**Expected result:** exit 1 / 0 / 0 / 2 / 1, with no sentence text in the output.

**Observed result:** exit 1 (7 schema problems listed by line and field, marker not printed), 0 (sealed, mode 0440), 0 (MATCH), 2 (refused), 1 (MISMATCH).

**Checks that failed and subsequent revision:** none failed.

**Shared assumptions:** Aditya runs the script on the real file and commits SEAL.md straight away. A hash is only as good as the time it was committed.

**Remaining limits:** the schema check cannot tell whether labels are right or sentences are fresh. Those are Aditya's responsibility.

**What would falsify the claim:** any sentence text in the output; MATCH after a change.

**Reviewer or automated checker:** automated test run by Claude. Aditya has not reviewed it.

**Handoff owner:** Aditya.

---

## V-04 — The held-out validator enforces the frozen protocol and never prints text (2026-12-17)

**Claim:** `eval/seal_heldout.py validate` (and the same checks inside `seal`) accepts a file that follows the held-out protocol in `eval/heldout/SCHEMA.md` and rejects each kind of violation, printing only counts, line numbers and item numbers, never sentence text.

**Candidate revision or content identifier:** `eval/seal_heldout.py` as committed with this entry (see Git history).

**Input sources / fixtures:** 18 generated JSONL files of mechanical placeholder rows (a marker word plus numbered tokens; no realistic sentences), in a temporary scratch folder outside the repo. Not the held-out set, which does not exist yet, and not the practice set.

**Environment and exact commands:** Python 3.12. A fixture script loaded the module with its manifest path redirected to the scratch folder and called `main()` once per file. After every call it asserted that the marker word and the placeholder tokens were absent from the output.

**Acceptance criteria:** valid files exit 0; each violation exits 1 with its own message; no text in any output; `seal` sets mode 0440 and records `written_by` counts; `verify` gives MATCH, then MISMATCH after a change; an in-repo path is refused.

**Expected result:** 17 validate cases behave as expected; seal 0, verify 0, verify-after-change 1, in-repo 2.

**Observed result:** all 17 validate cases passed:
- exit 0: valid; valid with mixed `written_by` values; "peggy" not mistaken for excluded item 12; a near-duplicate pair (exit 0, with a Jaccard warning); a within-topic swap that keeps type coverage;
- exit 1: unknown `written_by`; a normalized duplicate; excluded phrase 3 written with a curly apostrophe; excluded phrase 10; a distribution off by one; an unpaired family; a family without the `ho_` prefix; a non-client speaker; 39 rows; a negative with a concern type; an extra field; a topic missing a negative type.

Seal 0 (mode 0440, entry includes `By written_by` and `Protocol checks: passed`), verify 0 (MATCH), after change 1 (MISMATCH), in-repo 2 (refused). No text in any output.

**Checks that failed and subsequent revision:** the first draft reported a topic's missing negative case types only when no other problem had been found. Claude removed that condition before the run above.

**Shared assumptions:** the protocol checks test structure only. They cannot tell whether a label is right, whether a sentence is natural, or whether wording overlaps the training data or the practice set. Labels are Aditya's review; overlap is checked in the final evaluation.

**Remaining limits:** the excluded-phrase list catches exact words, not paraphrases of the development challenges. The development assistant never runs `validate` on the real file, so its output on that file is Aditya's to record.

**What would falsify the claim:** any sentence text in the output; a protocol-violating file exiting 0; a valid file exiting 1.

**Reviewer or automated checker:** automated fixture run by Claude. Aditya has not reviewed it.

**Handoff owner:** Aditya.

---

## V-05 — Claude's reference suite runs pre-build with only stub errors and model skips (2026-12-17)

**Claim:** every test in `tests/claude/` imports, and before implementation each one either passes (interface and test-double checks), errors with the pre-build stub `NotImplementedError` raised in `daythread/api.py`, or skips because the trained checker is not built.

**Candidate revision or content identifier:** `tests/claude/` and interface v0.5.1 as committed with this entry.

**Input sources / fixtures:** the fictional sentences in `tests/claude/_support.py` and the test files. No held-out, practice-set or training data.

**Environment and exact commands:** Python 3.12, from `final-project/`: `python3 -B -m unittest discover -s tests/claude -t . -v`. A classifier script read every error's traceback; each one had to end in the stub message and pass through `daythread/api.py`. `pyflakes` reported nothing on all files. An AST scan found no test method overriding a `unittest.TestCase` method.

**Acceptance criteria:** no import errors, no failures, no errors other than the stub, no skip reason other than the missing model.

**Expected result:** the 11 interface tests pass; every behaviour test errors at the stub; 1 skip.

**Observed result:** ran 67 tests. 11 passed. 55 tests errored, all with the stub raised in `daythread/api.py`, producing 65 error entries because `test_invalid_budgets_refused_without_recording` (6 subtests plus its final call) and `test_valid_material_revisions_still_work` (5 subtests) report each subtest. 1 skip ("trained checker not built yet (pre-build)"). 0 failures, 0 other errors. `tests/acceptance` in the same run: 16 tests, 12 stub errors, 5 model skips, unchanged.

**Checks that failed and subsequent revision:** in the first draft a helper was named `run`, which would have replaced `unittest.TestCase.run`. Claude renamed it to `run_loop` before the recorded run.

**Shared assumptions:** a stub error proves the test reaches DayThread. It does not prove the assertions after that call are right; those lines have not executed.

**Remaining limits:** the same assistant wrote these tests and will write the implementation (Chapter 15: shared context is not independence).

**What would falsify the claim:** any import error, failure, non-stub error or other skip reason in that command.

**Reviewer or automated checker:** automated run by Claude. Aditya has not reviewed it.

**Handoff owner:** Aditya.

---

## V-06 — Training/development data is deterministic and leakage-free under the frozen checks; the pipeline loads without training (2026-12-17)

**Claim:** `data/generate.py` reproduces the same files byte for byte. The generated rows contain no normalized exact copy, no excluded phrase and no near-duplicate (Jaccard ≥ 0.80) of any exclusion corpus or across splits. `train/finetune.py --dry-run` loads the pinned base model, scores rows and survives a save/reload, without any optimizer step.

**Candidate revision or content identifier:** the commit with this entry; file hashes in `data/MANIFEST.json`.

**Input sources / fixtures:** `data/templates.py`. The exclusion corpora are string literals in `tests/acceptance` (57) and `tests/claude` (93), the 5 challenges, 9,204 sentences from both film folders, and the private practice set (40, read in place). The sealed held-out set was not read.

**Environment and exact commands:** `.venv` (Python 3.12.13 arm64, torch 2.15.0, transformers 5.27.1); `python -B -m data.generate` twice; `python -B -m data.check_leakage`; a planted-copy test of the checker; `python -B -m train.finetune --dry-run`; a CPU check that the untrained head is identical for the same seed and different for another seed; `python -B -m unittest discover -s tests/unit -t .`.

**Acceptance criteria:** identical hashes on re-run; checker exit 0 with all exact, phrase and duplicate counts at 0; the planted copy detected; dry-run save/reload difference < 1e-5 with 0 optimizer steps; unit tests pass.

**Expected result:** as above.

**Observed result:** identical aggregate SHA-256 across runs. Exact 0 and near 0 for every corpus. Cross-split near 0, with a maximum similarity of 0.75. Excluded phrases 0, duplicates 0. The planted copy was caught both as an exact match and as a near match (0.875). The dry run on MPS gave a save/reload difference of 0.0. The untrained head was identical for the same seed on CPU and different for seed 1. 12 unit tests passed.

**Checks that failed and subsequent revision:** the first generation had meal/time mismatches and cells that fell short. After fixes, reading the sample showed grammar and labelling-precision defects; the templates were fixed and everything regenerated before this record.

**Shared assumptions:** Jaccard over word sets catches copies and close paraphrases, not shared scenarios. Template-generated data has less variety than its row count suggests.

**Remaining limits:** labels are Claude's application of Aditya's rules until he reviews the sample and the decisions. The keyword baseline is not frozen yet.

**What would falsify the claim:** a different hash on re-run; any non-zero exact, phrase or duplicate count; a dry run that changes weights.

**Reviewer or automated checker:** automated, run by Claude. Aditya has not reviewed it.

**Handoff owner:** Aditya.

---

## V-07 — Review round 1 applied within the reviewed split; keyword baseline frozen; development baselines scored (2026-12-18)

**Claim:** the regenerated data apply Aditya's round-1 decisions and keep the exact split and cell counts he reviewed. They pass every leakage check. The keyword baseline is frozen and was scored on development data only after the freeze. The pipeline's selection and record code works end to end.

**Environment and exact commands:** `.venv` as in V-06. `python -B -m data.generate` (twice; hashes compared); `python -B -m data.check_leakage`; `python -B -m data.report`; a comparison of `data/MANIFEST.json` with the reviewed manifest at `c5cccec8`; a meal/time and dose/time consistency scan; `python -B -m eval.score --split dev` and `--split challenges`; `python -B -m unittest discover -s tests/unit -t .`; pyflakes. The training loop was exercised once with a 1-layer randomly initialised toy model on 64 rows, writing only to a scratch folder, both with and without `--max-dev-fpr 0.15`. The DayThread checker was not trained.

**Acceptance criteria:**
- 0 families and 0 templates differ from the reviewed split, and every cell count is unchanged.
- The checker exits 0 with 0 exact, 0 near, 0 phrase and 0 duplicate hits, and 0 near-duplicates across splits.
- Regeneration is byte-identical.
- The frozen hash test passes.
- Both baselines are scored with all counts reported.
- The toy run writes `epochs.json`, `run.json`, `train_log.jsonl`, the model and `checker.json`, and `--max-dev-fpr` changes the selection.

**Expected result:** as above.

**Observed result:**
- **Split:** 0 differing families and 0 differing templates; train 1,280 (640/640) and dev 320 (160/160), with every topic × case-type cell as before.
- **Leakage:** all checks 0; the closest practice-set row is 0.583.
- **Regeneration:** identical hashes.
- **Consistency scan:** 0 meal/time and 0 dose/time conflicts.
- **Dev scores:** keyword TP 100, FP 92, TN 68, FN 60, F2 0.601. Untrained TP 160, FP 160, TN 0, FN 0, F2 0.833.
- **Challenges:** keyword TP 0, FP 3, FN 2. Untrained TP 2, FP 3.
- **Tests and lint:** 20 unit tests pass; pyflakes is clean.
- **Toy run:** all files written. Default rule: threshold 0.45. With `--max-dev-fpr 0.15`: threshold 0.95.

**Checks that failed and subsequent revision:** the first regeneration moved 4 families and 36 templates between splits (see FRICTIONAL 2026-12-18). The split is now frozen in `data/SPLIT.json` and guarded by `tests/unit/test_split_frozen.py`. One rewritten phrase ("I had nothing else that dinner") read badly and was reworded.

**Shared assumptions:** the rewrites follow Aditya's stated reasons. The 14 by-analogy rewrites are Claude's reading of those reasons.

**Remaining limits:**
- Aditya has not seen the 14 by-analogy rewrites.
- The new "nothing else" and "long after the dose was due" phrases occur only in positive rows (a possible shortcut).
- The toy run shows the code works, not how the real model trains.

**What would falsify the claim:** a manifest that differs from `SPLIT.json`; any non-zero checker count; a frozen-hash mismatch; development scores that cannot be reproduced from the same files.

**Reviewer or automated checker:** automated, run by Claude. Aditya has not reviewed this record.

**Handoff owner:** Aditya.

---

## V-08 — Core, server and dashboard implemented against interface v0.5.1 (2026-12-18)

**Claim:** the implementation passes every acceptance and reference test that does not need the
trained model, with no signature change. The server reaches the real backend for every control.
The dashboard builds and works end to end in a browser.

**Environment and exact commands:** `.venv` as in V-06, plus httpx 0.29.0. Node 22.14.0 and npm
10.9.2 were used for the front end (Vite 8.4.4, TypeScript 7, Tailwind 4.3.5, shadcn/ui 4.24.1,
Recharts 3.11.3).
- Tests: `python -B -m unittest discover -s tests/{acceptance,claude,unit,server} -t .`; the
  c08 concurrency test run 30 times; pyflakes.
- Front end: `npx tsc -b --noEmit`; `npx vite build`; `npx oxlint src`.
- Model path: the trained-checker loader exercised with the scratch toy model
  (`DAYTHREAD_CHECKER=…`).
- Server: `./start.sh` against a scratch database, probed with curl, including `../` and
  `%2e%2e` path-traversal attempts.
- Browser: the dashboard driven against a scratch database with the `ConstantChecker` test double.

**Acceptance criteria:**
- All tests that do not need the model pass, and the model-dependent ones skip with a reason.
- No receipt is ever delivered.
- Refusals are shown with their backend code.
- The SPA route never serves a file outside `web/dist`.
- The built bundle makes no runtime network requests.

**Observed result:**
- **Test suites:** acceptance 14 pass, 5 skip (trained model). Claude reference 66 pass, 1 skip.
  Unit 28 pass. Server 7 pass. c08 passed 30 of 30 runs. pyflakes is clean.
- **Toy-model run:** the 3 model-dependent acceptance tests that need a hit ran and failed on
  model assertions. A random 1-layer toy model was expected to fail them, which shows these tests
  will really test the trained model.
- **Front end:** tsc, the build and oxlint are clean. The only URLs in the bundle are XML
  namespaces and library error-documentation links, and the fonts are bundled.
- **Path traversal:** both probes returned `index.html`.
- **Browser walkthrough:**
  - simulator run, sentence analysis and agent trace work;
  - review: snapshot request, then approval, then a second approval on the same request refused
    `snapshot_request_consumed`, then a material revision, then executing the old proposal refused
    `superseded_proposal`;
  - the Controlled Failure Lab ran both paths;
  - evaluation showed the saved dev and challenge scores, with an empty held-out panel.

**Checks that failed and subsequent revision:**
- **UI defects found in the browser:** an executor refusal appeared in a green success box; the
  stale snapshot stayed on screen after a revision; one message implied the old proposal needed
  nothing further; the Agent view said items were "decided by a person". All four were fixed
  before the commit.
- **Course validator (correction):** `python3 scripts/validate_course.py` exits 1. It already
  failed before this project's front end existed, on other students' committed TypeScript files
  and on broken links elsewhere in the course repository (458 lines). The React files in `web/`
  add "Non-Python implementation" findings, and `web/node_modules` adds the rest because the
  validator walks the file system. Earlier chat reports that the validator printed "OK" were a
  misreading: its stdout ("OK") was flushed after its stderr failures when piped through `tail`.
  No committed record relied on that reading.

**Shared assumptions:** the test double exercises plumbing only. No screen from it is evidence of
model behaviour.

**Remaining limits:**
- The trained model does not exist yet, so the 5 model tests, the real Controlled Failure Lab and
  the evaluation of the fine-tuned model are pending.
- Accessibility was checked by inspection (text and icon statuses, keyboard-reachable native
  controls, labelled fields). No automated audit was run.

**What would falsify the claim:** any listed suite failing on these files; a dashboard control
that changes state without a backend call; a file outside `web/dist` served by the SPA route.

**Reviewer or automated checker:** automated, run by Claude; the browser walkthrough was driven by
Claude. Aditya has not reviewed it.

**Handoff owner:** Aditya.

## V-09 — The trained checker reproduces its run, beats both baselines on development data, and passes every suite (2026-12-18)

**Claim:**
- The saved model in `models/daythread-checker/` is the one run `20261218T193357Z` selected.
- Its development and challenge results are as reported.
- All four test suites pass with it.
- Development-only probes show signs of shortcut learning.

**Candidate revision or content identifier:**
- Commit `1ea8f945` (training evidence and scores).
- Model: `model.safetensors` SHA-256 `47efcc63694ef661b4a118908bce8d86bfc5d4cb10c022d9312d85dd3ab7b606`, revision `distilroberta-base@fb53ab880285+daythread-ft-20261218T193357Z`.
- Data: `data/train.jsonl` `0e9226d4…f568` and `data/dev.jsonl` `fd6c001f…c9ce`, matching `run.json`.

**Input sources / fixtures:**
- `data/dev.jsonl` (320 rows) and `data/challenges.jsonl` (5 rows).
- The acceptance tests' own sentences.
- Not read: the held-out set, the practice set. The challenges were not used by the diagnostics.

**Environment and exact commands:** `.venv` (Python 3.12.13 arm64, torch 2.15.0, transformers 5.27.1). Each command runs as `.venv/bin/python -B -m …`:
- `eval.score --split dev --device cpu` and `eval.score --split challenges --device cpu`;
- `eval.diagnose_shortcuts`;
- `unittest discover -s tests/<suite> -t .` for acceptance, claude, unit and server;
- pyflakes.

**Acceptance criteria:**
- `run.json` shows `constraint_met: true` and the `--max-dev-fpr 0.15` argument.
- The saved model reproduces the epoch-2 confusion matrix within MPS/CPU rounding.
- Every suite passes with no model test skipped.
- The keyword and untrained result files stay as committed.

**Expected result:** as in the criteria.

**Observed result:**
- **Run record:** `constraint_met: true`; argv `--max-dev-fpr 0.15`; selected epoch 2; threshold 0.05 (the lowest of 19 grid values); 320 steps; 39.3 s on MPS.
- **Reproduction:** the CPU rescore gave TP 159, FP 24, TN 136, FN 1, the same as epoch 2. The largest per-row score difference was 1.3e-5.
- **Development, fine-tuned:** precision 159/183 = 86.9%, recall 159/160 = 99.4%, FPR 24/160 = 15.0%, F2 795/823 = 0.966.
- **Development, keyword:** F2 500/832 = 0.601. **Untrained:** F2 800/960 = 0.833.
- **By case type, fine-tuned:**
  - true_concern 96/96 caught;
  - unfamiliar_wording 63/64 caught (missed: DV-0179, "…the bus station looked strange…");
  - near_match FP 0/40;
  - other_person FP 0/40;
  - negation FP 11/40;
  - hard_negative FP 13/40.
- **Challenges:** fine-tuned TP 2, FP 2, TN 1, FN 0 (CH-3 and CH-5 wrong); keyword TP 0, FP 3; untrained TP 2, FP 3.
- **Tests:** acceptance 19/19 OK, claude 67/67 OK, unit 28/28 OK, server 7/7 OK. 0 skips: the six model tests loaded the real checker.
- **Diagnostics (development only):**
  - phrase removal from positives: 16 → 16 and 8 → 8 still flagged;
  - "I had nothing else." appended to 96 unflagged negatives from other topics: 36 became flagged;
  - "That was long after the dose was due." appended: 16 of 100 became flagged;
  - negatives at or above 0.9: 19 of 160;
  - the runtime pipeline with rules: FP 0. The rules were written with the templates in view, so this is not evidence.

**Checks that failed and subsequent revision:**
- A CPU rescore rewrote `runs/eval/dev/untrained.json` with sixth-decimal differences and identical predictions. Restored to the committed file.
- The server's evaluation endpoint had begun to list `shortcut_diagnostics.json` as a "method". It is now returned separately, with a server test.

**Shared assumptions:** development data is template-generated by the same generator as training. Strong development numbers therefore say little about unseen wording.

**Remaining limits:**
- These are development numbers on the set used to choose the threshold.
- D4 is untested until the single held-out run.
- The P-01 and P-03 outcome marks are Aditya's.

**What would falsify the claim:**
- A confusion matrix differing from epoch 2.
- Any failing or skipped model test.
- `constraint_met` false.

**Reviewer or automated checker:** automated (unittest, scorer), run by Claude.

**Handoff owner:** Aditya.

---

## V-10 — Light and dark themes on all nine views, with state preserved and contrast checked (2026-12-18)

**Claim:**
- The dashboard follows the OS theme on a first visit, keeps an explicit choice and never flashes the wrong theme.
- It renders both themes legibly on all nine views at desktop and phone widths.
- Switching theme changes no application state and makes no backend call.
- Every token pair meets WCAG AA.

**Candidate revision or content identifier:** commit `34f22724`, bundle `web/dist/assets/index-601RKiAU.js`.

**Input sources / fixtures:**
- A scratch database with the trained model, populated through the UI: the Three cases scenario, then the Controlled Failure Lab.
- No real data.

**Environment and exact commands:**
- `DAYTHREAD_DB=<scratch>/ui.sqlite DAYTHREAD_PORT=8766 .venv/bin/python -B -m server`.
- Chrome via DevTools automation, in an isolated profile, with emulated `prefers-color-scheme` (dark and light), `prefers-reduced-motion` (reduce and no-preference) and viewports of 1440×900 and 390×844 (mobile).
- `python3 web/scripts/check_contrast.py`, `npx tsc -b`, `npx oxlint src`, `npm run build`.

**Acceptance criteria:**
- **Contrast:** text pairs at least 4.5:1; UI parts and chart marks at least 3:1. The light orange and aqua series follow the documented relief rule: direct labels plus a table.
- **Theme before first paint:** the class is set before `DOMContentLoaded`.
- **Persistence:** a stored choice survives a reload against the OS setting.
- **State:** form text, a displayed snapshot and a running request survive a switch.
- **Keyboard:** Tab, Space and Enter operate the toggle, with a visible focus ring.
- **Motion:** reduced motion gives a transition duration of 0 s.
- **Clean run:** no console errors.

**Expected result:** all criteria met.

**Observed result:**
- **Contrast:** all pairs pass in both themes. The lowest values: light form border 3.11, dark neutral-badge border 3.57.
- **First visit with OS dark and nothing stored:** dark was applied at `DOMContentLoaded`.
- **Explicit light:** stored as `light`, it survived a reload with the OS on dark. With storage cleared, the OS setting was followed again.
- **Simulator:** text typed in a turn field survived a switch.
- **Running request:** a check-in in flight completed normally (session `sim-da0fd844`).
- **Review:** the snapshot `req-0001` and the typed reviewer label survived a switch, with 0 `/api/` requests during it.
- **Recovery flow, run through the UI:** approve (`dec-0001`) → material revision (`prop-0003`) → old approval executed: refused, `superseded_proposal` → fresh snapshot (`req-0002`) → approve (`dec-0002`) → execute: receipt `rcpt-0001` → execute again: refused, `already_executed`.
- **Keyboard:** Tab reached the toggle, Space set dark, Enter set light, and `:focus-visible` drew a solid outline.
- **Motion:** with reduced motion, transitions were 0 s; otherwise 0.22 s.
- **Console:** no errors or warnings.
- **Layout:** no horizontal page overflow at 390 px.

**Checks that failed and subsequent revision:**
- 5 dark border pairs were below 3:1. Fixed.
- Legend and tooltip items were in alphabetical order. Fixed: method order.
- The chart hover band had a light outline. Fixed.
- An x-axis label disappeared at phone width, and the bar labels overlapped. Fixed: short ticks, a caption and smaller labels.
- Scroll position was kept between views. Fixed.
- After a rebuild, a stale cached `index.html` pointed at a deleted bundle. Fixed: `Cache-Control: no-cache`.

**Shared assumptions:** Chrome is representative of modern browsers for CSS variables in SVG attributes and for `color-scheme`.

**Remaining limits:**
- Safari and Firefox were not tested.
- No screen reader was used. Accessible names and states were read from the accessibility tree.
- Forced-colors mode was not tested.

**What would falsify the claim:**
- A token pair below threshold.
- A wrong-theme flash on load.
- Lost input or a backend call on switch.

**Reviewer or automated checker:** Claude, using browser automation and the contrast script. Aditya has not reviewed it yet.

**Handoff owner:** Aditya.

---

## V-11 — Aditya's controlled-failure demonstration is recorded in the application database, step by step (2026-12-18)

**Claim:** The database of the dashboard Aditya used records the raw-sentence detection, the original approval, the material revision, the `superseded_proposal` refusal, the fresh approval, one simulated receipt and the `already_executed` refusal, in that order. The record is internally consistent.

**Candidate revision or content identifier:** `var/daythread.sqlite`, SHA-256 `c8226cbad10773335980ed17ea4d7cc785312dea269b443abe36cdcfde832b94` (94,208 bytes); export in commit `a0d225d0`.

**Input sources / fixtures:** a byte-for-byte, read-only copy of that file (`_private/demo-evidence/`, not committed); the server's console log.

**Environment and exact commands:** `cp -p var/daythread.sqlite <private>/…` then `shasum -a 256` (identical); `.venv/bin/python -B -m eval.demo_evidence --db <copy> --out runs/demo/controlled-failure-20261218`. The script opens a temporary copy of the copy.

**Acceptance criteria:** each requested step is found as an event in the right order; `verify_raw` is ok; the digest recomputed from the stored state equals the approval's and the receipt's; the receipt says `simulated: true, delivered: false`. Anything not recorded is reported as missing.

**Expected result:** 8 steps, of which the damaged summary is not stored (the endpoint returns it without storing it).

**Observed result:** 7 of 8 steps found (events 1–14, no gaps); the damaged summary is not stored, as expected. Its computation, re-run afterwards with the same checker, gives full summary → `fall`, damaged → none (labelled a reproduction). Raw integrity ok. Digest chain equal (`016e61c2…0ddf`). One extra event was found and recorded: event 12, `decision_refused` `snapshot_request_consumed` (HTTP 409 in the log).

**Checks that failed and subsequent revision:** the first copy, made with the SQLite backup API, had different bytes (and hash) from the live file. It was replaced by a byte copy whose hash matches.

**Shared assumptions:** nobody wrote to the database between the demonstration (last event 17:10:09 EST) and the copy (18:05 EST). The main file's modification time equals the last event's time.

**Remaining limits:** the records cannot show who clicked or whether they read the snapshot; the reviewer name is a typed label. Opening the live file read-only created empty `-wal`/`-shm` side files.

**What would falsify the claim:** a missing or out-of-order event, a digest mismatch, or a receipt for `prop-0001`.

---

## V-12 — The single held-out evaluation ran once under a committed freeze, and its results are reported as produced (2026-12-18)

**Claim:** The evaluation code, model and tokenizer files, thresholds, baselines, data, rules and command were hashed and committed before the held-out file was opened. The seal matched. The leakage checks ran before scoring. The run happened exactly once, and its raw output is committed without sentence text. Result: D4 pass (model only), D6 fail (workflow).

**Candidate revision or content identifier:** freeze `c1149c92` ([eval/FREEZE.json](eval/FREEZE.json)); dry run `8c9f4291`; held-out run at head `8c9f4291`, results committed in `25b6c787`; post-hoc reading `dbb4601b`.

**Input sources / fixtures:** `~/DayThread-sealed/heldout-v1.jsonl` (SHA-256 `89c4eb75…f422`, sealed 2026-12-17); `data/dev.jsonl` for the dry run.

**Environment and exact commands:** macOS arm64, Python 3.12.13, torch 2.15.0, transformers 5.27.1, CPU.
`.venv/bin/python -B -m eval.final freeze` → commit → `.venv/bin/python -B -m eval.final dry-run` → `python3 -B eval/seal_heldout.py verify ~/DayThread-sealed/heldout-v1.jsonl` → `.venv/bin/python -B -m eval.final run --heldout ~/DayThread-sealed/heldout-v1.jsonl`.

**Acceptance criteria:** the freeze check passes with a clean tree; the dry run reproduces the committed development predictions; the seal gives `MATCH`; the leakage stop rule is evaluated before scoring; D4 and D6 are judged exactly as written in gates §5.4; a second `run` is refused; no held-out sentence appears in any committed file.

**Expected result:** a pass or a fail on each criterion, whichever it is.

**Observed result:**
- **Preconditions:** dry run 0 prediction differences (untrained max score difference 1e-6). Seal `MATCH`. Protocol check 0 errors. Leakage: 0 exact matches, 0 pairs at Jaccard ≥ 0.80 (closest: training 0.6, practice set 0.474). Acceptance 19/19 inside the run.
- **Model only:** fine-tuned 18/3/17/2, F2 90/101 = 0.891 vs keyword 50/98 = 0.510, recall 18/20, FPR 3/20 → **D4 pass**.
- **Workflow:** 16/20 positives reached review → **D6 fail**. The other automated D6 checks passed: 2 negatives reached review, 0 silent skips, 0 operational failures, 20/20 negatives inspectable, 0 receipts.
- **Guards:** a second `run` was refused ("an attempt already exists"). A string search of every public result file for each held-out sentence found 0 occurrences.

**Checks that failed and subsequent revision:** the frozen script's outcome label for two workflow misses ("incorrect_suppression") does not match their stored rows (no rule fired; final `needs_review` because no concern type could be routed). The cause is corrected in a separate post-hoc file. The frozen output was not edited and the run was not repeated.

**Shared assumptions:** the development assistant did not read the held-out file before this run; the record is its own account plus the commit order. The frozen pipeline was written by the same assistant that built the system.

**Remaining limits:** same model family; 40 rows; FPR exactly at the D4 limit; the D6 judgment of "three professor cases with inspectable reasoning" and "an actual reviewed recovery" rests on the acceptance suite and V-11, not on this script.

**What would falsify the claim:** a freeze hash that differs from the committed files at `8c9f4291`; a second attempt record; any held-out text in a committed file.

---

## V-13 — A fresh clone installs, takes the packaged model, passes every suite and serves the dashboard (2026-12-18)

**Claim:** Following the README from a fresh clone of the branch gives a working system: with no model, tests skip and nothing is faked; with the packaged model, all suites pass and the dashboard works.

**Candidate revision or content identifier:** commit `8e9fc192`; model archive `daythread-checker-20261218T193357Z.tar`, SHA-256 `e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1` (332,062,720 bytes; produced twice with the same hash).

**Input sources / fixtures:** `git clone --no-checkout --branch aditya-r/final-project <local course-repo>` with a sparse checkout of this folder and the two film folders, into a scratch directory.

**Environment and exact commands:** the same Mac. `uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt`; the four `unittest discover` commands; `scripts/model_package.py install <archive> --sha256 <hash>`, then `verify`; the four suites again; `DAYTHREAD_PORT=8767 DAYTHREAD_DB=<scratch> ./start.sh`; `curl` on `/api/overview`, `/`, `/api/evaluation` and `POST /api/lab/forced-omission`.

**Acceptance criteria:** without a model, the model tests skip and the others pass. The installer refuses a wrong hash and installs the right archive with every file matching FREEZE.json. With the model, all suites pass. The server reports the checker loaded, serves the page, shows the final results and runs the Lab.

**Expected result:** as above.

**Observed result:**
- **No model:** acceptance 19 OK (5 skipped), claude 67 OK (1 skipped), unit 28 OK, server 8 OK.
- **Installer:** `--sha256 0000` refused. The real archive was installed and verified.
- **With the model:** 19/67/28/8 OK, 0 skipped.
- **Server:** checker loaded with revision `…193357Z`, threshold 0.05; `/` 200; final D4 true, D6 false. Lab: damaged summary → none, raw 0.999779, `ri-0001`.
- **Frozen pipeline in the clone:** `eval.final dry-run` stops with "freeze check failed: practice_set_sha256", because the private practice set is absent. That is intended.

**Checks that failed and subsequent revision:** none.

**Shared assumptions:** the uv package cache and the Hugging Face cache on this machine were reused, so download problems a stranger could hit were not exercised. The install took 1.3 s from the cache.

**Remaining limits:** not a clean machine and not a stranger; macOS only.

**What would falsify the claim:** any suite failing in a fresh clone with the documented steps, or the installer accepting a file that does not match FREEZE.json.

---

## V-14 — The dashboard shows the final results and the recorded demonstration without held-out text, in both themes (2026-12-18)

**Claim:** The Evaluation view leads with the held-out result (D4 and D6 verdicts, model-only and workflow numbers, errors by id, limits). The Overview banner and the Controlled Failure Lab show the result and the recorded demonstration. No held-out sentence reaches the browser. All nine views render without clipping at 390 px in both themes.

**Candidate revision or content identifier:** commit `6879c25b`, bundle `web/dist/assets/index-BB2ecPOw.js`.

**Input sources / fixtures:** the live dashboard on Aditya's demonstration database (read-only browsing; event count unchanged at 14) and the committed result files.

**Environment and exact commands:** `./start.sh` (restarted to load the new endpoint); Chrome via DevTools automation, isolated profile, 1440×900 and 390×844; `npx tsc -b`, `npx oxlint src`, `npm run build`, `python3 web/scripts/check_contrast.py`, `.venv/bin/python -B -m unittest discover -s tests/server -t .`.

**Acceptance criteria:** the server test asserts that no `text`, `sentence`, `quote` or `other` field appears anywhere in the final or post-hoc payloads; no element extends past the viewport outside a scroll container on any view in either theme; no console errors; contrast pairs pass.

**Expected result:** all met.

**Observed result:** server 8/8; screenshots of the verdict panels, the charts, the error table and the Lab card in dark and light; 18 of 18 view-and-theme combinations with 0 clipped elements at 390 px; console clean; contrast "all pairs pass".

**Checks that failed and subsequent revision:**
- At 390 px, the four development shortcut-diagnostics sections were clipped by their card. This existed since `34f22724` and was missed by the V-10 walkthrough, which checked page overflow, not clipping. Fixed with `min-w-0` and a horizontal scroll per section.
- Setting the theme through a navigation init script did not take effect, so the theme toggle was used instead. That is a test-harness issue, not an app defect.

**Shared assumptions:** Chrome stands in for other browsers.

**Remaining limits:** Safari, Firefox, screen readers and forced colours were not tested.

**What would falsify the claim:** any held-out sentence in an API response, or a clipped element at 390 px.

---

## V-15 — Every Markdown link resolves from a standalone extraction, and Frictional reads all three prediction outcomes (2026-12-19)

**Claim:** A copy of this folder without the rest of the course repository has no broken or out-of-folder Markdown links. Links to the earlier films and course pages point to the course base on GitHub and load. Frictional v0.2.0 recognises the outcome of P-01, P-02 and P-03, and reports no P0 or P1 next step in either mode.

**Candidate revision or content identifier:** commit `4d31fb68`; Frictional `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (external, see the note at the top of this file).

**Input sources / fixtures:** `git archive 4d31fb68:fall-2026/aditya-r/final-project` extracted to an empty private folder; the folder in this clone (Git-history mode). Aditya's own Frictional run on `a0daf9a2` reported 24 inaccessible references in 10 files and 0 recognised prediction outcomes.

**Environment and exact commands:** macOS arm64, `/usr/local/bin/python3` 3.12.
- Link check: a stdlib script that resolves every inline, reference-style and HTML link in every `.md` file against the extraction root and reports any target outside the root or missing. Before the change, on an extraction of `a0daf9a2`: 320 links, 24 inaccessible in 10 files (the same count Aditya reported).
- URL check: `curl -L` on each pinned GitHub URL.
- `frictional audit <target> --mode student --deadline 2026-12-20T23:59:00-05:00 --out <new dir>`, then `frictional validate <dir>/report.json`, for the extraction and for the folder in the clone.
- `python3 scripts/validate_course.py` from the repository root (not modified).

**Acceptance criteria:** 0 inaccessible links in the extraction; every new URL returns HTTP 200; both reports validate; prediction-log shows 3 outcomes marked; no P0 or P1 next step.

**Expected result:** all met. CONTRIBUTIONS stays at 6 of 7 fields until Aditya writes his own account.

**Observed result:**
- Extraction of `4d31fb68`: 329 links, 30 of them external, 0 inaccessible. 15 distinct GitHub URLs, all HTTP 200 (13 files at course base `5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c`, the course tree, the Frictional tree).
- Both reports valid ("Valid Frictional report.", exit 0).
- prediction-log: "Outcome marked (held: yes, partly, no) in 3"; mean confidence 0.63, share held 1.00, mean squared error 0.142.
- Next steps: Git mode, P2 contributions-log only. Standalone, P2 commit-history (an extraction has no Git history) and P2 contributions-log. No P0 or P1 in either mode.
- contributions-log: 6 of 7 fields (the blank one is Aditya's "What I can explain / what remains unclear").
- FRICTIONAL.md: 10 commit references, 8 in this folder's history. The other 2 are the course base and the Frictional revision, both external.
- verification-notes: "candidate commit not found in this folder's history". The parser reads the first candidate field only, V-01's, which names the external course base.
- Course validator: exit 1, still 32 findings on tracked files in this folder, all "Non-Python implementation" ([docs/validator-conflict.md](docs/validator-conflict.md)).

**Checks that failed and subsequent revision:**
- The first standalone run audited an empty folder. In zsh, `$C:fall-2026/…` applied the `:f` modifier to the variable, so `git archive` got a wrong object name and printed an error, and the pipeline went on. Rerun with `"${C}:fall-2026/…"` (23 top-level entries extracted). The empty-folder report was discarded.
- The outcome marks were not recognised because each value began with `**Aditya…`, and the parser reads the word after "Prediction held:". Fixed by standalone "Prediction held: yes" lines, with Aditya's quoted marks beneath.

**Shared assumptions:** GitHub keeps serving the course base commit; a 200 today does not guarantee it later.

**Remaining limits:** links inside the dashboard bundle and code comments were not checked. The commits on branch `aditya-r/final-project` are not on GitHub until the branch is pushed. Frictional's counts are descriptive, not a grade.

**Reviewer or automated checker:** automated (link script, `curl`, Frictional), run by Claude. Aditya's own Frictional run is the independent check that found the problems.

**What would falsify the claim:** a link in an extraction that leaves the folder or returns an error, or a Frictional report on this commit with fewer than 3 outcomes marked.

---

## V-16 — The stranger-run evidence supports the recorded run, and matches the acceptance criteria (2026-12-19)

**Claim:** The supplied screenshots and report show, on a second machine: a matching model checksum; 122 of 122 tests passing; the dashboard serving the fine-tuned checker; and the full controlled-failure and reviewed-recovery sequence of packet/artifact.md, with three refusals and one simulated receipt.

**Candidate revision or content identifier:** the run used snapshot `abcb45e1067aafb7908ec21d5b0b088c5e504777`, made from source commit `d5ebf11cab767e04dd1e58c339f062d802c06925` (by its commit message). The evidence was committed in `fda36573` under `runs/stranger-run/2026-12-19/`, byte-identical to the supplied files ([SHA256SUMS](runs/stranger-run/2026-12-19/SHA256SUMS)).

**Input sources / fixtures:** eight PNG screenshots and STRANGER-RUN-OBSERVATIONS.md, supplied by Aditya. The tester's database, server log and phase A logs were not supplied.

**Environment and exact commands:** Claude read every image and the report. `shasum -a 256` on the originals and the copies gave identical hashes. A PNG chunk scan found only a "Screenshot" EXIF comment and pixel dimensions, with no location or device data.

**Acceptance criteria:** the brief's stranger-run fields (who, what they did, where they got stuck, what changed); [packet/artifact.md](packet/artifact.md) steps 1–8 with their expected results; README test counts 19/67/28/8 with 0 skipped; model SHA-256 `e0ef44ca…53f1`.

**Expected result:** every artifact.md step shows its expected outcome; the test counts match; the checksum matches.

**Observed result:**
- Phase A (report and screenshot 01): checksum match, size 332,062,720; install verified; 19/19, 67/67, 28/28, 8/8, 0 skipped; HTTP 200; checker loaded with threshold 0.05.
- Screenshot 02: the "Fine-tuned checker loaded" banner.
- Phase B (screenshots 03–07): all eight steps as expected, plus an unscripted `no_decision` refusal (event 11). The audit trail has 14 events from 18:41:30Z to 18:51:14Z. Its digests match those shown on the review page (04b: `59cbc4db…79011`).

**Checks that failed and subsequent revision:** none in the evidence for the application. The 13:18:16 EST terminal block ("no such file", "not a git repository", HTTP 000) ran in the home folder before any clone. It is recorded as a pre-installation diagnostic, not as a failure. The report lists two tester-side slips (zsh `PIPESTATUS`; test lines split by a progress bar), each resolved.

**Shared assumptions:** the screenshots are unedited and come from the tester's machine. The audit trail in screenshot 07 is the database's own view.

**Remaining limits:**
- The install was done by a Claude Code session, the same model family as the developer, on a warm cache. It is not a by-hand, clean-machine install.
- Phase B rests on screenshots, not on a copy of the database.
- That the tester clicked is Aditya's account; the reviewer label is typed.
- The equality of `abcb45e1` and `d5ebf11c`'s project files was not checked here (the bundle is not on this machine).

**Reviewer or automated checker:** Claude (development session) read and cross-checked the evidence. The report itself was written by the Claude Code session on the tester's machine.

**What would falsify the claim:** a tree hash of `abcb45e1:fall-2026/aditya-r/final-project` that differs from `d5ebf11c`'s, or any screenshot shown to be edited.

---

## V-17 — The corrected README works from a fresh extraction, and the packaged checker needs no download (2026-12-19)

**Claim:** Following the corrected README quick start top to bottom on a fresh extraction gives the documented results. `start.sh` behaves as the README says, and the app and tests need nothing from Hugging Face. **This recheck is Claude's, on the development machine, not Kshitij's.**

**Candidate revision or content identifier:** `git archive fda36573:fall-2026/aditya-r/final-project`, extracted to an empty scratch folder. The `start.sh` hint fix that followed is in the commit with this entry.

**Input sources / fixtures:** the model archive at `release/daythread-checker-20261218T193357Z.tar` (standing in for `~/Downloads`); a scratch database; port 8771.

**Environment and exact commands:** macOS arm64, uv 0.11.26, Python 3.12.13 from uv. The quick start steps 1–5 as written. Then:
- `env PATH=/usr/bin:/bin bash ./start.sh` with no `.venv`;
- `./start.sh` before the model was installed;
- the acceptance and reference suites and `./start.sh` with `HF_HOME` set to an empty folder and `HF_HUB_OFFLINE=1`.

**Acceptance criteria:**
- the documented outputs at each step;
- the new `start.sh` messages;
- with an empty Hugging Face home and offline mode, tests passing, the checker loading and nothing written to that home.

**Expected result:** all met.

**Observed result:**
- Archive hash `e0ef44ca…53f1`; packages installed (torch 2.15.0, transformers 5.27.1, fastapi 0.128.0, uvicorn 0.40.0, Python 3.12.13).
- Model: "installed and verified against eval/FREEZE.json", then "OK: matches eval/FREEZE.json".
- Tests: 19, 67, 28 and 8, all OK.
- Server: "DayThread: http://127.0.0.1:8771"; GET / 200; checker loaded with the frozen revision and 0.05.
- `start.sh` without Python 3.12: the two-line advice and exit 1. Before the model: the reuse notice, the no-checker warning, then the server with `checker.loaded` false.
- Empty Hugging Face home, offline: acceptance 19 OK, reference 67 OK, checker loaded, 0 files written to that home.
- Aditya's demo database unchanged (`c8226cba…`).

**Checks that failed and subsequent revision:**
- The first scripted attempt used `${PIPESTATUS[0]}`, which zsh does not set, and stopped under `set -u` after the install. The install was then checked by importing the packages.
- The no-checker warning pointed to "'Install and run', step 3"; the model is step 2 there. The message now names "'The trained model', option A".

**Shared assumptions:** this machine's uv cache and Hugging Face cache stand in for a clean machine; they do not.

**Remaining limits:** not a clean machine and not a person reading the README. The Drive download step was not exercised; it needs an invited Google account in a browser. Linux was not tried.

**Reviewer or automated checker:** automated commands run by Claude.

**What would falsify the claim:** a fresh extraction where any documented step gives a different output, or a Hugging Face file request with the packaged checker.

---

## V-18 — After the R2 remediation the suites pass, nothing frozen changed, links resolve and Frictional finds nothing to fix (2026-12-20)

**Claim:** The corrections for R2-01 to R2-14 changed documentation, the dashboard banner and `start.sh` only. They did not touch the model, the frozen evaluation files, the thresholds, the rules or the original predictions. Afterwards:
- the four suites pass with the trained model;
- the supplementary PM-5 and PM-6 checks pass;
- the rebuilt dashboard works with and without a model;
- every Markdown link resolves from a fresh extraction;
- Frictional validates with no P0 or P1 next step.

**Candidate revision or content identifier:** commits `d50035f6`, `3a4bdca1`, `fcebf4e5`, `480d845e` and `0b96f7f7`, with this entry and REMEDIATION.md in the commit that follows. Dashboard bundle `web/dist/assets/index-DJm_AQup.js`.

**Input sources / fixtures:** the repository; the installed checker; scratch databases on ports 8772 (no model) and 8773 (model); two fictional fixtures for PM-5 and PM-6; `runs/eval/challenges/*.json` for the challenge workflow outcomes. Aditya's demonstration database was not opened for writing.

**Environment and exact commands:** macOS arm64, `.venv` Python 3.12.13.
- **Tests:** `.venv/bin/python -B -m unittest discover -s tests/<suite> -t .` for acceptance, claude, unit, server and supplementary.
- **Model:** `scripts/model_package.py verify`.
- **Frozen files:** SHA-256 of every repository file named in `eval/FREEZE.json`.
- **Supplementary checks:** `.venv/bin/python -B -m eval.supplementary_checks --out runs/supplementary/pm5-pm6-20261220`.
- **Challenge workflow:** the frozen `rules.evaluate` and `rules.route` applied to each challenge sentence with its recorded fine-tuned score, using the same final-status logic as `_score_rows`.
- **Dashboard:** `npx tsc -b`, `npx oxlint src`, `npm run build`; `DAYTHREAD_CHECKER=<missing dir> ./start.sh` and `./start.sh` on scratch databases; Chrome through DevTools, Overview screenshot and console.
- **Notices:** a source-map build to a scratch folder, then `scripts/third_party_notices.py`.
- **Links and audits:** the stdlib link check on `git archive 0b96f7f7`; `frictional audit … --mode student` (Git and standalone), then `frictional validate`; `python3 scripts/validate_course.py`.

**Acceptance criteria:**
- 19/67/28/8 OK with 0 skipped; supplementary 3 OK;
- the model verifies;
- every frozen repository file matches;
- the new banner shows when no model is loaded;
- 0 inaccessible links once REMEDIATION.md exists;
- both Frictional reports valid with no P0 or P1;
- the validator shows only the known 32 "Non-Python implementation" findings for tracked files.

**Expected result:** all met.

**Observed result:**
- **Tests:** acceptance 19 OK, reference 67 OK, unit 28 OK, server 8 OK, supplementary 3 OK; 0 skipped. Model: "OK: matches eval/FREEZE.json". The 24 project files named in FREEZE.json match. Demo database SHA-256 still `c8226cba…`.
- **Supplementary checks:**
  - PM-5: both interpretations accepted for the same exact quote.
  - PM-6: 0 decisions and 0 receipts with the instruction alone. After a fall, 1 proposal stayed `pending`. Tool calls were only `record_turn`, `verify_raw` and `run_checks`.
- **Challenge workflow outcomes:** CH-1 and CH-2 `concern` (`fall`); CH-3 `no_concern` (negation); CH-4 `no_concern` (model 0.000361; `other_person` also fired); CH-5 `no_concern` (`other_sense`).
- **Dashboard:**
  - `tsc` clean and `oxlint` exit 0; build `index-DJm_AQup.js`.
  - No model: GET / 200 serving that bundle, and the banner reads "…install the model archive (README, 'The trained model', option A), then press Reload checker." The console was empty.
  - With the model: checker loaded (frozen revision, 0.05), and the Lab endpoint answers.
- **Notices:** 33 bundled package directories plus 4 other copied assets. Licenses: 24 MIT, 10 ISC, 1 MIT/ISC/BSD-3-Clause, 1 Apache-2.0 (class-variance-authority), 1 OFL-1.1 (Geist). Every package had a license file.
- **Frictional on `0b96f7f7`:**
  - Git mode: valid, **no next steps**. CONTRIBUTIONS 7 of 7, outcomes marked in 3, VERIFICATION 11 of 11, 20 entries.
  - Standalone: valid; P2 commit-history only (an extraction has no Git history).
- **Links:** 410 links. The 2 inaccessible ones were the not-yet-written REMEDIATION.md, so the check is repeated after this commit.
- **Validator:** exit 1. Tracked findings: 32 "Non-Python implementation", plus the same 2 links to REMEDIATION.md.

**Checks that failed and subsequent revision:**
- My frozen-file script matched the key `/base_model_files/README.md` against the project README and reported a change; re-reading FREEZE.json showed the key belongs to the base model's snapshot.
- I first wrote that P-01 and PM-1 were committed in the same commit. PM-1 was in fact committed in `368c3f15` on 2026-12-17, and the audit note was corrected before commit.
- `start.sh` ignored `DAYTHREAD_CHECKER` when warning about a missing model; fixed.

**Shared assumptions:** the source-map build includes the same packages as the committed bundle; the dependencies are unchanged, so it should.

**Remaining limits:**
- The supplementary checks were written after R2, by Claude.
- PM-5's human comparison is pending.
- The browser check covered one view in one theme; the other views did not change.
- Tests ran on this machine only.

**Reviewer or automated checker:** automated commands run by Claude.

**What would falsify the claim:** any frozen file differing from FREEZE.json, a failing suite, an inaccessible link in an extraction of the final commit, or a Frictional P0/P1.

---

## V-19 — The public Drive folder serves the frozen model archive and the exact stranger-run snapshot; R2 second pass checked (2026-12-20)

**Claim:** Anyone with the link can download the model archive from "DayThread - INFO 7375 - Final Submission" without signing in. The downloaded archive is byte-identical to the frozen release archive. The Git bundle's project tree equals `d5ebf11c`'s. After the R2 second pass, the links, the suites, Frictional and the validator are as stated below.

**Candidate revision or content identifier:** commit `35b9b792`; Drive folder `1iVjM8PQUvkMwNdE6UNO9eHLZWK0Fo8Tz`; archive SHA-256 `e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1`.

**Input sources / fixtures:** the public Drive folder, downloaded to an empty scratch folder outside the repository; `release/daythread-checker-20261218T193357Z.tar` (the copy packed on 2026-12-18).

**Environment and exact commands:**
- **Access:** `curl` on the folder URL with no credentials.
- **Download:** `uvx gdown "<folder URL>" -O <scratch>/`, the README's command.
- **Checksums:** `shasum -a 256` and `shasum -a 256 -c daythread-checker-20261218T193357Z.tar.sha256`; `cmp` against the release copy.
- **Bundle:** `git clone <bundle>`, then `git rev-parse HEAD:fall-2026/aditya-r/final-project` against `git rev-parse d5ebf11c:fall-2026/aditya-r/final-project`.
- **Checks:** the link check on `git archive 35b9b792`; Frictional (Git and standalone, student mode) with `validate`; `scripts/validate_course.py`; the five test suites.

**Acceptance criteria:**
- HTTP 200 without sign-in;
- the three files present;
- the archive hash equal to the README's, and `cmp` identical;
- equal tree hashes;
- 0 inaccessible links;
- both Frictional reports valid with no P0 or P1;
- the validator at its known 32 findings;
- all suites OK.

**Expected result:** all met.

**Observed result:**
- **Access:** HTTP 200, page title "DayThread - INFO 7375 - Final Submission - Google Drive". On 2026-12-19 the same URL redirected to sign-in, when the folder was restricted.
- **Download:** `gdown` exit 0. It fetched `daythread-checker-20261218T193357Z.tar` (332,062,720 bytes), its `.sha256` file (105 bytes) and `DayThread-d5ebf11c.bundle` (772,797 bytes, SHA-256 `6d758efbdcde727c2fdc3d64f748331ec82085c3260c545595e9404a8a15cf5d`) into a subfolder named after the Drive folder. The README's path now includes that subfolder.
- **Checksums:** archive SHA-256 `e0ef44ca…53f1`; `shasum -c` OK; `cmp` identical to the release copy.
- **Bundle:** head `abcb45e1067aafb7908ec21d5b0b088c5e504777` (refs `HEAD` and `stranger-run`). Project tree `29f6690d6637f5a7c7263ac0a35bb607ea316a87` for both the snapshot and `d5ebf11c`.
- **Recording:** none in the folder.
- **Links:** 420, 0 inaccessible.
- **Frictional:** Git mode valid, no next steps, CONTRIBUTIONS 7 of 7, outcomes marked in 3, VERIFICATION 11 of 11. Standalone valid, P2 commit-history only.
- **Validator:** exit 1; only the 32 "Non-Python implementation" findings for tracked files.
- **Tests:** acceptance 19, reference 67, unit 28, server 8 and supplementary 3, all OK.

**Checks that failed and subsequent revision:** the README's earlier `gdown` example would have left `ARCHIVE` pointing at the wrong folder, because `gdown` adds a subfolder named after the Drive folder. The README now gives the full path.

**Shared assumptions:** the Drive copy stays as uploaded. A later re-upload would need this check repeated.

**Remaining limits:** the demonstration recording does not exist yet, so nothing about it is verified. A public link can be copied by anyone; Aditya's retention policy (data-boundary D16) governs revocation, and copies already downloaded are outside his control.

**Reviewer or automated checker:** automated commands run by Claude.

**What would falsify the claim:** a Drive download whose SHA-256 differs from `e0ef44ca…53f1`, or a bundle whose project tree differs from `d5ebf11c`'s.

---

## V-20 — The demo recording on Drive is the file Aditya recorded, losslessly converted to MP4 (2026-12-20)

**Claim:** `Project demo - DayThread.mp4` in the public Drive folder is byte-identical to the MP4 made from Aditya's recording, and its video and audio streams are identical to his original `.mov`.

**Candidate revision or content identifier:** SHA-256 `bb754f4604abf9a8abc9e69b76b47ea34a15005a5b97482e1d2ce23119910c45`; Drive file id `1h-uLvtNTSN0pv19Cx_lAUYslU7oG-vrD`; source `Project demo - DayThread.mov` (SHA-256 `f2e147be6c3169fed54c47a36cab14f550f474a1026a45ec2851a224b9d080c8`, kept on Aditya's machine).

**Input sources / fixtures:** Aditya's screen recording of 2026-12-20, made on a fresh scratch database (`/tmp/daythread-recording-20261220.sqlite`, not the demonstration database).

**Environment and exact commands:**
- `ffmpeg -i <mov> -map 0 -c copy -movflags +faststart <mp4>`: a remux, with no re-encoding.
- `ffmpeg -i <file> -map 0:v -c copy -f md5 -` and the same with `-map 0:a`, on both files.
- `ffprobe` for the streams and the duration.
- `uvx gdown <folder> --json` to find the file id; `uvx gdown "https://drive.google.com/uc?id=<id>" -O <scratch>/`; `shasum -a 256`.
- `curl` on the `/file/d/<id>/view` URL without credentials.

**Acceptance criteria:** identical stream checksums; the Drive copy's SHA-256 equal to the local MP4's; the view link opens without sign-in.

**Expected result:** all met.

**Observed result:**
- **Streams:** video MD5 `63d12338…7e18` and audio MD5 `eee44da5…614b`, the same in the `.mov` and the `.mp4`; H.264 3456×2234 and AAC in both.
- **Duration:** 344.5 s, which is **over the brief's 300 s limit** (Aditya chose to submit it as recorded).
- **Drive copy:** 126,056,152 bytes, SHA-256 `bb754f46…0c45`, a match. The view URL returns HTTP 200.
- **Content, checked before conversion:** a local transcript (faster-whisper `small.en`, on this machine) and sampled frames. The recording server's audit trail shows every gate event the video narrates, 26 events: `target_not_allowed`, `prop-0003`, `superseded_proposal`, `rcpt-0001` and `already_executed`.

**Checks that failed and subsequent revision:** the length exceeds 5:00, and the held-out D4 and D6 numbers are narrated while the screen shows the development charts. Both were reported to Aditya, who decided to keep the recording.

**Shared assumptions:** Drive keeps the file as uploaded; a re-upload would need this check repeated.

**Remaining limits:** the narration is Aditya's; Claude did not judge its wording. The transcript was used only for this check and is not stored in the repository.

**Reviewer or automated checker:** automated commands run by Claude.

**What would falsify the claim:** a Drive download whose SHA-256 differs from `bb754f46…0c45`.

---

## V-21 — R3: the final Frictional self-audit of the submission candidate, and the submission checks (2026-12-20)

**Claim:** On the submission candidate, Frictional 0.2.0 reports no next step in Git-history mode, and only the expected no-history P2 on a standalone extraction. All 125 tests pass. The frozen evaluation artifacts are unchanged since the held-out run. The Drive links work, and their files match the documented checksums. The recording's real length is disclosed. The tracked submission contains no credentials, private datasets, model weights, video or caches.

**Candidate revision or content identifier:** reviewed commit `182bcfbc4b1094980ac41e59792db97eb0999ffc`. Frictional `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4`, version 0.2.0. Its checkout is clean, and that commit is also the upstream HEAD of `https://github.com/nikbearbrown/frictional` (checked with `git ls-remote`).

**Input sources / fixtures:** the project folder in this clone (Git-history mode), and `git archive 182bcfbc:fall-2026/aditya-r/final-project` extracted to an empty private folder (standalone mode; 203 files). The raw reports are kept privately, under `_private/R3-20261220-182bcfbc/`, as data-boundary D9 requires.

**Environment and exact commands:**
- **Audit:** `/usr/local/bin/python3 frictional_cli.py audit <target> --out <dir> --mode student --deadline 2026-12-20T23:59:00-05:00` for each mode, then `frictional_cli.py validate <dir>/report.json`.
- **Tests:** `.venv/bin/python -B -m unittest discover -s tests/<suite> -t .` for the five suites.
- **Frozen files:** `scripts/model_package.py verify`, and `git diff --quiet 25b6c787 HEAD --` on the evaluation results, `eval/FREEZE.json`, `eval/final.py`, the baseline freeze, the seal and the training and development data.
- **Drive:** `curl` without credentials on the folder and on the video's view link; `uvx gdown` of the video and the model archive into scratch folders; `shasum -a 256`; `ffprobe` for the duration.
- **Hygiene:** `git ls-files` on the folder, checked for media, weight, archive, database, cache and environment paths, and for the largest files; `git grep` for key and token patterns, and for held-out or practice text.
- **Links and validator:** the stdlib link check on an extraction of the working tree; `python3 scripts/validate_course.py`.

**Acceptance criteria:**
- both reports valid, with no P0 or P1;
- 19/67/28/8 OK plus 3 supplementary;
- frozen files unchanged;
- links HTTP 200, and checksums equal to `bb754f46…0c45` (video) and `e0ef44ca…53f1` (model);
- the documented duration equal to the measured one;
- no forbidden tracked content;
- 0 inaccessible links;
- the validator at its known 32 findings.

**Expected result:** all met.

**Observed result:**
- **Frictional, Git mode** (run at 2026-12-21T01:51:58Z): exit 0, valid. **Next steps: none.**
  - FRICTIONAL.md: 22 entries, all dated, 3 marked retrospective, every template row filled 22/22. 13 commit references, of which 11 are in this folder's history (the other 2 are the course base and the Frictional revision, both external).
  - Log dates near commits 5/5; commit days near log entries 6/6.
  - CONTRIBUTIONS 7 of 7; prediction outcomes marked 3 of 3 (mean squared error 0.142); VERIFICATION 11 of 11.
  - README: every heading cue recognised.
  - 68 first-parent commits, all under one author identity; Claude's work is marked by trailers.
  - One file of 5 MB or more in the *worktree*: the untracked, Git-ignored `models/` weights. None is tracked.
- **Frictional, standalone** (same minute): exit 0, valid. Next steps: P2 commit-history only, because an extraction has no `.git`. The other counts are the same as in Git mode.
- **Tests:** acceptance 19, reference 67, unit 28 and server 8 (122) OK, plus supplementary 3 OK; 0 skipped. The model matches FREEZE.json. All frozen evaluation paths are unchanged since `25b6c787`, and FREEZE.json since `c1149c92`. The demonstration database is unchanged (`c8226cba…`).
- **Drive:** the folder and the video view both return HTTP 200 without sign-in.
  - Video: SHA-256 `bb754f46…0c45`, 126,056,152 bytes, 344.5 s, matching the README's "5:44.5, over the brief's 5:00 limit".
  - Model archive: SHA-256 `e0ef44ca…53f1`, 332,062,720 bytes.
- **Hygiene:** 203 tracked files. None is a media, weight, archive, database, cache, environment or `_private` file; the largest is a 1.4 MB stranger-run screenshot. No key or token patterns. The only held-out-schema match is the placeholder row `"text": "..."` in GENERATION-PROMPT.md. The result JSON files hold ids and scores, with no text field.
- **Consistency:** the headline numbers (F2 0.891 vs 0.510, 18/20, FPR 3/20, 16 of 20 reaching review against 17 required) agree across the README, the packet, PREDICTIONS and the REPORT. No other values conflict.
- **Links:** 431 links, 0 inaccessible. **Validator:** exit 1, with only the 32 known "Non-Python implementation" findings.

**Checks that failed and subsequent revision:** none. The README's stale "Still to come: … R3" line was updated in this commit.

**Shared assumptions:** Frictional's checks are heuristics. A filled field is not necessarily a good one, and its counts are descriptive, not a grade.

**Remaining limits, unchanged and disclosed:**
- the recording runs 5:44.5, over the brief's 5:00;
- the course validator flags the TypeScript dashboard (32 findings);
- D6 failed (16/20);
- Day 2 retrieval was not built;
- the loop has no runtime tool selection;
- the held-out data come from the same model family and number only 40 rows;
- no by-hand install on a clean machine;
- Frictional's optional container run (`--run`) was not performed, because the Docker daemon was not running.

**Reviewer or automated checker:** automated commands run by Claude at Aditya's instruction. The confirmation rerun on the commit that records this entry is reported outside this file, since a commit cannot contain its own result.

**What would falsify the claim:** a Frictional P0/P1 on the submission commit, a failing suite, a changed frozen file, a checksum mismatch, or a forbidden tracked file.
