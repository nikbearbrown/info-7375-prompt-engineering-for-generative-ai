# REUSE-MAP — What comes from JS1–JS5, and how

*Drafted by Claude Code on 2026-12-14, at my request. I check it before the code is copied. **Nothing has been copied yet.** Each row is a plan.*

**The rule:** this project is self-contained. Reused code is **copied** into this folder, never imported from the sibling folders. **The JS1–JS5 folders are not changed.** Each copy is traced to its source by path, commit and SHA-256.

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
| `js2-loop-tools-diff/policy.py` | `841dbce4` | `a7f3e2f384ed` | 119 | ADAPT | `policy.py`: this folder's read and write paths; the same two hosts, GET only, no redirects |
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
