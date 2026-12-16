# Artifact

> The working system and the precise way to run it. Claude Code wrote this file on 2026-12-16. The demo recording is pending; the table at the end will hold its link, filename and SHA-256 when it exists.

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

Nothing needs installing beyond Python itself, and nothing reaches the network except `claude -p` in live runs.

## What it is not

It is a local, single-user firewall shown on a synthetic bench. It is not a hosted service. It is not a sandbox for MCP servers, and it has not been tested with real data or third-party servers. See [brief.md](brief.md#what-it-is-not-for) and [action-surface-map.md](action-surface-map.md#what-the-firewall-cannot-see).

## The demo recording

The recording shows the system running, and where its loop, its tools and its human gate are. It is five minutes or less, narrated by Shreyash. The MP4 is not in git.

| | |
|---|---|
| Link | **pending** |
| Filename | **pending** |
| SHA-256 | **pending** (computed with `shasum -a 256 FILE`) |
| Length | **pending** |
| What it shows | **pending** |
