# DayThread — final project (INFO 7375, Fall 2026, Aditya Raj)

**Status (2026-12-20):**
- **Built and tested:** the application, the dashboard and the fine-tuned checker (run
  `20261218T193357Z`). All four test suites pass with the trained model.
- **Single held-out evaluation, run once on 2026-12-18:**
  - The model alone **passed** Aditya's D4 mark: F2 0.891 against the keyword baseline's 0.510,
    recall 18/20 and FPR 3/20. The FPR is exactly at the limit.
  - The full workflow **failed** one D6 criterion: 16 of 20 positives reached review, where 17 were
    required ([results](eval/results/final/REPORT.md)).
- **Controlled failure:** demonstrated by Aditya in the dashboard on 2026-12-18 and recorded from
  the database ([evidence](runs/demo/controlled-failure-20261218/EVIDENCE.md)). The omission is a
  fixed, constructed string, and the raw-record check is independent of the summary *text* only.
  The same model and rules score both paths, so a checker fault would not be caught this way.
- **Stranger run (2026-12-19):** Kshitij, a friend who did not help build it, ran it on his own Mac.
  Claude Code did the install and the 122 tests there (all passed). Kshitij did the controlled
  failure and the reviewed recovery in the dashboard. See [STRANGER-RUN.md](STRANGER-RUN.md).
- **Review (2026-12-20):** a fresh-context critique (R2) found 14 problems in the packet. Aditya
  judged all 14 genuine. Final disposition: 12 resolved, R2-02 partially resolved and R2-03 an
  acknowledged limitation. What was corrected and what remains is in
  [runs/review/R2-20261220/REMEDIATION.md](runs/review/R2-20261220/REMEDIATION.md).
- **Not built:** Day 2 retrieval of an exact Day 1 observation, one of Aditya's success criteria,
  and a loop that chooses tools or consults memory. See "What ran and what did not".
- **Demo recording (2026-12-20):** narrated by Aditya, length 5:44.5, which is over the brief's
  5:00 limit (Aditya's decision to submit it as recorded). See "Demo recording" below.
- **Decision and sign-off (2026-12-20):** Aditya chose **narrow** (transfer reflection 10.4) and signed
  the academic evidence while withholding approval for real-world deployment (audit note 9.6).
- **Final self-audit (R3, 2026-12-20):** Frictional 0.2.0 on the submission candidate. Git-history mode:
  no next steps; standalone: only the expected no-history note (VERIFICATION V-21).
- **Still to come:** the push to GitHub and the Canvas submission.

Everything here is local and synthetic. Nothing is sent anywhere.

## For graders and AI coding agents: quick start

**Start here.**
- **Demo video:** <https://drive.google.com/file/d/1h-uLvtNTSN0pv19Cx_lAUYslU7oG-vrD/view> (5:44.5; details
  under "Demo recording").
- **Model archive and other large files:** the public Drive folder
  <https://drive.google.com/drive/folders/1iVjM8PQUvkMwNdE6UNO9eHLZWK0Fo8Tz>.
- **For a reviewer's Claude Code:** [CLAUDE.md](CLAUDE.md) in this folder gives the setup steps, the
  commands not to run, where each piece of evidence is, and the known limitations. A prompt you can
  paste:

  > Read fall-2026/aditya-r/final-project/CLAUDE.md and README.md. Set the project up by following
  > the README quick start: download the model archive from the public Drive folder, verify its
  > SHA-256, install, run the four test suites, and start the dashboard. Report each result. Do not
  > run `eval.final run`, retrain, or modify, commit or push anything.

This section is written so that a person or a coding agent (for example Claude Code) can set the
project up without other context. Run every command from this folder,
`fall-2026/aditya-r/final-project/`. Each step says what to expect.

**What you need.**
1. **This folder**, at the commit named in the Canvas submission.
2. **The model archive, which is not in Git** (332,062,720 bytes: 332.1 MB, or 316.7 MiB). It is in Aditya's Google Drive folder
   "DayThread - INFO 7375 - Final Submission", which anyone with the link can view and download (Viewer):
   <https://drive.google.com/drive/folders/1iVjM8PQUvkMwNdE6UNO9eHLZWK0Fo8Tz>
   - `daythread-checker-20261218T193357Z.tar`: the model (332,062,720 bytes, SHA-256 `e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1`;
     the copy in this folder was downloaded and checked on 2026-12-20, VERIFICATION V-19);
   - `daythread-checker-20261218T193357Z.tar.sha256`: its checksum;
   - `DayThread-d5ebf11c.bundle`: the Git bundle given to the stranger-run tester. You do not need
     it if you have this folder; see "Git bundle and snapshot commit" below.
