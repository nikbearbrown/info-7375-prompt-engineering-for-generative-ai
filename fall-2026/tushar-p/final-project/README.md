# Agent Proving Ground

`apg` is a Go command-line harness. It runs a Claude model (`claude-haiku-5-5`) as a coding agent on small, synthetic Python tasks, each inside a locked-down pod on a local kind (Kubernetes) cluster. Every step the agent takes is recorded as a JSON trace. A hidden check, which the harness runs itself, decides PASS or FAIL; the agent's word is never the verdict. A human gate decides whether the agent's changes leave the pod.

This is a short README. The full one, with a results table and a demo script, is planned for T7.1 ([PLAN.md](PLAN.md)).

## Status

- Built and run on one machine, a Mac (macOS, arm64) with Docker Desktop and kind. It has not yet been run from a fresh clone (T7.2) or by someone else (T7.3).
- The project is in Phase 6 (T6.2): the packet docs and an independent review ([docs/09-audit-note.md](docs/09-audit-note.md)).

## How to run it

[docs/08-artifact.md](docs/08-artifact.md) has the exact commands, the toolchain versions, and the expected output of each step:
1. build `apg`
2. build the sandbox image
3. create the kind cluster
4. load the image
5. set `ANTHROPIC_API_KEY` in your environment
6. run a task, `./bin/apg run 001`
7. run the dev evaluation, `./bin/apg eval --set dev`
8. read a trace, `./bin/apg show <run_id>`
9. compare evaluations, `./bin/apg compare …`

Steps 6 and 7 call the Anthropic API and cost money.

Toolchain: Go 1.27, Docker, kind, kubectl, and the Anthropic Go SDK, the only dependency ([go.mod](go.mod)).

## What ran

[docs/07-evidence.md](docs/07-evidence.md) records what ran, with each result labelled as model output, fixture output, code inspection or human observation:
- **Dev evaluations:** four, on the 9 dev tasks.
- **Held-out evaluation (T5.1):** 70 runs comparing two prompt contracts. On those runs, both contracts passed all 20 normal-task runs and returned FAIL on all 15 failure-task runs. That is one model and a small sample; see "Honest limits (T5.2)" in docs/07.
- **Isolation tests:** they tried to break each limit of the pod from inside a real pod.
- **A controlled failure (T6.1).**

Failures found along the way are in [FAILURES.md](FAILURES.md).

## The documents

| Doc | What it covers |
|---|---|
| [docs/01-brief.md](docs/01-brief.md) | The brief, written before the build |
| [docs/02-data-boundary.md](docs/02-data-boundary.md) | Every data source, where it lives, and how long it is kept |
| [docs/03-action-surface-map.md](docs/03-action-surface-map.md) | What the agent can do, the permission policy, and what it cannot stop |
| [docs/04-plan.md](docs/04-plan.md) | The steps of one run, and every way a run stops or refuses |
| [docs/05-gates.md](docs/05-gates.md) | The human gate and the build-time gates |
| [docs/06-premortem.md](docs/06-premortem.md) | Failures predicted before the build |
| [docs/07-evidence.md](docs/07-evidence.md) | What ran, and its limits |
| [docs/08-artifact.md](docs/08-artifact.md) | How to run it, command by command |
| [docs/09-audit-note.md](docs/09-audit-note.md) | Predictions, the reviewer's findings, judgments, failed cases, and the Gap Account |

## Changes since the pitch

The main changes so far are in the decision log in [PLAN.md](PLAN.md):
- **D14:** Claude Code wrote the agent loop; the pitch said it would be hand-written.
- **D16 and D27:** kind from the start, with no Docker fallback.

The full section comes with T7.1.

## License

MIT ([LICENSE](LICENSE)).
