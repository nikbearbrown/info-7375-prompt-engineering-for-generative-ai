# VERIFICATION — DayThread final project

One block per important claim. A claim is listed only once a check has actually run. Claims about
the DayThread system will be added as it is built. Field labels follow the Frictional tool's
VERIFICATION fields (`course_evidence.py` @ ad1df6f); the course repo has no VERIFICATION
template. Related: [FRICTIONAL.md](FRICTIONAL.md) · [packet/](packet/brief.md).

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