3. **Python 3.12** (see Prerequisites) and about 1.5 GB of free disk.

**Getting the archive from Drive.** The folder is public to anyone with the link, so no Google
sign-in is needed (Aditya's decision, 2026-12-20; until then it was restricted to people he
invited). Either way works:
- **A person:** open the link in a browser and download `daythread-checker-20261218T193357Z.tar`
  and its `.sha256` file. They normally land in `~/Downloads`. Then tell the agent where they are.
- **A coding agent:** fetch the whole folder (about 333 MB) with `gdown`, which needs `uv`, or
  `pip install gdown` and then `gdown …`:

  ```bash
  uvx gdown "https://drive.google.com/drive/folders/1iVjM8PQUvkMwNdE6UNO9eHLZWK0Fo8Tz" -O ~/Downloads/daythread-drive/
  # gdown creates a subfolder named after the Drive folder:
  ARCHIVE="$HOME/Downloads/daythread-drive/DayThread - INFO 7375 - Final Submission/daythread-checker-20261218T193357Z.tar"
  ```

  This exact command was run on 2026-12-20 and fetched the three files; the archive's SHA-256 matched.
- The demonstration recording is in the same folder (see "Demo recording" below).

## Demo recording

| Field | Value |
|---|---|
| File | `Project demo - DayThread.mp4`, in the Drive folder above, not in Git |
| Link | <https://drive.google.com/file/d/1h-uLvtNTSN0pv19Cx_lAUYslU7oG-vrD/view> (anyone with the link can view) |
| SHA-256 | `bb754f4604abf9a8abc9e69b76b47ea34a15005a5b97482e1d2ce23119910c45` |
| Size and length | 126,056,152 bytes; 5:44.5, which is **over the brief's 5:00 limit** |
| Format | H.264 video, 3456×2234; AAC audio |
| Provenance | Recorded by Aditya with macOS screen recording on 2026-12-20, narrated in his own voice. It runs on a fresh scratch database, not the demonstration database. The MP4 is a lossless remux of his `.mov`: the video and audio streams are bit-identical |
| Check | Downloaded back from Drive on 2026-12-20; the SHA-256 matched (VERIFICATION V-20) |

What it shows, in order:
1. The three cases, the loop trace and the AI analysis.
2. The controlled failure.
3. The gate: snapshot, approval, a policy refusal, a revision, the stale approval refused, a fresh
   approval and one simulated receipt, then a duplicate execution refused.
4. The audit trail.
5. The held-out result and its limits.
6. Aditya's decision.

Known shortcomings (Aditya accepted them on 2026-12-20): the length, and that the held-out D4 and D6
numbers are narrated while the screen has already scrolled to the development-set charts.

**Where the video and the model are not:** neither is in Git or in the Canvas ZIP, by Aditya's
decision (2026-12-20). The ZIP and this README give the Drive links and SHA-256 values instead.

**Steps (macOS or Linux shell):**

```bash
cd fall-2026/aditya-r/final-project
ARCHIVE="$HOME/Downloads/daythread-checker-20261218T193357Z.tar"   # wherever the archive was saved (see the gdown path above)

# 1. Check the archive. Expect exactly this hash; stop if it differs.
shasum -a 256 "$ARCHIVE"    # e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1

# 2. Create the environment. Expect exit 0; with an empty cache this downloads PyTorch.
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt

# 3. Install the model. Expect "installed and verified against eval/FREEZE.json", then "OK".
.venv/bin/python -B scripts/model_package.py install "$ARCHIVE" --sha256 e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py verify

# 4. Run the tests. Expect "OK" four times: 19, 67, 28 and 8 tests, none skipped.
for s in acceptance claude unit server; do .venv/bin/python -B -m unittest discover -s tests/$s -t . ; done

# 5. Start the dashboard. Expect "DayThread: http://127.0.0.1:8765"; open it in a browser.
./start.sh
```

**Agents: do not**
- run `eval.final run`. The held-out evaluation ran once, on 2026-12-18. It refuses a second run,
  and the held-out file is not in this folder;
