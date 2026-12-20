# REUSE-MAP — What comes from JS1–JS5, and how

*Drafted by Claude Code on 2026-12-14, at my request. I check it before the code is copied. **Nothing has been copied yet.** Each row is a plan.*

> **Status on 2026-12-17 (added by Claude Code).** The plan below is kept as it was written on 2026-12-14. The section "[What was actually done](#what-was-actually-done-2026-12-17)" just after it records what was copied, what was adapted, what was not carried over, and where the work departs from the plan. Two parts of the plan were **not built** on 2026-12-17: `check_reuse.py` with `reuse/PINS.json`, and the saved diffs in `reuse/diffs/`. **They were built on 2026-12-18** (see "[The reuse check](#the-reuse-check-2026-12-18)" below).

## What was actually done (2026-12-17)

**Copied byte for byte.** The SHA-256 of each copy, computed on 2026-12-17, equals the source hash in the plan below.

| Copy in this folder | Source | SHA-256 |
|---|---|---|
| `postings.py` | JS3, `c5dd2f44` | `7c57f44a5402` |
| `job_filter.py` | JS3, `7757d59c` | `1786c1031fc0` |
| `rules/filter_rules.json` | JS3, `7757d59c` | `50eacdb13bd6` |
| `rules/us_locations.json` | JS3, `c5dd2f44` | `8fbadc763851` |
| `rules/boilerplate.json` | JS3, `c5dd2f44` | `8327bfe3e91a` |
| `claims.py` | JS4, `ec1850c4` (no import change was needed) | `8e3ff96de19c` |
| `persona/priya-nair.resume.example.json` | JS2, `841dbce4` | `a4fdbc960457` |
| `fingerprint.py` | JS5, `8a946392` | `4fb34cbcd916` |
| `tests/netguard/sitecustomize.py` | JS5, `af2c3230` | `3947aa1873c7` |

**Adapted.** Each file's docstring names its source, its commit, and what changed. Since 2026-12-18, each adapted file's changes are also saved as a diff in `reuse/diffs/`.

| File | Source | When |
|---|---|---|
| `policy.py` | JS2 `policy.py` | 2026-12-16 |
| `pause.py` | JS5 `pause.py` (fixes F10; AM12 on 2026-12-17: pausing needs an approver) | 2026-12-16 |
| `proposal.py` | JS5 `proposal.py`: `assemble()` on 2026-12-16; `classify()` on 2026-12-17, using the JS3 rules, unchanged. On 2026-12-18 `classify()` gained an optional `auth` pattern pair, used only by `evaluation/rewording.py`. Later on 2026-12-18 the authorization patterns were widened on the development variants RD01–RD05, RD08 and RD09 only; a comment in `proposal.py` names the variant behind each added alternative | 2026-12-16 to 12-18 |
| `wrong_versions.py` | JS5 `wrong_versions.py`: the runner only; every wrong version is new | 2026-12-16 |
| `agent.py` | JS5 `run_js5.py` and `js5_worker.py`, and the fetch-and-retry step (`s2_fetch`) of JS4 `watcher.py` | 2026-12-17 |
| `evaluation/evaluate.py` | JS5 `evaluation_set.py` (`35e67247`): how an outcome is computed for one of JS5's 53 cases; everything else is new | 2026-12-18 |

**Departures from the plan:**

