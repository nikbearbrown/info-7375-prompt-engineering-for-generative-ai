# Sources: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

Draft, 2026-12-10, for Aravind's review. Drafted with Claude Code from the dated records cited below. His part is a review of this file; on 2026-12-16 he said he had read it earlier. He made the license call on 2026-12-12 (section 5).

This file lists what Klaxon was built with, what Aravind did, what Claude contributed, and the licenses of the third-party parts. Section 3 is the packet's one statement of AI use.

## 1. What Aravind used

- **Claude Code**, on his university seat: his coding agent, and the way Klaxon reaches its own model (section 3). His choice for building: `opusplan` by default, and full Opus for design, hard debugging, safety code and evaluation design ([DECISIONS.md](klaxon/docs/DECISIONS.md#L10)).
- **Python 3.12.** 3.12.14 from Homebrew in Klaxon's `.venv` (its `pyvenv.cfg`), `python:3.12.15-slim` in the services' image ([patient.Dockerfile](klaxon/docker/patient.Dockerfile#L3)), and 3.12.16 in CI ([ci.yml](klaxon/.github/workflows/ci.yml#L43)).
- **Go 1.27**, for the webhook receiver ([go.mod](klaxon/go/receiver/go.mod)). Go is not installed on his Mac. The receiver builds and tests in the official `golang:1.27.3-alpine` image ([Makefile](klaxon/Makefile#L47), lines 47 to 51).
- **Docker Desktop**, his choice over Colima, installed by him ([DECISIONS.md](klaxon/docs/DECISIONS.md#L31)). Week 1 recorded engine 29.8.2 and Compose 5.5.1 ([STATUS.md](klaxon/docs/STATUS.md#L457)).
- **Official images only:** PostgreSQL, Redis, Kafka in KRaft mode, and `grafana/otel-lgtm` for metrics, logs and traces ([compose.yaml](klaxon/compose.yaml)). Section 4.3 gives each version.
- **kind** v0.33.0, with Kubernetes v1.37.0 and Docker Desktop's `kubectl` v1.36.1, on 2026-11-08 ([STATUS.md](klaxon/docs/STATUS.md#L707)). The manifests are Klaxon's own ([deploy/kind](klaxon/deploy/kind)).
- **GitHub:** the public repo since 2026-10-11 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L57)), and CI on GitHub Actions ([ci.yml](klaxon/.github/workflows/ci.yml)).
- **The course, INFO 7375:** Chapter 15, "Supervised capstone" ([chapter](../../../chapters/15-supervised-capstone.md)), its [lesson](../../../lessons/15-supervised-capstone/docs/en.md) and its [validator](../../../lessons/15-supervised-capstone/code/main.py), which sets the ten file names ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1337)); Chapter 13, "Evaluation and approval gates" ([chapter](../../../chapters/13-evaluation-and-approval-gates.md)), quoted in `gates.md`, section 4; Chapter 8, "MCP from scratch" ([chapter](../../../chapters/08-mcp-from-scratch.md)), and its lesson's teaching server ([code](../../../lessons/08-mcp-from-scratch/code/main.py)), whose `initialize` handshake Klaxon's own MCP server follows ([mcp_server.py](klaxon/src/klaxon/agent/mcp_server.py#L1), written from scratch on 2026-10-15, `c3df2ec`); and the [assignment](../../../assignments/assignment-final-project.md).
- **Public sources that shaped the design**, from [RESEARCH.md](klaxon/docs/RESEARCH.md):
  - Why the project changed: AI code review was crowded, Claude Code's own [Code Review](https://code.claude.com/docs/en/code-review.md) among it (section 1, read 2026-10-09; [DECISIONS.md](klaxon/docs/DECISIONS.md#L7)).
  - How the simulated provider delivers webhooks, at least once and with retries: the delivery rules of [Stripe](https://docs.stripe.com/webhooks), [GitHub](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries), [Shopify](https://shopify.dev/docs/apps/build/webhooks/troubleshooting-webhooks) and [AWS SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html) (section 2, line 26).
  - How payments are confirmed: Stripe's [idempotent requests](https://docs.stripe.com/api/idempotent_requests), and its [error handling](https://docs.stripe.com/error-low-level), which treats a 500 as an unknown outcome to reconcile from webhooks (section 10, read 2026-10-11).
  - Observability in one container: the [`grafana/otel-lgtm` repository at v0.34.0](https://github.com/grafana/docker-otel-lgtm/tree/v0.34.0) (section 11, read 2026-10-12).
  - Official images only, since Bitnami's free images ended ([The New Stack](https://thenewstack.io/broadcom-ends-free-bitnami-images-forcing-users-to-find-alternatives/); section 7).
  - The open-source alternative the pitch named, [HolmesGPT](https://www.cncf.io/blog/2026/01/07/holmesgpt-agentic-troubleshooting-built-for-the-cloud-native-era/). RESEARCH.md's section 4 sets Klaxon apart from it: after a fix, Klaxon checks the money, not only the system's health.

## 2. What Aravind did

Every design decision is his, defaults he accepted included. [DECISIONS.md](klaxon/docs/DECISIONS.md#L3) records each with its date, and his words where he gave them. Its line 3: "Every decision here is Aravind's."

- **The project.** On 2026-10-09 he made Klaxon an AI on-call engineer for a payments system, and turned down four other ideas from the research ([DECISIONS.md](klaxon/docs/DECISIONS.md#L7), lines 7 and 9).
- **His reviews.** He reviewed the work milestone by milestone, from week 1 on 2026-10-11 ([line 50](klaxon/docs/DECISIONS.md#L50)) to weeks 8 and 9 on 2026-12-02 ([line 1241](klaxon/docs/DECISIONS.md#L1241)). He kept the controlled failure's 5 defaults and the held-out faults' 25: "Keep them all" ([line 1286](klaxon/docs/DECISIONS.md#L1286), [line 1327](klaxon/docs/DECISIONS.md#L1327)). He read the brief's seven sections and asked for no changes ([line 1341](klaxon/docs/DECISIONS.md#L1341)). He confirmed the data boundary's 15 labels ([line 1392](klaxon/docs/DECISIONS.md#L1392)).
- **His labels.** 74 `label.json` files, each typed at a terminal, from 2026-11-06 to 2026-12-04 UTC: his blind verdict on a diagnosis ([gates.md](gates.md), section 3). Also his marks on six postmortem drafts, given in the chat ([DECISIONS.md](klaxon/docs/DECISIONS.md#L810)).
- **His predictions.** He typed each in his own terminal and committed it himself, before its run: `19d2f28` at 22:21:09 UTC on 2026-12-03 ([prediction.md](klaxon/evidence/week9/controlled-failure/prediction.md)), and `75ec1f7` at 22:56:52 UTC on 2026-12-07 ([prediction.md](klaxon/evidence/demo/prediction.md)). Records: [DECISIONS.md](klaxon/docs/DECISIONS.md#L1273) and [STATUS.md](klaxon/docs/STATUS.md#L1258).
- **His held-out faults.** He wrote two faults in a file outside the repo, path never written. Its SHA-256 was committed on 2026-11-29 ([HELD-OUT.md](klaxon/docs/HELD-OUT.md)). Each fault's title, cause and remedy are his words ([STATUS.md](klaxon/docs/STATUS.md#L1166)).
- **His approvals.** He approved 12 of the 13 rollbacks Klaxon ran, by typing the request's id at a terminal before it expired ([gates.md](gates.md), sections 2 and 3; [evidence.md](evidence.md), section 3). In December: r-14a9 at 22:34:18 UTC on 2026-12-03 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1275)), and r-968a at 23:07:23 UTC on 2026-12-07 ([STATUS.md](klaxon/docs/STATUS.md#L1265)). The 13th, r-e47d on 2026-12-13, was typed by a script the coding agent ran, at his request (section 3).
- **His repairs.** He applied two of the three repair plans by typing each plan's id at his terminal: p-c894 at 22:40:02 UTC on 2026-12-03 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1276)), and p-616a at 23:10:43 UTC on 2026-12-07 ([STATUS.md](klaxon/docs/STATUS.md#L1270)). The third, p-9775 on 2026-12-13, was applied by the same script as r-e47d (section 3).
- **His OK for each live run and each push.** [gates.md](gates.md), section 3, lists his words for each since 2026-11-30.
- **His own runs.** At his week 1 review he ran `make up`, `make check`, `make demo-live` and `make e2e` ([DECISIONS.md](klaxon/docs/DECISIONS.md#L52)). He screen-recorded the demo run with Cmd+Shift+5 ([STATUS.md](klaxon/docs/STATUS.md#L1274)).
- **His rough notes.** The brief's sections 1 and 5 are his notes of 2026-12-07, organized at his request ([brief.md](brief.md), its header; [STATUS.md](klaxon/docs/STATUS.md#L1254)).
- **The film.** He chose a disclosed AI voice over his own: "I'm not narrating", then "AI voice, disclosed" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1343)). He approved the script ("Yes, voice it"). With the final cut he took ten corrections to it ("Use v2", [line 1353](klaxon/docs/DECISIONS.md#L1353)).

## 3. What Claude contributed

His decisions came first, and Claude Code wrote the code and the tests to fit them ([STATUS.md](klaxon/docs/STATUS.md#L1210)). On his seat, it also gathered the research in `RESEARCH.md` (2026-10-09), ran the offline checks the packet labels as the assistant's, drafted the packet's documents and the film's script from the dated records, and assembled the film from his screen recording (section 4.4). Once, at his request ("Can you just do the demo and record it yourself?"), it ran a second filmed run of fault 1, on 2026-12-13, for a video, and a script it wrote typed that run's approval and repair ([gates.md](gates.md), section 3). His coding chats are personal and stay out of the packet ([data-boundary.md](data-boundary.md), row 12).

**Klaxon's own model is Claude**, called through Claude Code in headless mode on his seat, with no tools, settings or memory loaded. Every live reply is saved as received, with its model id and date, before Klaxon uses it ([README.md](klaxon/README.md#L50)). The saved recordings name two model ids:

| Klaxon's part | Model id | Recordings |
|---|---|---|
| The diagnosing loop | `claude-opus-5-5` | 171 |
| The diagnosing loop, in weeks 5 and 6 only | `claude-sonnet-5-5` | 30 |
| The judge, a second grader | `claude-opus-5-5` | 177 |
| The postmortem drafter | `claude-opus-5-5` | 12 |

Counted on 2026-12-10 at `cd6bbe2`, over the 390 `*-recording.jsonl` files in `evidence/`, with `evidence/week8/openhands/` left out. Each file names one model id. They hold replies received from 2026-10-18 to 2026-12-07 UTC, through Claude Code 2.1.299 to 2.1.335. The first live call, on 2026-10-17, is saved apart ([README.md](klaxon/README.md#L211)). Every Claude response the packet shows is one actually received, saved with its date and model id. *Updated 2026-12-16:* at `eb8ac19`, one more: the diagnosing loop's recording of the run of 2026-12-13 (`claude-opus-5-5`), so 172 in that row and 391 files in all.

**Separate review sessions.** Each was told to change no file.

| What | When (UTC) | Record |
|---|---|---|
| The outside review the course asks for, of a frozen copy: the packet at `c73a2495`, Klaxon at `9ce6d80`, his prompt. Claude Code 2.1.345, `claude-opus-5-5`, with three read-only tools | 2026-12-15, 05:16 to 05:22 | [audit-note.md](audit-note.md), section 2; its reply, word for word, in [review-response.md](review-response.md) |
| A check of the packet at `6e01cadf` and Klaxon at `eb8ac19` against the assignment's rubric: 14 findings, among them the run of 2026-12-13 missing from the counts, and the agent's reworded docstring line | 2026-12-17, about 01:28 to 01:42 (Dec 16 in the evening, Boston time) | the changes it led to, in this folder's commits from `5fa3bacb` |
| A reading of the two classmates' final-project folders posted in this course repository by then, for ideas on making this packet easier to use and check. No text or code was taken from them | 2026-12-17, the same hours | the same commits |

## 4. Third-party licenses

Read on 2026-12-10 UTC. Direct dependencies only: what Klaxon names or imports itself, not what those bring in.

### 4.1 Python packages

Read from each installed package's metadata (`License-Expression`, else `License`, else a license classifier) with `importlib.metadata`, in Klaxon's `.venv` (Python 3.12.14). Every installed version matched its pin in [dev.lock.txt](klaxon/requirements/dev.lock.txt) or [graph.lock.txt](klaxon/requirements/graph.lock.txt), which `make venv` installs from. The extras are named in [pyproject.toml](klaxon/pyproject.toml). The services' image pins its own versions ([services.lock.txt](klaxon/requirements/services.lock.txt)). Where an image pin differs, that copy was not read, and its license is not verified.

| Package | Direct because | Version | License | Read from | Image's pin |
|---|---|---|---|---|---|
| pytest | `dev` extra | 9.2.0 | MIT | metadata | none |
| ruff | `dev` extra | 0.17.3 | MIT | metadata | none |
| mcp | `dev` extra | 2.2.0 | MIT | metadata | none |
| PyYAML | `dev` extra | 6.0.3 | MIT | metadata | none |
| langgraph | `graph` extra | 1.2.18 | MIT | metadata | none |
| fastapi | `services` extra | 0.162.0 | MIT | metadata | 0.142.2, not verified |
| uvicorn | `services` extra | 0.54.0 | BSD-3-Clause | metadata | 0.53.0, not verified |
| httpx | `services` extra | 0.28.1 | BSD-3-Clause | metadata | 0.28.1 |
| psycopg | `services` extra | 3.3.6 | LGPL-3.0-only | metadata | 3.3.6 |
| psycopg-binary | `services` extra, as `psycopg[binary]` | 3.3.6 | LGPL-3.0-only | metadata | 3.3.6 |
| psycopg-pool | `services` extra | 3.3.3 | LGPL-3.0-only | metadata | 3.3.3 |
| redis | `services` extra | 8.1.0 | MIT | metadata | 8.1.0 |
| confluent-kafka | `services` extra | 2.16.1 | Apache-2.0 | its license file; the metadata has only a classifier | 2.15.1, not verified |
| opentelemetry-sdk | `services` extra | 1.45.2 | Apache-2.0 | metadata | 1.45.0, not verified |
| opentelemetry-exporter-otlp-proto-http | `services` extra | 1.45.2 | Apache-2.0 | metadata | 1.45.0, not verified |
| opentelemetry-instrumentation-psycopg | `services` extra | 0.66b2 | Apache-2.0 | metadata | 0.66b0, not verified |
| opentelemetry-instrumentation-redis | `services` extra | 0.66b2 | Apache-2.0 | metadata | 0.66b0, not verified |
| opentelemetry-instrumentation-httpx | `services` extra | 0.66b2 | Apache-2.0 | metadata | 0.66b0, not verified |
| pydantic | imported by Klaxon's code | 2.13.5 | MIT | metadata | 2.13.5 |
| starlette | imported by Klaxon's code | 1.10.0 | BSD-3-Clause | metadata | 1.7.0, not verified |
| langsmith | imported by Klaxon's code | 0.14.12 | MIT | metadata | none |
| opentelemetry-api | imported by Klaxon's code | 1.45.2 | Apache-2.0 | metadata | 1.45.0, not verified |
| opentelemetry-instrumentation | imported by Klaxon's code | 0.66b2 | Apache-2.0 | metadata | 0.66b0, not verified |
| setuptools | the build backend, `>=69` | no pin; not in the venv | not verified | none | no pin |

### 4.2 Go modules

The receiver's direct modules: the first `require` block of [go.mod](klaxon/go/receiver/go.mod) (Go 1.27.0). Go is not installed on Aravind's Mac, and no Go module cache was found on disk. The modules are kept in a Docker volume ([Makefile](klaxon/Makefile#L47)), and Docker stayed off. So no license here is verified.

| Module | Version | License | Read from |
|---|---|---|---|
| github.com/twmb/franz-go | v1.22.2 | not verified | no local copy |
| github.com/twmb/franz-go/pkg/kadm | v1.19.0 | not verified | no local copy |
| go.opentelemetry.io/otel | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploghttp | v0.23.0 | not verified | no local copy |
| go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetrichttp | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/log | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/metric | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/sdk | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/sdk/log | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/sdk/metric | v1.47.0 | not verified | no local copy |
| go.opentelemetry.io/otel/trace | v1.47.0 | not verified | no local copy |

### 4.3 Container images

Each license is that of the image's main software, from the image's official page or its source repository, fetched on 2026-12-10 UTC. Each image also holds other software, such as its base system, under other licenses. Those were not read.

| Image | Named in | License | Read from |
|---|---|---|---|
| `postgres:18.6-alpine` | [compose.yaml](klaxon/compose.yaml#L42), [10-postgres.yaml](klaxon/deploy/kind/10-postgres.yaml#L45) | PostgreSQL License | The official image's [license page](https://raw.githubusercontent.com/docker-library/docs/master/postgres/license.md), which points to [PostgreSQL's](https://www.postgresql.org/about/licence/) |
| `redis:8.8.3-alpine` | [compose.yaml](klaxon/compose.yaml#L68), [10-redis.yaml](klaxon/deploy/kind/10-redis.yaml#L45) | From Redis 8.0: a choice of RSALv2, SSPLv1 or AGPLv3 | The official image's [license page](https://raw.githubusercontent.com/docker-library/docs/master/redis/license.md) |
| `apache/kafka:4.3.1` | [compose.yaml](klaxon/compose.yaml#L84) (lines 84 and 134), [10-kafka.yaml](klaxon/deploy/kind/10-kafka.yaml#L55), [20-kafka-init.yaml](klaxon/deploy/kind/20-kafka-init.yaml#L19) | Apache License 2.0 | Kafka's repository at 4.3.1: its [LICENSE](https://raw.githubusercontent.com/apache/kafka/4.3.1/LICENSE). Its [docker README](https://raw.githubusercontent.com/apache/kafka/4.3.1/docker/README.md) names `apache/kafka` as its official image's home |
| `grafana/otel-lgtm:0.34.0` | [compose.yaml](klaxon/compose.yaml#L314), [10-otel-lgtm.yaml](klaxon/deploy/kind/10-otel-lgtm.yaml#L54) | Apache License 2.0, for the repository. Grafana, Prometheus, Tempo, Loki and the collector inside carry their own licenses: not read | The repository at v0.34.0: its [LICENSE](https://raw.githubusercontent.com/grafana/docker-otel-lgtm/v0.34.0/LICENSE) |
| `python:3.12.15-slim` | [patient.Dockerfile](klaxon/docker/patient.Dockerfile#L3), the base of the services' image | Python Software Foundation License Version 2 | The official image's [license page](https://raw.githubusercontent.com/docker-library/docs/master/python/license.md), which points to [Python's](https://docs.python.org/3/license.html) |
| `python:3.12.16-trixie` | [Makefile](klaxon/Makefile#L86), for `make ci-linux` | The same | The same |
| `golang:1.27.3-alpine`, pinned by digest | [receiver.Dockerfile](klaxon/docker/receiver.Dockerfile#L6), [Makefile](klaxon/Makefile#L51) | Go's license, BSD-style, with three conditions | The official image's [license page](https://raw.githubusercontent.com/docker-library/docs/master/golang/license.md), which points to [go.dev/LICENSE](https://go.dev/LICENSE) |
| `kindest/node:v1.37.0` | kind's node image, as recorded on 2026-11-08 ([STATUS.md](klaxon/docs/STATUS.md#L707)) | Apache License 2.0, for kind's repository | kind at v0.33.0: its [LICENSE](https://raw.githubusercontent.com/kubernetes-sigs/kind/v0.33.0/LICENSE) |
| `scratch` | [receiver.Dockerfile](klaxon/docker/receiver.Dockerfile#L20) | None: an empty image | |

Klaxon's own two images, `klaxon-patient:dev` and `klaxon-receiver:dev`, are built from Klaxon's own code (section 5).

### 4.4 The film's tools

From the film's build notes and scripts, kept with the film outside GitHub, and the copies installed on Aravind's Mac. Each was on disk before the film was built, except Chrome's current version.

| Tool | Used for | Version | License | Read from |
|---|---|---|---|---|
| Kokoro voice model (`kokoro-v1.0.onnx`, `voices-v1.0.bin`), voice `am_onyx` | the disclosed AI voice | v1.0, by its file names | Apache-2.0, as the Brutalist toolkit's Kokoro script says | That script's opening lines (`runtime/scripts/generate_audio_kokoro.py`). No license file sits beside the model files |
| kokoro-onnx | runs the voice model | 0.6.1 | MIT | its installed license file |
| numpy | the voice's audio samples | 2.5.3 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | metadata |
| Playwright for Python | drives Chrome to draw the cards | 1.63.0 | Apache-2.0 | metadata |
| Google Chrome, headless | draws the cards | not verified | not verified | Chrome updated itself after the cards were drawn (2026-12-08), so the version used is not on disk. No license was read |
| FFmpeg (`ffmpeg`, `ffprobe`) | the crops, the cut, the captions | 9.0.2, from Homebrew. The film's encoder tag, `Lavf63.1.102`, is this build's | GPL version 3 or later | `ffmpeg -L`. Built with `--enable-gpl --enable-version3` (`ffmpeg -version`) |

kokoro-onnx also brings in onnxruntime 1.30.0 (MIT, by its metadata), phonemizer 3.4.0 (GPL version 3 or later, by its classifier) and espeakng-loader 0.2.4 (no license on disk: not verified).

### 4.5 OpenHands, Ollama and qwen3:8b

OpenHands' Software Agent SDK 1.60.1 and its sandbox image ([requirements.txt](klaxon/experiments/openhands/requirements.txt)), with qwen3:8b served by Ollama ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1039)), were used only for the runs in `evidence/week8/openhands/`. No claim in the packet rests on those runs ([artifact.md](artifact.md), section 1). Their licenses were not read.

**Not in the tables.** CI's two GitHub Actions, pinned by commit: `actions/checkout` v7.0.1 and `actions/setup-python` v7.1.0 ([ci.yml](klaxon/.github/workflows/ci.yml#L38), lines 38 and 41). Their licenses were not read.

## 5. Klaxon's own license

MIT, at his call on 2026-12-12. Klaxon went public on 2026-10-11 with no license, at his call. Without one, people could read the code but had no right to reuse it ([DECISIONS.md](klaxon/docs/DECISIONS.md#L57)). Under MIT, anyone may reuse it if they keep his copyright line. The LICENSE file goes into Klaxon before the freeze tag, so the copy in `klaxon/` carries it.

This course repository has an MIT license at its root, held by someone else. GitHub's terms say that content added to a repository with a license notice is licensed under the same terms ([GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service), section D, "Contributions Under Repository License", read 2026-12-12). So the copy here is MIT either way.

**His call (2026-12-12):** MIT.

## 6. Style guide

- **Python:** ruff, with the rule sets E, W, F, I, B and UP ([pyproject.toml](klaxon/pyproject.toml#L61)), run by `make lint` ([Makefile](klaxon/Makefile#L59)). E and W are pycodestyle's PEP 8 checks. The formatter's line length is 120 ([pyproject.toml](klaxon/pyproject.toml#L58)).
- **Go:** `gofmt` and `go vet`, run by `make test-go` ([Makefile](klaxon/Makefile#L52)).

---

**Draft notes (removed before the freeze):**
- His part, a review of this file: on 2026-12-16 he said he had read it earlier ("i read it earlier"). The license call was made on 2026-12-12 (section 5).
- What is not verified is marked in each table. The Go modules could not be read: Go is not installed, and their cache is a Docker volume. Docker stayed off.
- The Kokoro model's license comes from the toolkit's script, not from a license file of the model's own. The toolkit's notes call `kokoro_onnx` Apache-2.0; its installed license file says MIT. The table follows the installed file.
- Settled 2026-12-12: by GitHub's terms, the copy here is MIT either way (section 5). The LICENSE file must be in Klaxon before the freeze tag: check that the copy holds it. Section 6 was added that day, for the lesson's line on naming the license and style guide.
- Links into `klaxon/` point to the copy added at the freeze (Dec 18). Each linked path and line exists at `cd6bbe2`. The course links are relative to this folder.