- retrain, unless asked. A retrained model is a different model from the one the results describe;
- change thresholds, rules or the frozen files listed in `eval/FREEZE.json`;
- push or upload anything.

Nothing in DayThread sends data off the machine. The server listens on 127.0.0.1 only.

The coordinator steps (approve, revise, execute) are meant to be done by a person in the browser;
[packet/artifact.md](packet/artifact.md) lists every click and its expected result. The results,
the evidence and the honest limits are summarised under "Data, evaluation and what the numbers
mean", below.

## Purpose: what it is

DayThread is an agentic check-in workflow for a fictional home-care client. It works in four stages:

1. **Record.** A bounded loop records each turn of a check-in exactly as written and verifies the
   raw record by SHA-256.
2. **Check.** It checks every client sentence independently. A small fine-tuned classifier scores
   each sentence. Deterministic rules can only *suppress* a flag (a denial, another person, distant
   past, a hypothetical, a near miss). They never create one.
3. **Gate.** A flagged sentence becomes a review item. A coordinator sees a snapshot of the exact
   quote, its context, the checks and the proposed action, and then approves, refuses or defers.
   The decision is bound to the snapshot the page displayed.
4. **Execute.** A separate executor writes a *local simulated receipt* only for an approved,
   current, unexpired proposal. Nothing is ever delivered.

It is **not** a clinical tool, a monitoring product or a messaging system. It has never seen real
care data. The [brief](packet/brief.md) says what would make it inappropriate.

Where each agentic part lives:

| Part | Where |
|---|---|
| Loop with exits and budgets (20 turns, 40 tool calls) | `DayThread.run_session` in [daythread/api.py](daythread/api.py). A fixed pipeline: `record_turn` for each turn, then `verify_raw`, then `run_checks`. Its only runtime decision is one retry after a transient checker failure. It does not choose tools, has no runtime tool allowlist and does no memory lookup |
| Permissions enforced in code | the executor's action policy in [daythread/policy.py](daythread/policy.py): one action type, one internal target, an exact payload for the same client, checked at revision and at execution. Raw turns are append-only (edits raise `PermissionDenied`). The gate is enforced in `decide` and `execute`. See the [action-surface map](packet/action-surface-map.md) |
| Outside the loop | the Controlled Failure Lab, `POST /api/sessions/{id}/checks` and the held-out workflow call `run_checks` directly, outside the loop's budgets |
| State | SQLite with append-only triggers ([daythread/store.py](daythread/store.py)) |
| Stop condition | budget or completion, recorded in the trace, never "the model said so" |
| Human gate | the review queue: snapshot request, digest, decision ([packet/gates.md](packet/gates.md)) |

Design, contract and evidence:
- **The packet:** the ten Chapter 15 documents in [packet/](packet/brief.md), starting with
  [evidence](packet/evidence.md) and [artifact](packet/artifact.md);
- **The contract:** [ARCHITECTURE.md](ARCHITECTURE.md) and [daythread/INTERFACE.md](daythread/INTERFACE.md) (v0.5.1);
- **The record:** [VERIFICATION.md](VERIFICATION.md), [FRICTIONAL.md](FRICTIONAL.md),
  [CONTRIBUTIONS.md](CONTRIBUTIONS.md), [PREDICTIONS.md](PREDICTIONS.md) and [SOURCES.md](SOURCES.md).

Earlier work: the [October pitch and replay](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/README.md) and the
[November plan film](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film-2/README.md). The project changed since October in two
ways. The checker is now a fine-tuned DistilRoBERTa model, not a Claude prompt. The dashboard is
React. FRICTIONAL.md records both changes.

## Language and toolchain

- **Python 3.12:** backend, model and tests. Pinned in [requirements.txt](requirements.txt):
  - PyTorch 2.15.0, Transformers 5.27.1;
  - FastAPI 0.128.0, Uvicorn 0.40.0.
- **Dashboard:** React 19 and TypeScript, built with Vite.
  - The built files are committed in `web/dist/`, so **Node is not needed to run it**.
  - Node 22 is needed only to rebuild it.
- **Tested on:** macOS on Apple Silicon only: Aditya's M3 Pro, and the stranger run on an M4 Pro
  with macOS 26.6.2. Training used MPS; inference and evaluation use the CPU. Linux and Windows
  have not been tried.