- **The rules file keeps its JS3 name,** `rules/filter_rules.json`, not `filter_rules.v1.2.json`. `job_filter.py` loads that exact name, and renaming it would have turned a COPY into an ADAPT. The rules are JS3 v1.2, unchanged. The tuning of 2026-12-18 changed only the authorization patterns in `proposal.py`.
- **`watcher.py`, `providers.py` and `config/watch.json` were not copied.** `agent.py` took only the watcher's fetch-and-retry step. The two board URLs are in `liveness.py` (`LISTING_URLS`), and the allowed hosts are in `policy.py` (`ALLOWED_HOSTS`).
- **JS4's `shared_memory.py` and `s12_checks.py` were not carried over.** There is no `memory.py` and no `run_checks.py`. A later run compares contents through the shortlist entries (`Gate.mark_changed`, C9.3). The single-posting lookups are done by the liveness check and by `gate_cli.py verify`, with their evidence in `liveness/`.
- **`tests/helpers.py` was not adapted.** The test harness (`tests/gate_harness.py`, `tests/regression_support.py`) was written new.
- **`review/run_review.py` (2026-12-19) is adapted from JS5's `review/run_review.py`** (`3c7725f8`, sha256 `50d579927a2d`): the same isolation, with the final project's folder and brief. It is not in `reuse/PINS.json`, because it was not in the plan and it runs the audit, not the agent. Its docstring lists what changed.
- **`independent_check.py` was written new on 2026-12-18, not adapted from JS5's.** JS5's version checked a proposal fingerprint; this one checks a saved review card and its raw file. It has no pin in `reuse/PINS.json`. **Not built yet:** the claim-graph and link checks. (`evaluate.py`, `check_reuse.py` and `reuse/PINS.json` were built on 2026-12-18.)
- **The web UI is `pages.py` and `server.py`, not a `web/` folder.** The pages are built in Python with every value escaped, and the CSS is served by the same local server.

**The data actually reused:**

- **`fixtures/listings/`** holds 76 postings (46 Anthropic, 30 OpenAI) taken from the two JS5 raw files, by `fixtures/build_fixtures.py`. `fixtures/MANIFEST.json` records, for each posting, its source file, the source file's SHA-256 and its JSON path.
  - **This departs from the plan.** The plan said the fixtures would be the evaluation-set postings. They are not. All 76 come from the 1,090 postings that are **excluded** from the held-out pool (EVALUATION-DESIGN.md §3.2): 36 JS5 proposals, 15 JS5 cases, 1 JS5 escalation and 24 JS5 skips. That way an offline run never computes an outcome for a posting that could be held out. `tests/test_agent.py` (`Fixtures`) checks that no fixture key is in the pool.
- **`evaluation/build_pool.py`** reads the two raw files, JS5's proposal, JS5's `cases.json` and the JS3 v1.1 and v1.2 results, and refuses to run unless each file's SHA-256 matches its pinned value. It prints counts only.

