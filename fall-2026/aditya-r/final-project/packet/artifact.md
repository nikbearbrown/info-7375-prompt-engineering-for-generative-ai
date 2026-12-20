# 8. Artifact

Status: drafted by Claude (Opus 5.5) on 2026-12-18. The working system is this folder, at the commit
named in the Canvas submission. This page is the exact way to run it, with what you should see at
each step. It was checked from a fresh clone on 2026-12-18 ([VERIFICATION](../VERIFICATION.md)
V-13). Links: [brief](brief.md) · [evidence](evidence.md) · [gates](gates.md) ·
[action-surface map](action-surface-map.md) · [audit note](audit-note.md).

## What the artifact is

| Part | Path | Notes |
|---|---|---|
| Application core (record, check, gate, execute, loop) | [daythread/](../daythread/INTERFACE.md) | Python 3.12, SQLite, interface v0.5.1 |
| Checker | `models/daythread-checker/` (not in Git) | fine-tuned DistilRoBERTa, run `20261218T193357Z`, threshold 0.05 |
| Local API and dashboard | [server/](../server/app.py), `web/dist/` (built) | FastAPI on 127.0.0.1; React build committed |
| Evaluation | [eval/](../eval/final.py) | frozen final pipeline, baselines, seal tool |
| Evidence | [eval/results/final/](../eval/results/final/REPORT.md), [runs/](../runs/demo/controlled-failure-20261218/EVIDENCE.md) | ids and scores only; held-out text stays private |

## Prerequisites

- macOS or Linux with Python 3.12 (how to get it: README, "Prerequisites"). Tested only on macOS on
  Apple Silicon: the development M3 Pro and the stranger run's M4 Pro.
- About 1.5 GB of disk: the virtual environment (809 MiB), the installed checker (317 MiB) and the
  downloaded archive (332,062,720 bytes = 316.7 MiB, deletable after install). Measured on the
  development machine.
- Network access once, to install the packages. The base model (about 320 MB) is downloaded only
  for retraining, `eval.score` or `eval.final dry-run` (which also stops without the private practice
  set). The packaged checker and the tests do not need it.
- Optional: `uv`. Node is not needed.

## Run it

```bash
cd fall-2026/aditya-r/final-project
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
#   (without uv: python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt)

# the checker: install the packaged weights (see README; pass the archive's path, e.g. in ~/Downloads) ...
ARCHIVE="$HOME/Downloads/daythread-checker-20261218T193357Z.tar"
.venv/bin/python -B scripts/model_package.py install "$ARCHIVE" \
    --sha256 e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
#   ... or retrain (a different model; the reported results belong to the recorded run):
#   .venv/bin/python -B -m train.finetune --max-dev-fpr 0.15

.venv/bin/python -B -m unittest discover -s tests/acceptance -t .   # expect: Ran 19 tests ... OK
./start.sh                                                          # expect: DayThread: http://127.0.0.1:8765
```

Open http://127.0.0.1:8765. The Overview banner should read "Fine-tuned checker loaded", with
revision `…daythread-ft-20261218T193357Z` and threshold 0.05. Without a model it shows a red banner
instead, and every check stays incomplete. That is the intended failure behaviour.

## The controlled failure and the reviewed recovery

What this demonstrates, and what it does not (added 2026-12-20, R2-08): the damaged summary is a
fixed, constructed string. The raw-record check is independent of that summary's text, but both
paths use the same fine-tuned model and the same rules, so a checker fault would not be caught by
this design. The audit note records the outcome against PM-1 ([audit-note](audit-note.md) 9.3a).

What you should see at each click, from the same steps that produced Aditya's recorded run
([EVIDENCE.md](../runs/demo/controlled-failure-20261218/EVIDENCE.md)). The stranger-run tester
followed these steps on 2026-12-19 and got the expected result at each one
([STRANGER-RUN.md](../STRANGER-RUN.md), phase B). Use a fresh database
(`DAYTHREAD_DB=/tmp/cf.sqlite ./start.sh`) so the ids start at 0001.

| Step | Where and what to click | Expected result |
|---|---|---|
| 1 | Controlled Failure Lab → **Run the forced omission** | Card 1: the full summary gives `fall`. Card 2: the damaged summary gives "no concern surfaced". Card 3: the raw sentence scores about 0.9998 against 0.05; the model flagged it, no rule fired, final `concern` |
| 2 | Card 3 → **Review ri-0001** → **Request snapshot** | the quote with its context, the checks, `prop-0001` with its exact payload, `expires_at`, the digest and `req-0001` |
| 3 | type a reviewer label → **Approve** | `dec-0001` bound to `req-0001` |
| 4 | **Revise the proposed action** → change **Due day** → **Submit revision** | `prop-0002`; `prop-0001` is superseded |
| 5 | **Execute old prop-0001** | refused: `superseded_proposal`; no receipt |
| 6 | **Request snapshot** → **Approve** → **Execute current proposal** | `req-0002`, `dec-0002`, then `rcpt-0001` (`simulated: true`, `delivered: false`) |
| 7 | **Execute current proposal** again | refused: `already_executed` |
| 8 | Audit trail | each step as an event, including the refusals |

## Failure behaviour and recovery

| Situation | What happens | What to do |
|---|---|---|
| No model | Red banner; sentences stay `needs_review`; no proposals | install or train the checker, then **Reload checker** on the Overview page |
| Wrong archive | `model_package.py install` refuses on a hash mismatch or an unexpected file | get the right archive and compare its SHA-256 with the README |
| Port in use | uvicorn fails to bind | `DAYTHREAD_PORT=8790 ./start.sh` |
| Start over | — | stop the server and delete `var/daythread.sqlite`, or use `DAYTHREAD_DB` |
| `eval.final run` a second time | refused: "an attempt already exists" | by design: the final evaluation runs once |

## What not to do

- Do not point DayThread at real people's words. It was built and evaluated only on synthetic
  sentences.
- Do not add a delivery target. The policy allows one internal, simulated target, and the brief
  forbids real outreach.
- Do not retrain and then quote the recorded results for the new model.

## Maintenance answers (Chapter 15 handoff)

- **Who owns it:** Aditya, as the fictional coordinator and the project owner.
- **What invalidates an approval:** a material revision or changed evidence. Approvals expire 24
  hours after a proposal is created ([gates](gates.md)).
- **What pauses the system:** a missing or failing checker (status `incomplete` or
  `check_failed`), and a raw-integrity failure.
- **Updating dependencies:** they are pinned in `requirements.txt`. Any upgrade or retraining is a
  new model and needs a new held-out set. This one is spent.