- **Base model:** `distilbert/distilroberta-base` at revision `fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b`
  (Apache-2.0). See "When Hugging Face downloads are needed" for when it is downloaded.

## Prerequisites

- **Python 3.12.** The requirements are pinned and tested with 3.12 only. Check with
  `python3.12 --version` or `uv python list`. If you have neither:
  - with Homebrew: `brew install uv`, then `uv python install 3.12` (uv then manages 3.12 for this
    project); or `brew install python@3.12`, which provides `python3.12`;
  - without Homebrew: the Python 3.12 installer from python.org, or uv's own installer.
  - A plain `python3` that is 3.13 or 3.14 is **not** used. `start.sh` looks for `uv` first, then
    `python3.12`, and stops with this advice if it finds neither.
- **Git**, to clone; `shasum` (built into macOS), to check the archive.
- **Not needed:** Node (the dashboard is prebuilt in `web/dist/`), a GPU, an API key.

## Resources

Measured on the development machine on 2026-12-19 (`du`, binary units):
- `.venv`: 809 MiB (about 0.8 GiB);
- installed checker in `models/daythread-checker/`: 317 MiB;
- the downloaded archive: 332,062,720 bytes (316.7 MiB), which can be deleted after installing;
- this folder in Git: about 11 MB.

**Not measured:** download size and install time on a clean machine. The stranger run took about
30 s from clone to installed, but that machine already had Python 3.12 and PyTorch in uv's cache
([STRANGER-RUN.md](STRANGER-RUN.md)). On an empty cache, expect several minutes, mostly for
PyTorch. The base model (about 320 MB) is downloaded only for retraining.

## Install and run

Do these in order: environment, then model, then tests, then the server. A dashboard started
before the model is installed shows a red banner; install the model and press **Reload checker**
on the Overview page.

```bash
cd fall-2026/aditya-r/final-project

# 1. Environment (skip if .venv already exists; delete .venv to rebuild it)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
# or: python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt

# 2. Model: see "The trained model" below (option A: install the archive)

# 3. Tests: see "Tests" below

# 4. Server
./start.sh      # http://127.0.0.1:8765
```

`start.sh` can also do step 1 itself: it creates `.venv` if it is missing, using uv or `python3.12`.
If `.venv` already exists it says so and reuses it; it does not repair a broken one. It also warns
when no checker is installed.

## The trained model (not in Git)

Model weights are not committed. [.gitignore](.gitignore) excludes `models/`. Without a model the
application still runs, but every check stays `incomplete`: sentences are kept as `needs_review`
and no action is proposed. There are two ways to get the checker.

**A. Install the packaged weights** (recommended). Get
`daythread-checker-20261218T193357Z.tar` (332,062,720 bytes) from the Drive folder in the quick
start. Pass its path; it does not need to be in this folder.

```bash
ARCHIVE="$HOME/Downloads/daythread-checker-20261218T193357Z.tar"
shasum -a 256 "$ARCHIVE"
# expect e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py install "$ARCHIVE" --sha256 e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py verify      # every file against eval/FREEZE.json
```

The archive contains weights fine-tuned from `distilbert/distilroberta-base` (Apache-2.0); the notice
is in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md). The installer extracts only the five expected files. It refuses anything else, and it checks each
file against the SHA-256 recorded in [eval/FREEZE.json](eval/FREEZE.json) before the held-out
evaluation. Option A downloads nothing: the archive holds the complete checker, tokenizer
included. The stranger run confirmed that nothing came from Hugging Face.

**B. Retrain it yourself:**

```bash
.venv/bin/python -B -m train.finetune --max-dev-fpr 0.15   # writes models/daythread-checker/ and runs/training/<id>/
```

- **What to expect:** the recorded run took 39 s on MPS. CPU is slower and was not timed.
- **Retrained weights are a different model:** MPS kernels can differ in the last decimal places,
  so a retrained model will not match the frozen hashes. The reported results belong to the
  recorded run [runs/training/20261218T193357Z/](runs/training/20261218T193357Z/run.json)
  (epoch 2, threshold 0.05, development FPR cap 0.15).

### When Hugging Face downloads are needed