**New in this project:** `check_reuse.py`, `review_card.py`, `gate.py`, `reasons.py`, `liveness.py`, `app.py`, `pages.py`, `server.py`, `gate_cli.py`, `evaluation/build_pool.py`, `evaluation/draw_sample.py`, `evaluation/label.py`, `evaluation/seal.py`, `evaluation/js5_agreement.py`, `evaluation/failure_cases.py` and `evaluation/rewording.py` (2026-12-18; `rewording.py` holds a copy of JS5's two authorization patterns, as its "before", which `tests/test_rewording.py` checks against the JS5 side of `reuse/diffs/proposal.py.diff`), `fixtures/build_fixtures.py`, `independent_check.py` (2026-12-18), and every file in `tests/` except the network guard.

**The rule:** this project is self-contained. Reused code is **copied** into this folder, never imported from the sibling folders. **The JS1–JS5 folders are not changed.** Each copy is traced to its source by path, commit and SHA-256.

## The reuse check (2026-12-18)

`check_reuse.py` (standard library only) checks every pin in `reuse/PINS.json`: 9 copies and 6 adaptations.

| Step | Applies to | What it checks | Needs |
|---|---|---|---|
| 1 | COPY | The copy's SHA-256 equals the pinned source SHA-256 | This folder only |
| 2 | ADAPT | The diff file exists, and its SHA-256 equals its pin | This folder only |
| 3 | ADAPT | The diff's source side hashes to the pinned source SHA-256 | This folder only |
| 4 | ADAPT | The diff's target side is byte for byte the adapted file as it is now | This folder only |
| 5 | Both | **Source verification:** `git show <commit>:<path>` hashes to the pinned SHA-256, and so does the file in the sibling JS folder, if present | The JS folders' git history |

- **Each diff has full context:** the whole file in one hunk. So it holds both the source and the adapted file, and steps 1–4 run without the JS folders.
- **In a sparse or partial clone, step 5 says SKIPPED, never passed.** It downloads nothing. `--strict` makes a skipped step fail. (Until 2026-12-19 it recognized only one of git's two marks of a partial clone, so in a partial clone made by git 2.46 step 5 failed instead. Found by the stranger-run preflight and fixed, with a test and WV109: [evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs).)
- **After a change to an adapted file,** `python3 -B check_reuse.py pin` rewrites the pins and diffs from git history. The change to the diff is then reviewed in git before it is committed.
- **Result on 2026-12-18:** `python3 -B check_reuse.py --strict` passed all 44 steps. Every source hash in `reuse/PINS.json` equals the hash this map listed on 2026-12-14. Again on 2026-12-19, after each re-pinning (saved: [evidence.md §6 and §7](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections)).
- **The tests** (`tests/test_check_reuse.py`, written by Claude Code) check each step on synthetic files. On the real files they check steps 1–3, and that one changed byte in a real copy is caught.

## The source folders (their final commits)

| Assignment | Folder | Final commit |
|---|---|---|
| JS1 | `../js1-contract-and-watch/` | `73260d28` |
| JS2 | `../js2-loop-tools-diff/` | `77f570f2` |
| JS3 | `../js3-filter-tool-score/` | `545c4cbb` |
| JS4 | `../js4-plan-evidence-memory/` | `afc7b424` |
| JS5 | `../js5-gate-register-run/` | `df734589` |

## How to read the plan column

- **COPY:** copied byte for byte. The copy's SHA-256 must equal the source's.
- **ADAPT:** copied, then changed. The changes are saved as a diff (`reuse/diffs/<file>.diff`) and listed in `reuse/PINS.json`. Import paths always change, because the JS4 and JS5 files load their sources from sibling folders (JS4 `pins.py`, JS5 `reuse.py`).
- **REFERENCE:** read as a starting point and rewritten. No copy is made.
- **DOC:** carried into a document, not into code.
- **NEW:** written for this project.

*Commit:* the last commit that changed the file, from `git log -1 -- <path>`. *SHA-256:* the first 12 hex characters of the file as it is now, which equals the committed version (the working tree was clean on 2026-12-14).

## The map, feature by feature

### 1. The persona, the contract and the never-list

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js2-loop-tools-diff/persona/priya-nair.resume.example.json` | `841dbce4` | `a4fdbc960457` | 60 | COPY | `persona/` |
| `js1-contract-and-watch/CONTRACT.md` (§3, the never-list) | `f1e16957` | `f647e096358a` | 358 | DOC | [CONTRACT.md §12](CONTRACT.md) |
| `js5-gate-register-run/APPROVAL.md` (§4, Priya's assumed status) | `0b75a499` | `76adb0394868` | 185 | DOC | [CONTRACT.md C1.4](CONTRACT.md) |

### 2. Tools and the permission policy

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js2-loop-tools-diff/policy.py` | `841dbce4` | `a7f3e2f384ed` | 119 | ADAPT | `policy.py`: the same two hosts, GET only, no redirects (`check_request` and `RefuseRedirects`, called by `agent.py` and `liveness.py`). The read and write class (`Policy`) is copied but not used in this project (corrected 2026-12-19, audit F7) |
| `js2-loop-tools-diff/providers.py` | `841dbce4` | `f27de4229a3b` | 62 | COPY | `providers.py` |
| `js4-plan-evidence-memory/config/watch.json` | `6051f268` | `03618137bc34` | 7 | COPY | `config/watch.json` (Anthropic on Greenhouse, OpenAI on Ashby) |
| `js4-plan-evidence-memory/watcher.py` | `ec1850c4` | `37c0e24cd45c` | 515 | ADAPT | `watcher.py`: import paths; this folder's `runs/` and `memory/`. Budget, retry and the suspicious-drop check unchanged |

### 3. Reading and filtering postings

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js3-filter-tool-score/postings.py` | `c5dd2f44` | `7c57f44a5402` | 130 | COPY | `postings.py` |
| `js3-filter-tool-score/job_filter.py` | `7757d59c` | `1786c1031fc0` | 452 | COPY | `job_filter.py` |
| `js3-filter-tool-score/rules/filter_rules.json` | `7757d59c` | `50eacdb13bd6` | 102 | COPY | `rules/filter_rules.v1.2.json`. Any rule change is a new file (`v1.3`), tuned on the **development set only** |
| `js3-filter-tool-score/rules/us_locations.json` | `c5dd2f44` | `8fbadc763851` | 26 | COPY | `rules/` |
| `js3-filter-tool-score/rules/boilerplate.json` | `c5dd2f44` | `8327bfe3e91a` | 101 | COPY | `rules/` |

### 4. Evidence and memory

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js4-plan-evidence-memory/claims.py` | `ec1850c4` | `8e3ff96de19c` | 180 | COPY | `claims.py`. Adapt only if its imports require it |
| `js4-plan-evidence-memory/shared_memory.py` | `6051f268` | `88e14921d704` | 211 | ADAPT | `memory.py`: this folder's paths |
| `js4-plan-evidence-memory/s12_checks.py` | `ec1850c4` | `e3aa54b184ea` | 352 | ADAPT | `run_checks.py`: the independent checks of one run. It must keep importing **none** of the agent's code |

### 5. The proposal, the fingerprint and the review card

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js5-gate-register-run/fingerprint.py` | `8a946392` | `4fb34cbcd916` | 24 | COPY | `fingerprint.py`. The card hash uses the same canonical form |
| `js5-gate-register-run/proposal.py` | `af2c3230` | `ac5b82785fb0` | 231 | ADAPT | `proposal.py`: builds review cards (the full text, its SHA-256 and length); authorization patterns widened on the development set only (below) |
| — | — | — | — | NEW | `review_card.py`: the card payload and `card_hash` ([CONTRACT.md §2–§3](CONTRACT.md)) |

### 6. The gate

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js5-gate-register-run/gate.py` | `48ac7b53` | `8cf8b5d0a8b8` | 330 | REFERENCE | A new `gate.py`, written to my completed CONTRACT.md and my test cases, **after** they are committed. JS5's P1–P7 logic is the starting point |
| `js5-gate-register-run/approve.py` | `48ac7b53` | `b37a23069e15` | 181 | REFERENCE | Decisions are accepted only through the review page (CONTRACT A10). Its command-line approval path is not carried over |
| `js5-gate-register-run/pause.py` | `8a946392` | `9685b08d4d03` | 124 | ADAPT | `pause.py`: a resume must be logged; a missing `PAUSED` file with a "paused" log stays paused (fixes F10) |

### 7. The loop

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js5-gate-register-run/run_js5.py` | `8a946392` | `465909ef8dd8` | 132 | ADAPT | `agent.py`: one loop with `--offline` and `--live`; exits and budget stated in code; the timeline written as it runs |
| `js5-gate-register-run/js5_worker.py` | `8a946392` | `c57332b5d628` | 39 | ADAPT | Merged into `agent.py`. It called JS4's `run_worker` from the sibling folder; the copy calls this folder's `watcher.py` |

### 8. Evaluation, checks and tests

| Source file | Commit | SHA-256 | Lines | Plan | Target and changes |
|---|---|---|---:|---|---|
| `js5-gate-register-run/evaluation_set.py` | `35e67247` | `9664071d40f5` | 314 | ADAPT | `evaluate.py`: development and held-out splits; misses, wrong keeps, reason coverage ([EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md)) |
| `js5-gate-register-run/independent_check.py` | `48ac7b53` | `e3decddb3887` | 108 | ADAPT | `independent_check.py`: recomputes card hashes without importing the project's code, for the controlled failure |
| `js5-gate-register-run/claim_graph_check.py` | `30052f0f` | `956921837d12` | 238 | ADAPT | Paths for this folder's packet |
| `js5-gate-register-run/link_check.py` | `30052f0f` | `82818fd528e4` | 108 | ADAPT | Paths for this folder |
| `js5-gate-register-run/wrong_versions.py` | `30052f0f` | `9ceee9d4914e` | 163 | ADAPT | Planted wrong versions of the **new** gate (for example, one that skips the card-hash check); the tests must catch each |
| `js5-gate-register-run/tests/netguard/sitecustomize.py` | `af2c3230` | `3947aa1873c7` | 33 | COPY | `tests/netguard/`: blocks network access during tests |
| `js5-gate-register-run/tests/helpers.py` | `af2c3230` | `f9cb84a65199` | 92 | ADAPT | `tests/helpers.py` |

### 9. Replaced: the sibling-folder loaders

| Source file | Commit | SHA-256 | Lines | Plan | Why |
|---|---|---|---:|---|---|
| `js4-plan-evidence-memory/pins.py` | `6051f268` | `dc65c92c0ed8` | 77 | REFERENCE | It pins and imports JS2 and JS3 files from their folders. Replaced by `check_reuse.py` |
| `js5-gate-register-run/reuse.py` | `8a946392` | `5d7f48da5df9` | 73 | REFERENCE | It pins and imports JS4 from its folder. Replaced by `check_reuse.py` |

### 10. New in this project

`review_card.py`, the new `gate.py`, `app.py` and `web/` (the local web UI), the blind labeling tool, `check_reuse.py`, and the evaluation's held-out split. None of these has a JS1–JS5 source.

## Data reused

| Source | Commit | SHA-256 (full) | What it holds | Plan |
|---|---|---|---|---|
| `js5-gate-register-run/runs/js5-live-2026-12-12/anthropic/raw-greenhouse-anthropic-attempt1-http200.json` | `4c71974c` | `fffd230f096fbd2334d28005d679745e0cad6159ddba74751de9f8cf3a7caa8e` | 718 public Anthropic postings, observed 2026-12-12 | An **extract** of only the postings in the evaluation sets goes into `fixtures/`. Each one records this file, its SHA-256 and its JSON path, so it can be checked against the original |
| `js5-gate-register-run/runs/js5-live-2026-12-12/openai/raw-ashby-openai-attempt1-http200.json` | `4c71974c` | `2a86ccea38da4c3128c44cb60bcd14a281b5dcda368961c5ce35fb0c63ccb321` | 904 public OpenAI postings, observed 2026-12-12 | As above |
| `js5-gate-register-run/evaluation/cases.json` (`35e67247`) and `expected.csv` (`1b8a5ecd`) | as listed | `0a6bf8d13caa…` and `f1e5d090fbb8…` | JS5's 53 cases, which I labeled in JS5 | A **regression set** only. **Never held-out:** I have already seen these postings and labeled them |

The two raw files total about 26 MB, so they are not copied whole.

## JS5 defects this project fixes (in its own copies only)

| JS5 defect | Fixed where |
|---|---|
| F4: the shortlist kept an item after a later refusal; a revocation applied only at the next apply; no supersession | [CONTRACT.md C6.3, C9.2, C9.3](CONTRACT.md) |
| F6 (partly): approval independence was unrecorded, and the approval held no reasons. A required reason records my judgment but does not prove it was independent | [CONTRACT.md C4.2](CONTRACT.md) |
| F8: the liveness check kept no raw evidence | [CONTRACT.md C10.3](CONTRACT.md) |
| F10: deleting the pause file by hand resumed without a record | [CONTRACT.md C11.4](CONTRACT.md) |
| Authorization patterns missed "not able to sponsor", "sponsorship is not available", "eligible for a security clearance" and "ability to obtain … clearance" | `proposal.py`, changed on the development variants only; tested on held-out variants ([EVALUATION-DESIGN.md §5](evaluation/EVALUATION-DESIGN.md)) |
| `show` cut the posting text at 6,000 characters (later fixed in JS5) | [CONTRACT.md C2.2](CONTRACT.md): the full text, never shortened |

## How the reuse will be checked

- **`reuse/PINS.json`** lists, for each copy: the source path, the source commit, the source SHA-256, the target path, the plan (COPY or ADAPT), and for ADAPT the diff file and its SHA-256.
- **`check_reuse.py`** (standard library only) will check:
  - each COPY target's SHA-256 equals the pinned source SHA-256;
  - each ADAPT target has its diff file, and the diff's SHA-256 matches its pin;
  - in a full clone, `git show <commit>:<source path>` produces the pinned SHA-256. In a sparse clone, the sources are not present: the check says it **skipped** this step and does not report it as passed.
- **A planted wrong copy** (one changed byte in a COPY file) must make `check_reuse.py` fail. That will be one of the tests.
