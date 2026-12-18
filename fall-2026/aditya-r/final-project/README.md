# DayThread — final project (INFO 7375, Fall 2026, Aditya Raj)

**Status (2026-12-18):**
- Built and tested: the application, the dashboard and the fine-tuned checker (run
  `20261218T193357Z`).
- Not done yet: the single held-out evaluation has not run, and the controlled-failure
  demonstration, the stranger run and the recording are still to come.

Everything here is local and synthetic. Nothing is sent anywhere.

## Purpose: what it is

DayThread is an agentic check-in workflow for a fictional home-care client. It works in four stages:

1. **Record.** A bounded loop records each turn of a check-in exactly as written and verifies the
   raw record by SHA-256.
2. **Check.** It checks every client sentence independently. A small fine-tuned classifier scores
   each sentence. Deterministic rules can only *suppress* a flag (a denial, another person, distant
   past, a hypothetical, a near miss); they never create one.
3. **Gate.** A flagged sentence becomes a review item. A coordinator sees a snapshot of the exact
   quote, its context, the checks and the proposed action, and then approves, refuses or defers.
   The decision is bound to the snapshot the page displayed.
4. **Execute.** A separate executor writes a *local simulated receipt* only for an approved,
   current, unexpired proposal. Nothing is ever delivered.

Where each agentic part lives:

| Part | Where |
|---|---|
| Loop with exits and budgets (20 turns, 40 tool calls) | `DayThread.run_session` in [daythread/api.py](daythread/api.py) |
| Tools and the permission policy enforced in code | [daythread/policy.py](daythread/policy.py), the [action-surface map](packet/action-surface-map.md) |
| State | SQLite with append-only triggers ([daythread/store.py](daythread/store.py)) |
| Stop condition | budget or completion, recorded in the trace, never "the model said so" |
| Human gate | the review queue: snapshot request, digest, decision ([packet/gates.md](packet/gates.md)) |

