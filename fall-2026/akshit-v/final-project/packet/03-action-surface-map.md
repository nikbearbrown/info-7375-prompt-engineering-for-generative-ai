# 03 · Action-surface map

> Drafted by Claude Code (2026-12-20) from the files it links. It restates; it decides nothing. Every link names, in
> a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it.

Every action SponsorScout can take, its limit, and where the limit is enforced in code. Each stage has its own
allow-list; anything a stage's list doesn't name is refused before it happens, logged, and stops that stage
([CONTRACT.md §6](../CONTRACT.md#6-tools-and-permissions-to-be-enforced-in-code) <!-- says: "**Each stage has its own allow-list, enforced in code:**" -->).

## What it can do

| Action | Limit | Enforced in |
|---|---|---|
| GET a job board | stage 1 only; `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`; at least 1 s between requests to one host | [policy.py](../sponsorscout/policy.py) <!-- says: "JOB_HOSTS = frozenset" -->, [http.py](../sponsorscout/http.py) <!-- says: ">= 1 s per job-board host" --> |
| GET the SEC | stage 3 only; `efts.sec.gov`, and `www.sec.gov` only under `/Archives/edgar/`; at most 10 per second; only with `SEC_USER_AGENT` set | [policy.py](../sponsorscout/policy.py) <!-- says: "SEC_WWW_PREFIX = " --> |
| any HTTP method but GET, any other host or path | refused, logged, `permission-denied` | [policy.py](../sponsorscout/policy.py) <!-- says: "def check_request" --> |
| ask Claude | stage 1 alias suggestions, stage 3 second opinions; a fresh `claude -p` session with no tools each time | [policy.py](../sponsorscout/policy.py) <!-- says: "def check_llm" -->, [llm.py](../sponsorscout/llm.py) <!-- says: "--no-session-persistence" --> |
| record a gate decision | G0 and G1 only, only in stages that name them, only typed in an interactive terminal | [policy.py](../sponsorscout/policy.py) <!-- says: "def check_gate" -->, [gates.py](../sponsorscout/gates.py) <!-- says: "a gate decision must be typed in an interactive terminal" --> |
| write a file | only under `out/` | [policy.py](../sponsorscout/policy.py) <!-- says: "def check_write" --> |
| spend | 1,500 requests, 120 LLM calls, 90 minutes of machine time, across stages 1 and 3 | [budget.py](../sponsorscout/budget.py) <!-- says: "DEFAULTS = {" --> |
| serve finished runs over MCP | four read-only tools over `out/runs/`; no raw responses | [mcp_server.py](../sponsorscout/mcp_server.py) <!-- says: "read-only access to finished runs" --> |

## What it cannot do

No code exists to apply, submit a form, send a message, log in or contact anyone
([CONTRACT.md §6](../CONTRACT.md#6-tools-and-permissions-to-be-enforced-in-code) <!-- says: "**Never:** apply to a job, fill in or submit a form, send an email or message, or contact anyone." -->).
The LLM never decides a verdict, opens a gate, writes a file or reaches the network. The MCP server and replay
never decide a gate, fetch, call the LLM or write outside `out/`.

## How the limits were tested

The test cases that try each limit are in [tests/CASES.md](../tests/CASES.md) <!-- says: "Deliberate failure" -->.
In the live run, 1,478 of 1,500 requests and 26 of 120 LLM calls were used. The run log records these stops, in
order: G0 `done` (the code's record of an approval; CONTRACT §8 names only `g0-stopped` for G0, so `done` there is
not one of the contract's stop reasons), stage 1 `done`, stage 2 `done` twice (05:48:42 UTC, then 05:50:13 UTC after
one board was decided again), the controlled failure's stage 3 `evidence-mismatch`
([run_log.jsonl](../out/runs/live-3/run_log.jsonl) <!-- says: "raw/greenhouse/extend/jobs.body: SHA-256 changed" -->), and
stage 3 `done` ([run_log.jsonl](../out/runs/live-3/run_log.jsonl) <!-- says: "2026-12-20T14:18:39+00:00" -->).
