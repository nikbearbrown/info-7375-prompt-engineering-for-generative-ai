# DayThread — final project (INFO 7375, Fall 2026, Aditya Raj)

**Status (2026-12-19):**
- **Built and tested:** the application, the dashboard and the fine-tuned checker (run
  `20261218T193357Z`). All four test suites pass with the trained model.
- **Single held-out evaluation, run once on 2026-12-18:**
  - The model alone **passed** Aditya's D4 mark: F2 0.891 against the keyword baseline's 0.510,
    recall 18/20 and FPR 3/20. The FPR is exactly at the limit.
  - The full workflow **failed** one D6 criterion: 16 of 20 positives reached review, where 17 were
    required ([results](eval/results/final/REPORT.md)).
- **Controlled failure:** demonstrated by Aditya in the dashboard and recorded from the database
  ([evidence](runs/demo/controlled-failure-20261218/EVIDENCE.md)).
- **Still to come:** the stranger run, the recording, Aditya's sign-off and his ship / narrow /
  defer / stop decision.

Everything here is local and synthetic. Nothing is sent anywhere.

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
| Loop with exits and budgets (20 turns, 40 tool calls) | `DayThread.run_session` in [daythread/api.py](daythread/api.py) |
| Tools and the permission policy enforced in code | [daythread/policy.py](daythread/policy.py), the [action-surface map](packet/action-surface-map.md) |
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
- **Tested on:** macOS on Apple Silicon (M3 Pro). Training used MPS; inference and evaluation use
  the CPU.
- **Base model:** `distilbert/distilroberta-base` at revision `fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b`
  (Apache-2.0). Hugging Face downloads it once, about 330 MB.

## Install

From a clone of the course repository:

```bash
cd fall-2026/aditya-r/final-project
./start.sh      # creates .venv (uv if installed, else python3.12 -m venv), installs requirements, starts the server
```

To install without starting:

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
# or: python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
```

## The trained model (not in Git)

Model weights are not committed. [.gitignore](.gitignore) excludes `models/`. Without a model the
application still runs, but every check stays `incomplete`: sentences are kept as `needs_review`
and no action is proposed. There are two ways to get the checker.

**A. Install the packaged weights**, if you were given the archive
`daythread-checker-20261218T193357Z.tar` (332,062,720 bytes):

```bash
shasum -a 256 daythread-checker-20261218T193357Z.tar
# expect e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py install daythread-checker-20261218T193357Z.tar \
    --sha256 e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py verify      # every file against eval/FREEZE.json
```

The installer extracts only the five expected files. It refuses anything else, and it checks each
file against the SHA-256 recorded in [eval/FREEZE.json](eval/FREEZE.json) before the held-out
evaluation.

**B. Retrain it yourself:**

```bash
.venv/bin/python -B -m train.finetune --max-dev-fpr 0.15   # writes models/daythread-checker/ and runs/training/<id>/
```

- **What to expect:** the recorded run took 39 s on MPS. CPU is slower and was not timed.
- **Retrained weights are a different model:** MPS kernels can differ in the last decimal places,
  so a retrained model will not match the frozen hashes. The reported results belong to the
  recorded run [runs/training/20261218T193357Z/](runs/training/20261218T193357Z/run.json)
  (epoch 2, threshold 0.05, development FPR cap 0.15).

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

- **Results on 2026-12-19 with the trained model:** acceptance 19/19, reference 67/67, unit 28/28,
  server 8/8, 0 skipped. Details are in [VERIFICATION.md](VERIFICATION.md).
- **Without a model:** the six model-dependent tests are skipped, never faked.

## Data, evaluation and what the numbers mean

All data is synthetic. Templates generate the training and development data:
- train: 1,280 rows;
- development: 320 rows;
- five known challenge sentences.

The sealed 40-row held-out set was generated separately by an isolated Claude session, and Aditya
reviewed every label. It is not in this folder; only its results are. Development data are
reproduced deterministically by:

```bash
.venv/bin/python -B -m data.generate && .venv/bin/python -B -m data.check_leakage && .venv/bin/python -B -m data.report
.venv/bin/python -B -m eval.score --split dev && .venv/bin/python -B -m eval.score --split challenges
.venv/bin/python -B -m eval.diagnose_shortcuts      # development-only shortcut probes
.venv/bin/python -B -m eval.final dry-run           # the frozen final pipeline, on development data only
```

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
  - all four test suites with the trained model (2026-12-19);
  - development and challenge scoring;
  - shortcut diagnostics;
  - a browser walkthrough of all nine views in both themes;
  - Aditya's controlled-failure demonstration (2026-12-18);
  - the frozen final pipeline, first on development data and then once on the held-out set
    (2026-12-18);
  - an install and test run from a fresh clone on this machine ([VERIFICATION.md](VERIFICATION.md)
    V-13).
- **Not run:**
  - a stranger run on a clean machine ([STRANGER-RUN.md](STRANGER-RUN.md) is a template until it
    happens);
  - any run on Linux or Windows;
  - Safari, Firefox or a screen reader;
  - any real data or real delivery.

## Stack note: the course validator

The final-project brief says the system can be "built in any programming language". The course
contributor guide (`AGENTS.md`) and its validator (`scripts/validate_course.py`) expect Python-only
course content. The validator therefore lists each `.ts`, `.tsx` and `.js` file in `web/` as a
"Non-Python implementation". That is 32 tracked files (checked 2026-12-19); nothing else in this
folder is flagged. The validator also fails elsewhere in the repository, on other folders, and it
exits 1.

Aditya chose the React dashboard on 2026-12-17 and kept it on 2026-12-18. The discrepancy is
written up in [docs/validator-conflict.md](docs/validator-conflict.md). So is a Python-only fallback
that would remove these findings without touching the validator. The validator was not edited or
bypassed.

## Style

The Python code aims at PEP 8 with a 120-character line limit. It is not fully compliant. On
2026-12-19, `pycodestyle --max-line-length=120` reported 63 findings over 63 tracked files: 43
long lines, 10 ambiguous single-letter names, and 10 others. `pyflakes` reported 2 unused imports.
One is in the frozen `eval/final.py`, left unchanged so that its frozen hash holds. The other is in
Aditya's acceptance tests.

## License and sources

- **License:** MIT for Aditya's original code only; see [LICENSE](LICENSE).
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
