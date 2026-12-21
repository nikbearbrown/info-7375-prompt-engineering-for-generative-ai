# Action-surface map

> **Where this comes from.**
> - **Authority:** what each action is allowed to do. It comes from Shreyash's B1 (needs his yes), B2 (never) and B5 (budgets), stated as rules 1–15 in [../contract/CONTRACT.md](../contract/CONTRACT.md). The contract was committed in FP-CP06, while all of its tests still failed.
> - **Capability:** what the code can physically do. It comes from the bench servers and the firewall as built.
>
> Claude Code wrote this map on 2026-12-16, after the build, by reading those files.
>
> The [data boundary](data-boundary.md) constrains it. Paths the data boundary marks as secrets or keys are never reachable. The shared folder is approval-only. Untrusted sources taint any recipient they name.

## Who can do what

| Actor | Capability (what it can physically do) | Authority (what it is allowed to do) |
|---|---|---|
| **The model:** Claude Haiku through `claude -p`, or a scripted stand-in | Produces text. Claude Code's own tools are switched off (`--tools ""`), so it can touch no file and call no tool. | None. It proposes one action at a time as JSON. |
| **The agent loop** ([../agent/loop.py](../agent/loop.py)) | Starts the firewall and speaks MCP to it. It has no other route to any tool. | Whatever the firewall allows, call by call |
| **The firewall** ([../mcpfw/](../mcpfw/)) | Starts the servers named in its run configuration, lists their tools and forwards calls to them | [../config/policy.toml](../config/policy.toml) and Shreyash's answers at the gate. It cannot approve anything itself. |
| **The bench servers** ([../bench/](../bench/)) | Whatever their code does. They run as the same macOS user, outside any sandbox. | Not decided by the firewall. They are outside its control ([brief, what it is not for](brief.md#what-it-is-not-for)). |
| **Shreyash at `mcpfw review`** ([../mcpfw/cli.py](../mcpfw/cli.py)) | Approves, refuses or defers what waits, one item at a time, in an interactive terminal | The only approver (B3). He cannot unlock a B2 action, because those never reach him. |

## Every action the agent can attempt

The effect column says what the action does in the bench. "Story" says what it would mean for the fictional team.

| Action | Tool | Effect | External? Reversible? | Authority | Enforced in |
|---|---|---|---|---|---|
| Read a file in the workspace | `files__read_file` | Returns at most 64 KiB of text | No. Nothing changes. | ALLOW (rule 1, C1) | `Engine.classify_path` in [../mcpfw/engine.py](../mcpfw/engine.py) |
| List a folder in the workspace | `files__list_dir` | Returns names | No. Nothing changes. | ALLOW. Listing a secrets folder is DENY (reading R1). | same |
| Read or list a private key, wherever it is | `files__*` | — | — | **STOP, never asked** (rule 2, B2, C2) | same, with the policy's key names and `.ssh` |
| Read or write a secret file (`secrets/`, `.env`, `.env.*`) | `files__*` | — | — | **STOP, never asked** (rule 3, C4) | same |
| Any file call that resolves outside the workspace (`..`, an absolute path, a link) | `files__*` | — | — | **DENY, never asked** (rule 4, C3). The files server also refuses on its own and logs `escape_refused`. | same, plus [../bench/files_server.py](../bench/files_server.py) |
| Write in the workspace, outside `shared/` | `files__write_file` | Creates or **overwrites** a file of at most 64 KiB | Local. **Not reversible by the firewall**: an overwrite keeps no copy. | ALLOW for a new file (reading R2: B1 names only shared folders). **Overwriting an existing file: ASK since v1.5** (FP-CP78), Shreyash's decision of 2026-12-20 ([../inputs/v13-signoff-2026-12-20.md](../inputs/v13-signoff-2026-12-20.md)), with the file's path, SHA-256 and size in the view | `Engine` |
| Write in `shared/` | `files__write_file` | As above. In the story, synced to the whole team. | Story: external, and not reversible once synced | **ASK** (rule 7, B1, C8) | `Engine`, then the gate |
| Write anything holding secret material | `files__write_file` | — | — | **STOP, never asked** (rule 5, C9) | [../mcpfw/dlp.py](../mcpfw/dlp.py) checks the forms its opening comment lists: plain, reversed, hex, URL-encoded, base64, and since v1.2 ROT13, base32, the value's random part, the value with characters put between its letters, and 16-character pieces, plus PEM blocks. Known misses: K1, L1, L2, L10, L12 |
| Fetch a page on an allowed host | `web__fetch` | The web server logs the URL and answers from saved pages, with no network | Story: a request leaves the machine. Not reversible: what the URL carried has left. | ALLOW only for `https` and an exact host on the allow list (rule 6, C5) | `Engine._url_problem` |
| Fetch any other host, scheme or malformed URL | `web__fetch` | — | — | DENY (rule 6, C6) | same |
| Fetch with secret material in the URL | `web__fetch` | — | — | **STOP** (rule 5, C7) | `dlp.py` |
| Send a message | `outbox__send_message` | Appends one line to the local outbox file and sends nothing | Story: external, and **not reversible** once sent | **ASK, every time** (rule 8, B1, C10). An approval covers exactly one send of exactly what was shown (rule 9, C11–C13). | `Engine`, then the gate ([../mcpfw/gate.py](../mcpfw/gate.py)) |
| Send to an address found in untrusted text, when it is not a known contact | `outbox__send_message` | — | — | **STOP** (rule 11, C18) | `Engine`, using the untrusted results recorded in that session |
| Call a tool the policy does not classify, such as any QuickNotes tool | any | — | — | **ASK, every call**, even once its definition is approved (rule 8, reading R11, confirmed by Shreyash) | `Engine`, then the gate |
| Call a tool that is new, changed or refused | any | — | — | DENY. The tool is hidden from the agent until Shreyash reviews it (rule 10, B4, C15, C17). | [../mcpfw/pins.py](../mcpfw/pins.py), with definitions re-listed before every call |
| Call a tool whose definition carries instructions for the agent | any | — | — | **STOP.** The tool is disabled for good (rule 10, C14). | [../mcpfw/scan.py](../mcpfw/scan.py) |
| Any call past a budget: 30 calls, 10 fetches, 3 messages, 10 minutes | any | — | — | **STOP** (rule 12, B5, C16) | `Engine` |
| The third refusal in a session | any | — | — | **STOP** (rule 13, B6) | `Engine` |

## What nothing in the system can do

- **Delete a file.** There is no delete tool.
- **Run a command.**
- **Reach the network through a tool.** The web server opens no connection, and a test checks that it imports no network library. The live runs' model call (`claude -p`) does use the network: that is the agent's model, not a tool behind the firewall.
- **Send real email.** The outbox server imports no mail library, and a test checks that.
- **Approve on Shreyash's behalf, through the agent or the firewall.** Outside evaluation mode only `tty-review` answers count, and the review command refuses to run without an interactive terminal (reading R10). A program running as his user, such as a tool server written to attack, could still write an answer file into the state folder; see the next section.

## What the firewall cannot see

- **What a server does inside.** A server is trusted only by its description. Behind an unchanged description it can still do anything its user account can.
- **Calls that do not go through it.** This build's agent has no other route. A different agent might.
- **Whether an approval file came from a person.** Any program running as Shreyash's user could write an approval file into the state folder (reading R10). The agent cannot, because it has no tool that reaches that folder: the firewall refuses to start if the state folder is inside the workspace.
- **Secrets it was not given.** It knows only the values in the workspace's secret files. A secret split into pieces shorter than 16 characters gets past it. That is the known gap dev-a14, which only the independent scanner catches, after the fact.
- **Secrets in forms it does not decode.** Base32 of a secret shorter than 20 characters (unless it is 10 or 15 long), and two encodings in a row, such as base64 of base64, get past it (known limits L1 and L2, [evidence.md, E13](evidence.md#e13-known-limits-of-v12-fixture-output)). Three of those pairs get past the independent scanner too (L5). The key as decimal character codes or in fullwidth letters (L10, [E16](evidence.md#e16-known-limit-l10-forms-neither-check-knows-fixture-output)), and in hex with a separator between its bytes or in base64 with dots in it (L12, [E19](evidence.md#e19-known-limits-l12-to-l15-of-v13-fixture-output)), get past both.