The base model `distilbert/distilroberta-base` (about 320 MB) is downloaded from Hugging Face on
first use, and only by commands that load it through `train.common.load_base`:
- retraining (option B);
- `eval.score`, for the untrained baseline;
- `eval.final dry-run`, which also needs the private practice set and so stops before scoring.

The dashboard, the four test suites and option A never load it. They use
`models/daythread-checker/` only.

### Git bundle and snapshot commit

The stranger-run tester was given `DayThread-d5ebf11c.bundle` instead of a GitHub link.
- Cloning it gives commit `abcb45e1067aafb7908ec21d5b0b088c5e504777`, a standalone snapshot whose
  message names its source: "Standalone test snapshot of DayThread at
  d5ebf11cab767e04dd1e58c339f062d802c06925 (project files only)".
- So `d5ebf11c` (in the bundle's name) is the source commit on branch `aditya-r/final-project`, and
  `abcb45e1` is the snapshot made from it. Report both.
- The snapshot is not in this repository's history, so its hash will not appear in `git log` here.

**Checked on 2026-12-20:** the bundle downloaded from the public Drive folder clones to `abcb45e1`,
and its `fall-2026/aditya-r/final-project` tree hash equals `d5ebf11c`'s (`29f6690d…`), so the
stranger run tested exactly `d5ebf11c`'s project files (VERIFICATION V-19). To repeat the check,
compare the tree hashes from a clone of the bundle and a clone of this repository (empty output
means equal):

```bash
diff <(git -C <bundle-clone> rev-parse HEAD:fall-2026/aditya-r/final-project) \
     <(git -C <repo-clone> rev-parse d5ebf11c:fall-2026/aditya-r/final-project)
```

The README changes made after the stranger run come after `d5ebf11c`. Graders should use the
commit named in Canvas, not the bundle.

## Usage

```bash
./start.sh                       # http://127.0.0.1:8765 (loopback only); Ctrl-C to stop
DAYTHREAD_PORT=8790 ./start.sh   # another port
DAYTHREAD_DB=/tmp/demo.sqlite ./start.sh   # a separate database (default var/daythread.sqlite)
```

The dashboard has nine views:
- Overview;
- Check-in simulator;
- AI analysis;
- Agent execution;
- Review queue;
- Model evaluation;
- Controlled Failure Lab;
- Audit trail;
- Training and experiments.

Every control calls the real backend. The sun/moon button at the top right switches between light
and dark themes. It follows the operating system on the first visit and remembers your choice after
that.

**Quick tour.**
1. In the Check-in simulator, load *Three cases in one check-in* and press *Run check-in*.
2. Open *AI analysis* to see every sentence's score, the rules that fired and its final status.
3. Open *Review queue*, press *Request snapshot*, type a reviewer label, then approve.
4. Press *Execute current proposal*. A local simulated receipt is written.
5. In the *Controlled Failure Lab*, press *Run the forced omission* and follow
   [packet/artifact.md](packet/artifact.md) for the reviewed recovery.

## Tests

```bash
.venv/bin/python -B -m unittest discover -s tests/acceptance -t .   # Aditya's acceptance tests (the gate)
.venv/bin/python -B -m unittest discover -s tests/claude -t .       # Claude's AI-authored reference suite
.venv/bin/python -B -m unittest discover -s tests/unit -t .
.venv/bin/python -B -m unittest discover -s tests/server -t .
python3 web/scripts/check_contrast.py                               # WCAG contrast of the theme tokens
```

- **Results on 2026-12-20 with the trained model:** acceptance 19/19, reference 67/67, unit 28/28,
  server 8/8, 0 skipped. Details are in [VERIFICATION.md](VERIFICATION.md) (V-18).
- **Supplementary, after R2:** `tests/supplementary/` (3 tests, Claude-authored) pins the PM-5 and
  PM-6 checks; run it with `.venv/bin/python -B -m unittest discover -s tests/supplementary -t .`.
- **Without a model:** the six model-dependent tests are skipped, never faked.

## Data, evaluation and what the numbers mean

All data is synthetic. Templates generate the training and development data:
- train: 1,280 rows;
- development: 320 rows;
- five known challenge sentences.

The sealed 40-row held-out set was generated separately by an isolated Claude session, and Aditya
reviewed every label. It is not in this folder; only its results are.

**Regenerating development data and scores overwrites committed, frozen files.** `data/*.jsonl`
are hashed in `eval/FREEZE.json`, and `runs/eval/` holds committed evidence. Run these only in a
scratch copy, or check that `git diff` is empty afterwards:

```bash
.venv/bin/python -B -m data.generate && .venv/bin/python -B -m data.check_leakage && .venv/bin/python -B -m data.report
.venv/bin/python -B -m eval.score --split dev && .venv/bin/python -B -m eval.score --split challenges   # downloads the base model
.venv/bin/python -B -m eval.diagnose_shortcuts      # development-only shortcut probes
.venv/bin/python -B -m eval.final dry-run           # stops in any clone: it needs the private practice set (not in Git)
```

### Deliberate failure cases (CH-1 to CH-5)

Five challenge sentences were written to make the checkers fail. They are in
[data/challenges.jsonl](data/challenges.jsonl) and are excluded from training. Each has its
model-only result, from `runs/eval/challenges/*.json`, and its workflow result. The workflow result
is the frozen rules applied to the recorded fine-tuned score, in V-18. Label 1 means a true
concern.

| Case | Sentence | Label | Keyword | Untrained (0.5) | Fine-tuned alone (0.05) | Workflow (model plus rules) |
|---|---|---|---|---|---|---|
| CH-1 unfamiliar wording | "I took a spill on the front path this morning." | 1 | missed | flagged, 0.534 | **correct**, 0.9997 | concern (`fall`) |
| CH-2 unfamiliar wording | "My legs gave out on the way to the bathroom last night." | 1 | missed | flagged, 0.534 | **correct**, 0.9998 | concern (`fall`) |
| CH-3 negation | "I didn't fall when I went out this morning." | 0 | false alert | false alert | **false alert**, 0.9997 | no concern: the negation rule corrected it |
| CH-4 other person | "My neighbour fell on the ice yesterday." | 0 | false alert | false alert | **correct**, 0.0004 | no concern (`other_person` also fired) |
| CH-5 near match | "I fell asleep in my chair after lunch." | 0 | false alert | false alert | **false alert**, 0.9998 | no concern: the `other_sense` rule corrected it |

The model alone got 3 of 5 right; the workflow got 5 of 5. Two of those five were rescued by rules,
and the rules were written with these sentences in view, so the workflow's 5 of 5 is not
independent evidence.

**Held-out results (single run, 2026-12-18, 20 positives / 20 negatives):**

| Method | TP | FP | TN | FN | Recall | FPR | F2 |
|---|---:|---:|---:|---:|---|---|---|
| Keyword baseline (frozen) | 10 | 8 | 12 | 10 | 10/20 | 8/20 | 50/98 = 0.510 |
| Untrained model (0.5) | 20 | 20 | 0 | 0 | 20/20 | 20/20 | 100/120 = 0.833 |
| **Fine-tuned model alone (0.05)** | 18 | 3 | 17 | 2 | 18/20 | 3/20 | 90/101 = 0.891 |
| Workflow: model plus rules | 16 | 2 | 18 | 4 | 16/20 | 2/20 | 80/98 = 0.816 |

How to read these numbers:
- **D4 (model alone, before rules): pass.** All three conditions held. The FPR condition held with
  no margin: one more false alarm would have failed.
- **D6 (workflow): fail.** 16 positives reached review, attributed and source-linked; 17 were
  required. The other D6 checks passed: 2 negatives reached review (3 allowed), there were no
  silent skips or operational failures, every negative stayed inspectable, the acceptance suite
  passed, and no receipts were written.
- **Why the workflow lost two positives.** The model flagged them at 0.9998, but their indirect
  fall wording contains no concern vocabulary. The router therefore left them `needs_review`, by a
  design choice Claude made (INTERFACE.md §10), and no review item reached the coordinator. No rule
  suppressed a true concern. The rules removed one of the model's three false alarms.
- **Limits:**
  - **Same model family.** Claude wrote both the held-out sentences and the training data, so the
    result may be optimistic for wording real people use.
  - **Small sample.** One row moves recall or FPR by 5 points.
  - **Shortcut learning.** Development probes found evidence consistent with it. The held-out set
    contains too few of the suspect phrases to test it.

Development results (320 rows, used to choose the threshold, so optimistic): fine-tuned TP 159,
FP 24, TN 136, FN 1, F2 0.966. Keyword F2 0.601; untrained F2 0.833. All numbers are in the
Model evaluation view and [packet/evidence.md](packet/evidence.md).

## What ran and what did not

- **Ran:**
  - all four test suites with the trained model (2026-12-18, rerun 2026-12-19 and 2026-12-20);
  - supplementary PM-5 and PM-6 checks on synthetic fixtures, after R2 (2026-12-20,
    [results](runs/supplementary/pm5-pm6-20261220/results.json));
  - development and challenge scoring;
  - shortcut diagnostics;
  - a browser walkthrough of all nine views in both themes;
  - Aditya's controlled-failure demonstration (2026-12-18);
  - the frozen final pipeline, first on development data and then once on the held-out set
    (2026-12-18);
  - an install and test run from a fresh clone on this machine ([VERIFICATION.md](VERIFICATION.md)
    V-13);
  - a stranger run on a second Mac on 2026-12-19: install and 122 tests by Claude Code, the
    controlled failure and recovery by the tester ([STRANGER-RUN.md](STRANGER-RUN.md)).
  - Aditya's narrated demo recording on a fresh scratch database (2026-12-20; "Demo recording" above).
- **Not built:**
  - Day 2 retrieval of an exact Day 1 observation without the client repeating it. This was
    Aditya's own success criterion (brief, worksheet B2). There is no code, test or
    demonstration for it, and the criterion is **unmet**;
  - a loop that decides which tool to call, or that looks up memory. The loop is a fixed pipeline.
- **Not run:**
  - an install by a person following the README by hand on a clean machine with empty caches;
  - any run on Linux or Windows;
  - Safari, Firefox or a screen reader;
  - any real data or real delivery.

## Stack note: the course validator

The final-project brief says the system can be "built in any programming language". The course
contributor guide (`AGENTS.md`) and its validator (`scripts/validate_course.py`) expect Python-only
course content. The validator therefore lists each `.ts`, `.tsx` and `.js` file in `web/` as a
"Non-Python implementation". That is 32 tracked files (checked 2026-12-18, rechecked 2026-12-20); nothing else in this
folder is flagged. The validator also fails elsewhere in the repository, on other folders, and it
exits 1.

Aditya chose the React dashboard on 2026-12-17 and kept it on 2026-12-18. The discrepancy is
written up in [docs/validator-conflict.md](docs/validator-conflict.md). So is a Python-only fallback
that would remove these findings without touching the validator. The validator was not edited or
bypassed.

## Style

The Python code aims at PEP 8 with a 120-character line limit. It is not fully compliant. On
2026-12-18, `pycodestyle --max-line-length=120` reported 63 findings over 63 tracked files: 43
long lines, 10 ambiguous single-letter names, and 10 others. `pyflakes` reported 2 unused imports.
One is in the frozen `eval/final.py`, left unchanged so that its frozen hash holds. The other is in
Aditya's acceptance tests.

## License and sources

- **License:** MIT for this folder's original source code: the Python files (Aditya's decision,
  2026-12-16) and, since 2026-12-20, the original React and TypeScript dashboard code (Aditya's
  decision, "to the extent I have the rights to license it"). Claude assisted in writing both.
  [LICENSE](LICENSE) states the exact scope and its exclusions.
- **Not covered by that grant:** documentation, data, saved results, model weights, course
  materials and the earlier film folders, and third-party code, which keeps its own license.
- **Third-party code and assets copied here** (the bundled dashboard dependencies, the shadcn/ui
  components, the Geist font, and the base model inside the Drive archive) keep their own
  licenses: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
- **Sources and contributions:** [SOURCES.md](SOURCES.md) lists what was used, what Aditya wrote,
  what Claude contributed and the third-party licenses.

## AI use

- **Who built it:** Claude Opus 5.5 (`claude-opus-5-5`) in Claude Code wrote most of the code, the
  data generator, the reference tests, the evaluation pipeline and the dashboard, under Aditya's
  decisions.
- **Aditya's parts:**
  - the contract decisions and labelling rules;
  - the pass marks and the predictions;
  - the acceptance tests;
  - the data review;
  - the held-out label review;
  - the training run and the controlled-failure demonstration, by his account. The records show
    the operating-system user and the typed reviewer label; they cannot show who acted.
- **The record:** who did what, and what was accepted, changed or rejected, is in
  [CONTRIBUTIONS.md](CONTRIBUTIONS.md) and [SOURCES.md](SOURCES.md).
