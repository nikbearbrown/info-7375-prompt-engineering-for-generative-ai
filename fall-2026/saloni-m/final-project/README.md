# OPT Countdown v1.0: a read-only screening agent for students on F-1 OPT

Saloni M · INFO 7375 Prompt Engineering for Generative AI · Fall 2026 · **Final Project** · 2026-12-20

For a (fictional) student on OPT and a list of real Greenhouse job postings, the agent answers **apply**,
**network first**, **skip** or **blocked** for each posting, with dated evidence and a source label on
every value. A person approves, refuses or defers the report at a gate bound to the exact text they
saw. The agent **never** applies, emails, messages, logs in, or calls a model at run time.

> **Changed since the October pitch:** the language is now Python, not Node 20. The engine's scorer is
> replaced by explicit rules. The experience rule, the flip flag, the budgeted loop, the in-code policy,
> the hash-bound gate and the independent check are new. See [packet/brief.md](packet/brief.md#changed-since-the-october-pitch).

## Start here (a reviewer's five minutes)

| read | for |
|---|---|
| [CONTRACT.md](CONTRACT.md) | what it must do, written before the code (commit `a362a8ba` before `c61790cb`) |
| [packet/](packet/brief.md) | the ten documents: [brief](packet/brief.md) · [data-boundary](packet/data-boundary.md) · [action-surface-map](packet/action-surface-map.md) · [plan](packet/plan.md) · [gates](packet/gates.md) · [premortem](packet/premortem.md) · [evidence](packet/evidence.md) · [artifact](packet/artifact.md) · [audit-note](packet/audit-note.md) · [transfer-reflection](packet/transfer-reflection.md) |
| [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) | B6 predicted, triggered, caught, recovered |
| [SIGNOFF.md](SIGNOFF.md) | the three devices: the gate, the sign-off, the driver's seat |
| [STRANGER-RUN.md](STRANGER-RUN.md) · [DEMO.md](DEMO.md) | the clean-clone run · the recording |
| [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) | who wrote what · my log |

## Language and toolchain

- **Python 3.13** (tested with 3.13.5), **standard library only**. No `pip install`, no API key, no virtualenv.
- `git` (for the held-out freeze check and the prediction gates).
- Optional, used **only** by the audit reviewer `scripts/review_packet.py`: Claude Code CLI 2.0.20 (`claude -p`,
  model `claude-sonnet-5-5`, override with `CLAUDE_MODEL`). The agent itself never calls a model.
- Built on macOS 26 (Darwin 25.5), zsh. Built with Claude Code (desktop app, Claude Opus 5.5).

## Exact commands

From a fresh clone of the project's branch. The project is on the branch `saloni-m/final-project`. On 2026-12-20
it was not in `main`, so a clone without `--branch` does not contain this folder.

```bash
git clone --branch saloni-m/final-project https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/saloni-m/final-project
```

Offline (no network, under 5 seconds):

```bash
python3 -m unittest discover -s tests -t .
```

```bash
python3 -m optc.evaluate --set failures
```

```bash
python3 -m optc.loop --snapshot eval/evidence-snapshot-2026-12-20-v3.json --set dev --label dev
```

```bash
python3 -m optc.evaluate --set dev
```

```bash
python3 scripts/worked_example.py greenhouse:pathai:8696764002
```

```bash
python3 -m optc.packet_check
```

`optc.packet_check` checks the documents, not the agent. It exits 1 if a link is broken or a place is still
marked for my own writing (it lists them). That is not an evaluation FAIL, which only `optc.evaluate` reports.

The gate (a person). `<id>` is the proposal file the loop printed:

```bash
python3 -m optc.gate show out/proposals/<id>.json --by "Saloni M"
```

```bash
python3 -m optc.gate decide out/proposals/<id>.json --decision approve --by "Saloni M" --reviewed <first 12 chars of FINGERPRINT> --reason "<why>"
```

```bash
python3 -m optc.gate export out/approvals/<record>.json
```

Live (public GETs to `boards-api.greenhouse.io` and each posting's own page on the listed hosts, at most 100 per run):

```bash
python3 -m optc.loop --live --set all --label live
```

Held-out (runs **once**, and refuses unless `config/rules.json` is committed):

```bash
python3 -m optc.evaluate --set heldout
```

Controlled failure (refuses until my prediction is committed):

```bash
python3 scripts/controlled_failure.py trigger
```

```bash
python3 scripts/controlled_failure.py recover
```

Other: `touch config/PAUSED` pauses the agent (stop reason `paused`). `rm -rf out/` deletes every run record.
`python3 -m optc.check out/proposals/<id>.json` runs the independent check on its own.

**Exit codes:** `0` ok · `1` evaluation FAIL (`optc.evaluate`), or a broken link or open writing place (`optc.packet_check`) · `3` runway halt · `4` other designed stop · `5` check violations ·
`6` gate refused · `7` a failure case missed · `8` held-out refused · `9` prediction not committed.

## What ran, and what did not

See [packet/evidence.md](packet/evidence.md) for every command, its date and its output.

| ran (2026-12-20) | result |
|---|---|
| contract tests before the implementation | 49 of 56 errored (the modules did not exist) |
| contract tests after | 68/68 OK |
| 15 deliberate failure cases (synthetic) | 13 caught; 2 are **known gaps** where the agent says apply to a refusing posting (F13, F14) |
| dev evaluation (rules 1.2, corrected labels) | PASS: 0 unsafe, open 20/20, refuses 20/20 |
| **held-out evaluation (run once)** | **FAIL: 0 unsafe, but open 16/20 and refuses 17/20 (bar 18)**; employer-lookup baseline: 9 unsafe |
| live run, 40 postings | done, 71 requests; Saloni approved 5 network-first leads for human review only |
| controlled failure (B6) | predicted, triggered, refused at A5, recovered; the refused attempt was not logged, so it was fixed |
| audit review | [audit note](packet/audit-note.md) |

**Did not run / not built:** no second labeller; no real time-to-hire data (the hiring lag is a guess); no
employers outside Massachusetts or Greenhouse; no stranger run (nobody was available; see
[STRANGER-RUN.md](STRANGER-RUN.md)).

## Layout

`optc/` the agent · `config/` persona, rules, policy, gate, budget, employers (only I edit these) ·
`data/` H-1B extract · `eval/` 40 postings, split, snapshot, labels, failure cases · `tests/` ·
`scripts/` collection, controlled failure, review, worked example, clean-clone check · `packet/` the ten
documents · `evidence/` saved outputs · `review/` the Claude critique · `prompts/` its prompt.
`out/` is generated. Left out on purpose: caches, credentials, the recording (MP4), and my real data.

## Credits

Starting point: my opt-countdown v0.2 in The Reallocation Engine (MIT) and my JS5 gate design. The H-1B
extract is from the 80 Days to Stay dataset (MIT). Claude Code wrote most of the code and the packet
drafts; what is mine is listed in [SOURCES.md](SOURCES.md).
