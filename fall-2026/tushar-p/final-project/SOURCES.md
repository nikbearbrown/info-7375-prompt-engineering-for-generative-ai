# SOURCES

Drafted by Claude Code and reviewed by Tushar.
Date: Nov 3, 2026; rewritten Dec 17, 2026 (T8.1); links corrected Dec 17, 2026 (T7.6); updated Dec 19, 2026

This file covers what was used, what Tushar wrote, what Claude contributed, and the third-party licenses. The tool versions come from [docs/08, "Toolchain"](docs/08-artifact.md#toolchain) (Dec 9, 2026), unless a row says otherwise.

**How the licenses were checked (Dec 17, 2026):**
- **Go modules:** each module's own license file at the exact version in `go.mod`, read from the local Go module cache, then compared with GitHub's license API (`gh api repos/<owner>/<repo>/license`), which reads the repository's default branch.
- **Tools and Python packages:** GitHub's license API on the project's repository (default branch, not the pinned version). Where the API returned NOASSERTION, the license file itself was read.
- Anything not checked says so.

## Tools used

| Tool | Version | Role | License (checked Dec 17, 2026) |
|---|---|---|---|
| Go | go1.27.3 darwin/arm64; `go 1.27.3` in [`go.mod`](go.mod) | Language and toolchain: builds and tests `apg` | BSD-3-Clause (GitHub API, `golang/go`) |
| Docker Desktop | `docker` client and server 29.7.2 (linux/arm64); the Desktop version was not recorded | Builds `apg-sandbox:dev`; runs the kind node | Docker's subscription terms; not checked |
| kind | v0.33.0 (go1.27.0 darwin/arm64) | Local Kubernetes cluster `apg` | Apache-2.0 (GitHub API, `kubernetes-sigs/kind`) |
| kind node image | `kindest/node:v1.37.0`, kind v0.33.0's default. Not pinned by digest in [`sandbox/kind.yaml`](sandbox/kind.yaml) (D37, Tushar's decision) | The node the pods run on | Kubernetes: Apache-2.0 (GitHub API, `kubernetes/kubernetes`). The Debian packages in the image: not checked |
| kubectl | client v1.37.2 | `apg` drives every pod through it (`os/exec`) | Apache-2.0 (GitHub API, `kubernetes/kubectl`) |
| git | 2.52.0 | Version control; the eval log records the commit | GPL-2.0 (the `COPYING` file in `git/git` is the GPL version 2 text; the API reports NOASSERTION) |
| GitHub CLI (`gh`) | 2.101.0 | Created the public repo and pushed; the license lookups in this file | MIT (GitHub API, `cli/cli`) |
| Claude Code | 2.1.347 on Dec 17, 2026. Earlier versions recorded: 2.1.306 (T0.1, Oct 23, [PLAN.md](PLAN.md)), 2.1.317 (Nov 3, this file's first version), 2.1.341 (Dec 9, [docs/08](docs/08-artifact.md#toolchain)) | The build agent (D6, D14, D18). Not needed to run `apg` | Proprietary: "© Anthropic PBC. All rights reserved. Use is subject to Anthropic's Commercial Terms of Service" (`LICENSE.md` in `anthropics/claude-code`; the API found no license). Used under Tushar's university enterprise plan ([PLAN.md](PLAN.md)) |

## Runtime pieces

### Sandbox image

Built from [`sandbox/Dockerfile`](sandbox/Dockerfile). The versions are pinned there (D37).

| Piece | Version | License (checked Dec 17, 2026) |
|---|---|---|
| `python:3.12-slim` base image | `@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`, the Nov 24, 2026 build: Python 3.12.16, Debian 13.8 | The image's Dockerfiles: MIT (GitHub API, `docker-library/python`). CPython: Python Software Foundation License Version 2 (the `LICENSE` file in `python/cpython`; the API reports NOASSERTION). The Debian packages in the image: not checked |
| pytest | 9.2.0 | MIT (GitHub API, `pytest-dev/pytest`) |
| iniconfig | 2.3.1 | MIT (GitHub API, `pytest-dev/iniconfig`) |
| packaging | 26.3 | Apache-2.0 or BSD-2-Clause, at the user's choice (the `LICENSE` file in `pypa/packaging`, which points to `LICENSE.APACHE` and `LICENSE.BSD`; the API reports NOASSERTION) |
| pluggy | 1.7.0 | MIT (GitHub API, `pytest-dev/pluggy`) |
| Pygments | 2.21.0 | BSD-2-Clause (GitHub API, `pygments/pygments`) |

### Go modules

These are the 18 modules in [`go.mod`](go.mod): the one direct dependency, which is the approved one in [CLAUDE.md](CLAUDE.md), and 17 indirect ones it brings in. `go list -m all` shows 73 modules in the full module graph. The other 55 are not listed in `go.mod` and are not listed here.

| Module | Version | Kind | License: the module's own file at this version | GitHub API (default branch) |
|---|---|---|---|---|
| `github.com/anthropics/anthropic-sdk-go/v2` | v2.4.0 | direct | Apache-2.0 (`LICENSE`). Its `LICENSE-MIT` says the project moved from MIT to Apache-2.0 in v2.0.0, and MIT still covers earlier versions and contributions merged before the change | Apache-2.0 |
| `github.com/bahlo/generic-list-go` | v0.2.0 | indirect | BSD-3-Clause | BSD-3-Clause |
| `github.com/buger/jsonparser` | v1.1.2 | indirect | MIT | MIT |
| `github.com/go-logr/logr` | v1.4.2 | indirect | Apache-2.0 | Apache-2.0 |
| `github.com/go-logr/stdr` | v1.2.2 | indirect | Apache-2.0 | Apache-2.0 |
| `github.com/invopop/jsonschema` | v0.14.0 | indirect | MIT (`COPYING`) | MIT |
| `github.com/pb33f/ordered-map/v2` | v2.3.1 | indirect | Apache-2.0 | Apache-2.0 |
| `github.com/standard-webhooks/standard-webhooks/libraries` | v0.0.1 | indirect | MIT (the `LICENSE` in the module's own directory, `libraries/`) | Apache-2.0 (the repository's root `LICENSE`, which is not the module's) |
| `github.com/tidwall/gjson` | v1.18.0 | indirect | MIT | MIT |
| `github.com/tidwall/match` | v1.1.1 | indirect | MIT | MIT |
| `github.com/tidwall/pretty` | v1.2.1 | indirect | MIT | MIT |
| `github.com/tidwall/sjson` | v1.2.5 | indirect | MIT | MIT |
| `go.opentelemetry.io/auto/sdk` | v1.1.0 | indirect | Apache-2.0 | Apache-2.0 (`open-telemetry/opentelemetry-go-instrumentation`) |
| `go.opentelemetry.io/otel` | v1.33.0 | indirect | Apache-2.0 | Apache-2.0 (`open-telemetry/opentelemetry-go`) |
| `go.opentelemetry.io/otel/metric` | v1.33.0 | indirect | Apache-2.0 | Apache-2.0 (same repository) |
| `go.opentelemetry.io/otel/trace` | v1.33.0 | indirect | Apache-2.0 | Apache-2.0 (same repository) |
| `go.yaml.in/yaml/v4` | v4.0.0-rc.2 | indirect | MIT for five files ported from libyaml (`apic.go`, `emitterc.go`, `parserc.go`, `readerc.go`, `scannerc.go`, per its `LICENSE`); Apache-2.0 for the rest | Apache-2.0 (`yaml/go-yaml`) |
| `golang.org/x/sync` | v0.16.0 | indirect | BSD-3-Clause | BSD-3-Clause (`golang/sync`) |

## Models

- **`claude-haiku-5-5`: the agent under test, in every model run.** As of Dec 17, 2026, all 15 entries in [`results/eval-log.jsonl`](results/eval-log.jsonl) and 134 of the 140 committed traces in `evidence/traces/` used it. The other 6 ran without a model: 3 `--no-agent` runs with 0 steps, and 3 scripted runs. The model is fixed in code (`const model` in [`cmd/apg/main.go`](cmd/apg/main.go)) and called through the Anthropic API with the Console workspace `apg-harness` (T0.1, [PLAN.md](PLAN.md)). Anthropic's terms: not separately checked.
- **Claude Code, the build agent:** Claude Opus 5.5 (`claude-opus-5-5`), per the commit trailers and Tushar's account. All 77 commits up to `59a444e` carry `Co-Authored-By: Claude Opus 5.5`.
- **Claude Code, the reviewer session** of [docs/09](docs/09-audit-note.md#reviewers-findings): a fresh, read-only session. Model not recorded.
- **Claude in the claude.ai Project chat:** planning; the drafts of PLAN.md, CLAUDE.md and the pitch's PROJECT-BRIEF.md; the friction log; and most of the prompts Tushar gave Claude Code (Tushar's account, [docs/sign-off.md](docs/sign-off.md#3-the-drivers-seat)). Model not recorded per chat.

## What Tushar wrote or did

Only what the repo records as his. Each item links its source.

- **Setup and Go by hand:** installed and checked the toolchain, set up the `apg-harness` Console workspace with a spend limit (T0.1); wrote the `dockerver` exercise by hand, outside this repo (T0.3); did the kind basics by hand (T0.5). Source: [PLAN.md](PLAN.md).
- **Decisions:** D1–D17, as recorded in this file on Nov 3 ([`2a1a722`](https://github.com/tushar-patel28/agent-proving-ground/blob/2a1a722/SOURCES.md)), and the later ones the decision log names him for (D25, D28, D30, D31, D37, D39) ([PLAN.md](PLAN.md#decision-log)), plus D32, which docs/07 names as his ([docs/07](docs/07-evidence.md#controlled-failure-t61-premortem-p2)). See [docs/sign-off.md, "The driver's seat"](docs/sign-off.md#3-the-drivers-seat). He edited the chat's drafts of PLAN.md and CLAUDE.md and specified the later changes, as recorded on Nov 3.
- **Contract B:** Tushar supplied the exact text of contract B (D30). Claude Code added it to the repo as [`contracts/B-system.txt`](contracts/B-system.txt), byte for byte, and wired it into the harness (`--contract B`, commit `052b62b`).
- **Predictions and scoring:** [docs/t5-predictions.md](docs/t5-predictions.md), [docs/t6-prediction.md](docs/t6-prediction.md), and the audit predictions in [docs/09](docs/09-audit-note.md#predictions-tushar-before-the-review).
- **His reviews, quoted in [docs/07](docs/07-evidence.md):** the 013/014 trace notes (["First dev eval"](docs/07-evidence.md#first-dev-eval-t33)), the review of the 40 held-out diffs with the executed 011 check (["Review of the 40 held-out PASS diffs"](docs/07-evidence.md#review-of-the-40-held-out-pass-diffs-t52)), the T6.1 recovery review (["Recovered, with review"](docs/07-evidence.md#4-recovered-with-review)), and his edits to Honest limits (`8a0be33`).
- **Judgments** on the 13 review findings ([docs/09, "Judgments"](docs/09-audit-note.md#judgments-tushar)).
- **The Gap Account text**, his account ([docs/09, "Gap Account"](docs/09-audit-note.md#gap-account); [docs/sign-off.md](docs/sign-off.md#3-the-drivers-seat)).
- **The sign-off decision and the "Why that part stays Tushar's" column** ([docs/sign-off.md](docs/sign-off.md), header; ["Decision"](docs/sign-off.md#decision) and ["The driver's seat"](docs/sign-off.md#3-the-drivers-seat)).
- **The T7.2 fresh-clone run** and its terminal session ([evidence/fresh-clone/](evidence/fresh-clone/README.md)).
- **The T7.3 stranger run:** Harshit, a Northeastern student who did not help build the project, ran the demo on his own Mac on Dec 18, 2026. Tushar observed and helped with the API key step ([STRANGER-RUN.md](STRANGER-RUN.md)).
- **The pitch film and its brief:** see the film's own `SOURCES.md` in the course repo (`fall-2026/tushar-p/final-project-film/SOURCES.md`).
- **FRICTIONAL.md:** written by Tushar, committed in [`b0e549d`](https://github.com/tushar-patel28/agent-proving-ground/commit/b0e549d) (T8.1). That commit's `Co-Authored-By: Claude Opus 5.5` trailer records that Claude Code made the commit; the text is Tushar's.

## What Claude contributed

Claude Code wrote the Go code and its tests, the task contracts and checks, the scripts and `demo.sh`, and drafted the packet docs, this file included, for Tushar's review. Tushar read the drafted packet files before approving them; the checks he did not repeat himself are listed in [docs/sign-off.md, "Not checked"](docs/sign-off.md#not-checked). A separate, read-only Claude Code session reviewed the repo at `fec8f39`. Claude in the claude.ai Project chat drafted the plan and CLAUDE.md, keeps the friction log, and wrote most of the Claude Code prompts (Tushar's account). Who did what, area by area, with evidence: [docs/sign-off.md, "The driver's seat"](docs/sign-off.md#3-the-drivers-seat).

## Course sources

- **The assignment:** [INFO7375 final project, on Canvas](https://northeastern.instructure.com/courses/264628/assignments/3522376) (Northeastern login required).
- **The course AI policy:** [prerequisites/ai-policy.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md), in the course repository.

## This repo's license

MIT, copyright 2026 Tushar Patel ([`LICENSE`](LICENSE)).
