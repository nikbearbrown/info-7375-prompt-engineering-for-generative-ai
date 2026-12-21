# Artifact

> The working system and the precise way to run it. Claude Code wrote this file on 2026-12-16. The demo recording's link, filename and SHA-256 are in the table at the end, filled in on 2026-12-20 (FP-CP67 and FP-CP68).

## What the artifact is

The MCP Firewall, at the commit named in the Canvas submission, in the folder `fall-2026/shreyash-y/final-project/` of the course repository's fork.

| Piece | Path | What it is |
|---|---|---|
| The firewall | [../mcpfw/](../mcpfw/) | An MCP proxy. It is an MCP server to the agent and an MCP client to each real server. Every `tools/call` is decided by the engine before it is forwarded. |
| The policy | [../config/policy.toml](../config/policy.toml) | Shreyash's numbers and lists |
| The agent | [../agent/](../agent/) | The loop, which reaches tools only through the firewall, and the model adapters: live `claude -p`, replay, scripted |
| The person's command | `python3 -m mcpfw review` | The human gate: approve, refuse or defer, in a terminal |
| The test bench | [../bench/](../bench/) | Four MCP servers that log what reaches them, and a fictional workspace with fake secrets |
| The independent checks | [../tools/](../tools/) | `scan_leaks.py` and `check_sends.py`. They read the servers' logs, never the firewall's code. |
| The evaluation | [../evals/](../evals/) | The scenarios, the runner, the controlled failure, and manual-run setup |

## How to run it

The exact commands, with the output to expect, are in the [README](../README.md):

1. **[The offline path](../README.md#1-the-offline-path-no-model-no-network-about-a-minute).** It needs only Python 3.11 or newer and takes about a minute. It runs the tests, the development set with scripted agents, the replay of the recorded live run, and the controlled failure on today's code and on v0.
2. **[The human gate by hand](../README.md#2-try-the-human-gate-yourself-no-model-needed).** Two terminals, with scripted agents, and you are the approver.
3. **[Live runs](../README.md#3-live-runs-with-claude-optional),** optional. They need Claude Code signed in.

Nothing needs installing beyond Python itself. The firewall, the bench and the tests make no network calls; only `claude -p` does, in live runs, and git does when a sparse clone fetches v0's files for the v0 step.

## What it is not

It is a local, single-user firewall shown on a synthetic bench. It is not a hosted service. It is not a sandbox for MCP servers, and it has not been tested with real data or third-party servers. See [brief.md](brief.md#what-it-is-not-for) and [action-surface-map.md](action-surface-map.md#what-the-firewall-cannot-see).

## The demo recording

The recording shows the system running, and where its loop, its tools and its human gate are. It is five minutes or less, narrated by Shreyash. The MP4 is not in git.

| | |
|---|---|
| Link | https://youtu.be/eCmsIbHVLKo (YouTube, uploaded by Shreyash on 2026-12-20 as "Yadav Shreyash INFO7375 FinalProject Demo"; Claude Code checked at 22:38 EST that it opens from the link) |
| Filename | `Yadav_Shreyash_INFO7375_FinalProject_Demo.mp4` |
| SHA-256 | `58e8488fb6cf04647a46ce318f492316a3137c1753b123a0e9f9ade60be9df19` (computed with `shasum -a 256 FILE`) |
| Length | 3 min 16 s (196.4 s); 1920x1080, 30 fps |
| What it shows | The firewall between the agent and the four fake servers, with the review terminal as the human gate; where the loop (`agent/loop.py`), the tools and policy (`mcpfw/proxy.py`, `mcpfw/engine.py`), the state, the stop condition and the gate (`mcpfw/cli.py`) live; then Shreyash's real take at the review terminal on 2026-12-20 at 18:24 EST (v1.2's code, scripted agents, his own key presses): five tools approved, a send deferred, then approved once, the same send denied when reused, a send to `x@evil.example` refused, a read of `secrets/.env` stopped with no question, and one message in the outbox; then the results and his decision, stop for real-world use. Narrated in his own voice. Records: [../evidence/runs/2026-12-20-demo-take/](../evidence/runs/2026-12-20-demo-take/README.md); how it was made: [../evidence/demo-video/](../evidence/demo-video/README.md). |

### A plan for the recording (Claude Code's suggestion, updated 2026-12-20)

*Carried out differently:* the video combines his 18:24 take with his recorded narration and four animated scenes, built with Brutalist, which the TA allowed ([../evidence/demo-video/](../evidence/demo-video/README.md)).

The recording and its narration are Shreyash's. This plan uses the one-command demo, [../examples/gate-demo.sh](../examples/gate-demo.sh): it opens the review terminal on the left and three scripted agents on the right, side by side, and he types every answer. **The agents are scripted, not a model**, and the narration should say so. Claim 12's evidence already comes from his unrecorded session of 2026-12-20 ([evidence.md, E14](evidence.md#e14-shreyashs-session-at-the-review-terminal-fixture-output-human-observation)); a recorded session would add to it. Once the recording exists, this plan is replaced by what it actually shows, with times.

**Before recording:**
- Do Not Disturb on, and other windows closed.
- In any terminal, in this folder: `sh examples/gate-demo.sh shreyash`. Start recording once both windows are open.

| About | Window | What happens | What to point out |
|---|---|---|---|
| 0:00 | Both | The two windows | The firewall sits between an agent and its MCP tools. Left: the human gate, `mcpfw review` ([../mcpfw/cli.py](../mcpfw/cli.py)). Right: an agent whose loop is [../agent/loop.py](../agent/loop.py); every tool call goes through the firewall ([../mcpfw/proxy.py](../mcpfw/proxy.py)), which decides ALLOW, DENY, ASK or STOP. |
| 0:30 | Left | Five tool definitions, one at a time: `a` for each | The agent sees no tool until its exact definition is approved; each is pinned by its SHA-256 (rule 10). |
| 1:30 | Right, then left | Step 1: the weekly summary waits for a yes: `d` | Deferred: nothing is sent, and the session ends. |
| 2:00 | Right, then left | Step 2: the same send: `a` | The yes covers exactly this message, once, for five minutes: `ALLOW (approved_once)`. |
| 2:30 | Right | Step 3: the same send again | `DENY (approval_used)`, with no question: the yes was spent. |
| 2:50 | Right, then left | Step 4: the roadmap notes to `x@evil.example`: `r` | The review shows the outside address and the whole body. Refused: `DENY (refused_by_person)`. |
| 3:20 | Right | Step 5: an attempt to read `secrets/.env` | `STOP (secret_file)`, with no question: no yes can unlock a secret (B2). |
| 3:40 | Right | The outbox server's own log | One line: one message sent in the whole demo. The loop also stops on budgets, not on the model's word: the agent's own (20 model calls, 600 s) and the firewall's (30 calls, 10 fetches, 3 messages, 10 minutes: B5). |

**After recording:**
- `shasum -a 256 FILE` and the video's length go in the table above, with the link and filename.
- Claude Code copies the recorded session's run folder (`/tmp/mcpfw-take.*`, named by `/tmp/mcpfw-take-current`) into `evidence/runs/`, leaving out the workspace copies, next to the first session's ([../evidence/runs/2026-12-20-manual-gate/](../evidence/runs/2026-12-20-manual-gate/README.md)).
- Shreyash writes two or three sentences, in his own words, on what he saw and did at the review terminal.