Design, contract and evidence:
- [ARCHITECTURE.md](ARCHITECTURE.md) and [daythread/INTERFACE.md](daythread/INTERFACE.md) (v0.5.1);
- the packet in [packet/](packet/brief.md);
- [VERIFICATION.md](VERIFICATION.md), [FRICTIONAL.md](FRICTIONAL.md) and
  [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

Earlier work: the [October pitch and replay](../final-project-film/README.md) and the
[November plan film](../final-project-film-2/README.md). The project changed since October. The
checker is now a fine-tuned DistilRoBERTa model, not a Claude prompt, and the dashboard is React.
FRICTIONAL.md records both changes.

## Language and toolchain

- **Python 3.12:** backend, model and tests. Pinned in [requirements.txt](requirements.txt):
  - PyTorch 2.15.0, Transformers 5.27.1;
  - FastAPI 0.128.0, Uvicorn 0.40.0.
- **Dashboard:** React 19 and TypeScript, built with Vite.
  - The built files are committed in `web/dist/`, so **Node is not needed to run it**.
  - Node 22 is needed only to rebuild it.
- **Tested on:** macOS on Apple Silicon (M3 Pro). Training used MPS; inference uses the CPU.
- **Base model:** `distilbert/distilroberta-base` at revision `fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b`
  (Apache-2.0). Hugging Face downloads it once, about 330 MB.

## Install

```bash
git clone <this repository> && cd fall-2026/aditya-r/final-project
./start.sh      # creates .venv (uv if installed, else python3.12 -m venv), installs requirements, starts the server
```

To install without starting:

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
# or: python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
```

## The trained model (not in Git)

Model weights are not committed. [.gitignore](.gitignore) excludes `models/`. A fresh clone runs,
but every check stays `incomplete` until a model exists: sentences are kept as `needs_review` and no
action is proposed. To reproduce the checker:

```bash
.venv/bin/python -B -m train.finetune --max-dev-fpr 0.15   # writes models/daythread-checker/ and runs/training/<id>/
```

- **What to expect:** the recorded run took 39 s on MPS. CPU is slower and was not timed.
- **Determinism:** CPU runs with the same seed are reproducible. MPS kernels can differ in the
  last decimal places.
- **Which numbers are official:** the reported results belong to the recorded run
  [runs/training/20261218T193357Z/](runs/training/20261218T193357Z/run.json). That run selected
  epoch 2 at threshold 0.05 under a development FPR cap of 0.15.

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

## Tests

```bash
.venv/bin/python -B -m unittest discover -s tests/acceptance -t .   # Aditya's acceptance tests (the gate)
.venv/bin/python -B -m unittest discover -s tests/claude -t .       # Claude's AI-authored reference suite
.venv/bin/python -B -m unittest discover -s tests/unit -t .
.venv/bin/python -B -m unittest discover -s tests/server -t .
python3 web/scripts/check_contrast.py                               # WCAG contrast of the theme tokens
```

- **Results on 2026-12-18 with the trained model:** acceptance 19/19, reference 67/67, unit 28/28,
  server 7/7. Details are in [VERIFICATION.md](VERIFICATION.md) V-09.
- **Without a model:** the six model-dependent tests are skipped, never faked.

## Data, evaluation and what the numbers mean

All data is synthetic and template-generated:
- train: 1,280 rows;
- development: 320 rows;
- five known challenge sentences.

It is reproduced deterministically by:

```bash
.venv/bin/python -B -m data.generate && .venv/bin/python -B -m data.check_leakage && .venv/bin/python -B -m data.report
.venv/bin/python -B -m eval.score --split dev && .venv/bin/python -B -m eval.score --split challenges
.venv/bin/python -B -m eval.diagnose_shortcuts      # development-only shortcut probes
```

Development results (320 rows, 160 positive):

| Method | TP | FP | TN | FN | Recall | FPR | F2 |
|---|---:|---:|---:|---:|---|---|---|
| Keyword baseline (frozen) | 100 | 92 | 68 | 60 | 62.5% | 57.5% | 0.601 |
| Untrained model (threshold 0.5) | 160 | 160 | 0 | 0 | 100% | 100% | 0.833 |
| Fine-tuned (threshold 0.05) | 159 | 24 | 136 | 1 | 99.4% | 15.0% | 0.966 |

How to read these numbers:
- **Selection used this same set:** the threshold was chosen on the development set, so these
  numbers are optimistic.
- **Where the false positives are:** all 24 are on negations and hard negatives: fall history,
  worry about falling, "no falls at all", and "the pill box is empty, so I've had my pills".
- **Shortcut learning:** development-only probes found evidence consistent with it. Appending "I
  had nothing else." to 96 correctly cleared negatives from other topics flagged 36 of them.
- **The pass mark (D4) is held out:** it is judged once, on a sealed 40-row set that is not in this
  folder. It requires F2 strictly above the keyword baseline, recall of at least 17/20 and at most
  3/20 false positives, before rule corrections. That run has not happened.

## What ran and what did not

- **Ran (2026-12-18):**
  - all four test suites with the trained model;
  - dev and challenge scoring;
  - shortcut diagnostics;
  - a browser walk-through of all nine views in both themes with the trained model, including the
    approve → revise → refused-old-approval → re-approve → execute flow.
- **Not run yet:**
  - the held-out evaluation;
  - Aditya's own controlled-failure demonstration;
  - a stranger run on a clean machine;
  - a run on Linux or Windows.

## Stack note: the course validator

The final-project brief says the system can be "built in any programming language". The course
contributor guide (`AGENTS.md`) and its validator (`scripts/validate_course.py`) expect Python-only
course content, so the validator lists each `.ts`, `.tsx` and `.js` file in `web/` as a
"Non-Python implementation". That is 32 tracked files (2026-12-18), and nothing else in this folder is flagged.
The validator also fails elsewhere in the repository, on other folders.

Aditya chose the React dashboard (2026-12-17) and kept it (2026-12-18). The discrepancy, and a
Python-only fallback that would remove these findings without touching the validator, are written
up in [docs/validator-conflict.md](docs/validator-conflict.md).

## License and sources

- **License:** MIT for Aditya's original code only; see [LICENSE](LICENSE).
- **Third-party front-end packages:** [web/package.json](web/package.json) (MIT, ISC, Apache-2.0;
  the Geist font is OFL-1.1).
- **Python dependencies:** [requirements.txt](requirements.txt).

## AI use

- **Who built it:** Claude Opus 5.5 (`claude-opus-5-5`) in Claude Code wrote most of the code, the
  data generator, the reference tests and the dashboard, under Aditya's decisions.
- **Aditya's parts:**
  - the contract decisions and labelling rules;
  - the pass mark and the predictions;
  - the acceptance tests;
  - the data review;
  - the training run, by his account (the run record shows only the operating-system user and
    whether a terminal was attached).
- **The record:** who did what, and what was accepted, changed or rejected, is in
  [CONTRIBUTIONS.md](CONTRIBUTIONS.md).
