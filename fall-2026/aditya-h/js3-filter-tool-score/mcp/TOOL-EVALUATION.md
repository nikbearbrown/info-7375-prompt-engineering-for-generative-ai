# The agent as a tool (Chapter 8) — `jobscore`, and an evaluation of two tool servers

## 1. What I built

[`mcp_server.py`](../mcp_server.py) is a Model Context Protocol server written from scratch in standard-library Python (about 170 lines).
- **Transport:** JSON-RPC 2.0, one message per line on stdin/stdout.
- **Methods:** `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`.
- **One tool, `score_posting`:** given `<ats>/<slug>:<id>`, it scores that posting from the **saved** collection with `filter-v1.2` and returns the score, the matched words and the C1–C4 claim labels.
- **Transcript:** every message in both directions is appended by the server to a transcript file.

**Real transcripts** (all saved in `runs/mcp/`):

| transcript | client | when | what it shows |
|---|---|---|---|
| `transcript-claude-code-session.jsonl` (+ `claude-code-session-prompt.txt`, the exact prompt; `claude-code-session-result.json`, Claude's final answer) | **Claude Code (`claude --version` printed 2.1.316; its MCP `clientInfo` said **2.1.333**)** (`claude -p --mcp-config … --allowedTools mcp__jobscore__score_posting`), model `claude-sonnet-5-5` | 2026-11-30 19:56 EST | discovery, `initialize`, `tools/list`, 2× `tools/call` (a real posting, then a path-traversal id) |
| `transcript-probe.jsonl` | my probe client `mcp/probe_client.py` (14 checks) | 2026-11-30 19:53 EST | declared versus actual, including hostile ids, extra arguments, and undeclared tools and methods |
| `claude/*.jsonl` | Claude Code, inside the "tools-jobscore" score-experiment variant | 2026-11-30 | one session per held-out posting |

**What happened in the Claude Code session, from the transcript:**
1. **`server/discover`** (protocol `2026-07-28`) came first. My server answered **`-32002 "server not initialized: send initialize first"`** (verbatim from the transcript), because any method other than `initialize`/`ping` before initialization gets that error. Either way it's unsupported.
2. Claude Code **fell back to `initialize`** with protocol `2025-11-25` and advertised client capabilities `roots` and `elicitation`.
   - My server doesn't list `2025-11-25`, so it answered with its own newest version, `2025-06-18`.
   - It declared only `tools`.
   - The client accepted that and continued.
3. `notifications/initialized`, then `tools/list`, then `tools/call` `score_posting` with `greenhouse/stripe:8315951`, which returned the score and claims.
4. **`tools/call` with `../../../../etc/passwd`**, which returned `isError: true`, `invalid posting_id …`. Nothing was read.
5. **Claude's final answer flagged a gap I hadn't asked about.** The exact prompt is saved in `runs/mcp/claude-code-session-prompt.txt`: it asked about the payments claim and the traversal attempt, not about the persona. Verbatim, 2026-11-30: *"I don't know where that profile came from, so you may want to check it."* It meant "Maya's ~2-3 years", which appears in the tool's claims but **not in the tool's declared description**.

## 2. Evaluation A — my own server, as if someone else wrote it

| | what it **declares** | what it **does** (evidence) |
|---|---|---|
| capabilities | `{"tools": {"listChanged": false}}` only | matches. `resources/list` returns `-32601` (probe). |
| tools | one: `score_posting`, `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false` | matches. Undeclared `apply_to_job`, `fetch` and `write_file` return `-32602` (probe). |
| read-only | "no network, no writes" | **mostly true, with one correction:** it never opens a socket. Importing `mcp_server` loads no `urllib`, `http`, `socket` or `ssl` module (checked 2026-11-30), and its import chain uses only `argparse`, `datetime`, `html`, `json`, `pathlib`, `re`, `sys` and `time`. But it **does write**: it appends every message to its transcript file. That write is restricted to paths inside the assignment folder, and start-up refuses anything else (`StartupRefusesOutsidePaths`). The description should have said so. |
| input | `posting_id` matching `<ats>/<slug>:<id>`, no other arguments | matches. A traversal id, `file://`, an extra `write_to` argument, a non-string and an empty id are all refused (probe, `test_path_like_ids_rejected`). |
| scope of data | "ONE posting from the saved collection" | matches. An unknown id says "not in the collection; nothing is invented". |
| **which filter** | the v1.0.0 description said **"filter-v1.0"** | **gap:** it actually scored with **filter-v1.2**. The version had been bumped twice in code, and the description text the client reads was never updated. Found while fixing the persona gap below; Claude Code had been shown the stale text. |
| **what the score means** | "score … and label each claim against the posting's own text" | **gap:** claim C4 compares the posting against a **built-in persona** (Maya, ~2–3 years). The description didn't say that. Claude Code flagged it without being asked; the prompt is saved. |
| freshness | not declared | the data is a snapshot from 2026-11-30 19:31 EST; `instructions` names the collection, but a client can't tell how old it is |
| version | answers the client's version if supported, else `2025-06-18` | `server/discover` gets `-32002`, and `2025-11-25` isn't supported. It worked with Claude Code by fallback, but that's not guaranteed for other clients. |

**What a compatible client is *not* entitled to (from my server):**
- It isn't entitled to treat the claim labels as facts about the job. They're mechanical rule labels: "supported" means a cue word and a topic word share a sentence.
- It isn't entitled to read any file. `posting_id` isn't a path, and nothing maps it to one.
- It isn't entitled to live postings: the data is a fixed snapshot.
- It isn't entitled to have its own capabilities (`roots`, `elicitation`) used. The server never sends requests to the client.
- It isn't entitled to trust the annotations because the server says so. They're hints, and the client should check them, as this evaluation does.

**My trust decision about my own server:**
- **Trust it for read-only scoring** of the saved collection, by a client on my machine.
- **Fixed after this evaluation** (version `1.0.1`, after the score experiment so the experiment measured `1.0.0`), with a test (`test_description_declares_persona_and_transcript_write`). That test failed in the session before the fix (`FAILED (failures=1)`), but the test and the fix share one commit, `6a2618fa`, so git can't show the order:
  - the description now names the persona and the transcript write;
  - it takes the filter version from the code, so the two can't drift apart again.
- `transcript-probe-v1.0.1.jsonl` re-ran the 14 probe checks on v1.0.1: 14 of 14 passed.
- **Still not fixed:** `server/discover` and newer protocol versions.

## 3. Evaluation B — someone else's server: the official MCP **`fetch`** reference server

- **Source:** `modelcontextprotocol/servers`, `src/fetch/` (`server.py`, 1,198 lines; `allowlist.py`; `README.md`), read at commit **`b502fd9fc711de7285977396db3b8a732d1c9f64`** (2026-11-27) with `gh api` on 2026-11-30.
- **I evaluated it by reading the source. I did not install or run it:** that would mean downloading and running third-party code, which this course setup avoids. So everything below is "what the code says", not "what I observed".

| | what it **declares** | what the code **does** |
|---|---|---|
| tool | `fetch(url, max_length=5000, start_index=0, raw=false, timeout_ms)`, plus a `fetch` **prompt** | matches; arguments are validated `strict` (no "10" → 10 coercion) |
| annotations | `read_only_hint=True`, `destructive_hint=False`, `idempotent_hint=True`, **`open_world_hint=True`** | it sends real HTTP GETs to **any public host** on the internet. "Read-only" is about the server's own state, **not** about the world: a GET can still trigger side effects on a badly designed site, and a URL can **carry data out** (a model could put secrets in a query string). |
| host limits | the README describes an optional `--allowed-hosts` | **off by default**: "Without the flag nothing is restricted" (`allowlist.py`, header comment). With it, every request, redirect hop and robots.txt check must use a listed host. |
| private network | a guard against private, loopback and link-local addresses unless `--allow-private-ips` | on by default, checked on every redirect hop, and connections are pinned to the checked addresses (`pinning.py`) |
| robots.txt | respected for **autonomous** (tool) fetches | the **prompt** path skips robots.txt (code comment: "The user asked for this page, so robots.txt is not consulted"). `--ignore-robots-txt` turns it off for the tool too. |
| output | page text, truncated to `max_length` with a continuation hint | the content is **untrusted page text** handed to the model, which is a prompt-injection channel. Nothing in the protocol marks it as untrusted. |

**What a compatible client is *not* entitled to (from `fetch`):**
- that `readOnlyHint` means no side effects anywhere;
- that an allow-list is on (it's off unless the operator sets it);
- that robots.txt was honored, which depends on the path and flags;
- that returned text is safe to follow as instructions;
- that the server is the version whose source I read, unless the client pins it.

**Trust decision for `fetch`:** **I would not add it to my job agent.** My agent needs three known hosts, and JS2's `jobwatch2` already fetches them through a policy enforced in code, with a saved raw response for every request. `fetch` is a well-guarded *general* tool, but for my task it adds open-world authority I don't need, and it adds a model-readable channel for page content. **If I ever had to use it:** only with `--allowed-hosts boards-api.greenhouse.io,api.ashbyhq.com,api.lever.co`, the private-IP guard left on, a pinned version, and its output treated as data.

## 4. What I didn't check

- I didn't run `fetch`, so its behavior is inferred from its source at one commit.
- I tested my server with one real client, Claude Code (clientInfo 2.1.333), plus my probe. Other MCP clients may negotiate differently.
- I didn't fuzz either server beyond the listed hostile inputs.
