# Chapter 8 vs. outside sources — evidence table

Make-up Assignment 1 · Option 1 · Siddi Kommuri · INFO 7375 Fall 2026 · checked 2026-11-18

**Repo source:** `chapters/08-mcp-from-scratch.md` (commit `7614e9d`, 2026-10-11, "AI draft for the author's Gate 3 review"; sidecar `verified: false`) and its lesson server `lessons/08-mcp-from-scratch/code/main.py` (repo HEAD `1fe748f`).

**Outside sources:** (S1) MCP spec 2025-11-25, the version the chapter cites · (S2) MCP spec 2026-07-28, current, released 2026-07-28 · (AI) fresh `claude-sonnet-5-5` session, no tools, two fixed prompts (`evidence/ai-prompts/`) · (IL) Invariant Labs, *MCP Security Notification: Tool Poisoning Attacks*, 2025-04-01.

**Demo:** `demo/run_demo.py` → `evidence/demo/RESULTS.md`.

## Where they agree

| # | Point | Chapter 8 | Outside source | Checked how |
|---|---|---|---|---|
| A1 | The legacy start-up order: `initialize` → reply → `notifications/initialized` → `tools/list` → `tools/call` | §"Initialization is a state transition" | S1 lifecycle: "the client **MUST** send an `initialized` notification…"; AI run A steps 2–6 | Demo: 13/13 chapter predictions reproduced on the real server |
| A2 | Two error layers: a JSON-RPC `error` for a bad request vs. a result with `isError: true` for a tool that ran and failed | §"Requests, identifiers, and tool results" | S1 tools page "Tools use two error reporting mechanisms"; same code `-32602` for an unknown tool; AI run A step 7 | Demo session A: id 5 `parking` → `isError: true`; `{` → `-32700` |
| A3 | A tool's description is the server's own testimony, not evidence | "a description is a sentence the server wrote about itself" | S1: clients "**MUST** consider tool annotations to be untrusted unless they come from trusted servers"; "there **SHOULD** always be a human in the loop with the ability to deny tool invocations"; S2 discover page: `serverInfo` "is self-reported… **SHOULD NOT** rely on it for security decisions"; AI run B: "a claim written by the server itself" | Quoted from saved pages |
| A4 | The 6 lesson tests miss a server that skips the notification | §"The gate", wrong version 1 | — (the chapter's own claim) | Demo part 3: mutant passes 6/6; added test fails it |

## Where they differ

| # | Point | Chapter 8 | Outside source | Which is right |
|---|---|---|---|---|
| D1 | **Is there a handshake?** | Teaches `initialize` + `notifications/initialized` as "the protocol's answer"; cites S1 only; never mentions 2026-07-28 or "legacy" | S2 changelog major change 2: "Make MCP stateless: remove the `initialize`/`notifications/initialized` handshake." Versioning page calls 2025-11-25 and earlier **Legacy**. AI run A: describes 2025-11-25 but warns "My knowledge may predate a newer revision" | S2 is the authority. The chapter is accurate *for the version it names*, but out of date: S2 shipped 2026-07-28 (RC 2026-05-29), before the chapter's research date (2026-09-06) and rewrite (2026-10-11) |
| D2 | **What happens when a 2026 client meets the chapter's server?** | Not covered | S2 stdio page: dual-era clients probe with `server/discover`; "any other error… the server is legacy. Fall back"; warns "some legacy servers do not validate that a request arrives after `initialize`" | Demo part 4: probe → `-32000` → classified legacy → fallback → `505A Dana Hall`. Modern-only client → deterministic `-32000`. The chapter's strict readiness gate is what makes the failure clean |
| D3 | **Must a server refuse tools before the notification?** | Its server does (a design choice the chapter explains) | S1 only says the client "**SHOULD NOT** send requests other than pings before the server has responded to the `initialize` request"; no rule that the server must reject | Chapter is stricter than S1, not wrong: it describes its own server, not a spec requirement |
| D4 | **Scope** | Tools only. No resources, prompts (as an MCP feature), HTTP transport, OAuth, or tool annotations | S1/S2 cover all of these; S1 schema defines `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` and says they "are **hints**… not guaranteed to provide a faithful description" | The read vs. write question the chapter argues about is exactly what `readOnlyHint` signals; the chapter never names it |
| D5 | **"Authorization" means two things** | A person's / policy's decision ("Compatibility is not authorized") | S1 authorization page: OAuth 2.1 "for HTTP-based transports"; stdio implementations "**SHOULD NOT** follow this specification" | Both correct, different layers — a vocabulary trap |
| D6 | **Named attacks** | Says a misleading description "can steer which tool gets chosen"; no attack names | AI run B: prompt injection in descriptions, path traversal, "rug pull"; IL: "a malicious server can change the tool description after the client has already approved it" | AI's "rug pull" claim checks out against IL. Chapter gives a method (four ledgers, evidence types, sign-off); AI and IL give the attack list |
| D7 | **AI answer vs. current spec** | — | AI run A mentions `ping` and `MCP-Session-Id`; S2 changelog removes both | AI is right for 2025-11-25 and wrong for today, same as the chapter |

## Verdict

*Siddi's words, verbatim (2026-12-13):*

**Most accurate:** The official MCP specification, because it is the authoritative, up-to-date source and covers the complete protocol, including the latest changes.

**Most useful:** Chapter 8, because its four-ledger approach (protocol, capability, permission, and evidence) provides a practical way to evaluate whether an MCP server deserves trust. It is especially useful for learning and security analysis, even though some of its technical information is outdated.

**Tell a classmate:** Chapter 8 is a useful introduction to MCP trust and security, but be careful because its handshake explanation is outdated and the chapter is still marked as an unverified AI draft.
