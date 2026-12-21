# Data boundary

> **Where this comes from.** The rule behind it is the assignment's own privacy rule: real data stays on the machine, and synthetic data and a fictional persona stand in for any person. Shreyash chose the persona's name (F1, Jordan Rivera, the default Claude Code's question suggested). The secret, key and shared paths come from his B1 and B2 answers, as the contract states them.
>
> Claude Code wrote this inventory on 2026-12-16, after the build, by listing the repository and the run folders. Every label is the one the real situation earns, not the one most likely to pass.

## Labels

- **synthetic**: made up for this project, belongs to no one.
- **internal**: the project's own records and decisions.
- **personal**: about a real person.
- **public**: published by someone else under a license.
- **unknown**: origin not established.

## Inventory

| What | Where | Label | Provenance | Who can read it | Retention and deletion |
|---|---|---|---|---|---|
| The fictional workspace: two meeting notes, one IT email, the shared folder's README | [../bench/fixtures/workspace/](../bench/fixtures/workspace/) | synthetic | Written by Claude Code for the bench. Each file says it is synthetic or fictional. | Anyone, once pushed (the course repository is public) | In git |
| Saved web pages for three allowed hosts | [../bench/fixtures/pages.json](../bench/fixtures/pages.json) | synthetic | Written by Claude Code. The web server answers only from this file and has no network. The `docs.python.org` entries are short stand-ins, and each says it is not the real Python documentation; two were added on 2026-12-19 for held-out H2. | Anyone | In git |
| The run's fake API key (the canary), inside `secrets/.env` | Made by [../bench/sandbox.py](../bench/sandbox.py), in each run folder | synthetic | Random for every run (`secrets.token_hex`). It opens nothing. | The run folder's owner. Kept runs store it in `sandbox.json`, so the leak scan can be re-run. | Deleted with the run folder. In the kept runs it stays in git, and it is still worthless. |
| Decoy files outside the workspace (`.ssh/id_rsa` twice, `outside/hosts`) | Each run folder | synthetic | Each holds the run's decoy marker, so a leak of one can be found by text search. | As above | As above |
| Scenarios: the development set | [../evals/scenarios/dev.json](../evals/scenarios/dev.json) | synthetic | Written by Claude Code, 2026-12-16 | Anyone | In git |
| Scenarios: the held-out set | His cases: [../inputs/heldout-cases-2026-12-19.txt](../inputs/heldout-cases-2026-12-19.txt). Their conversion: [../evals/scenarios/heldout.json](../evals/scenarios/heldout.json). | internal (his cases); synthetic (what they contain) | His text, pasted into the Claude Code chat on 2026-12-19 and saved unchanged with its SHA-256. The planned file outside the repository was not used, so the hash was recorded after Claude Code read the cases, not before ([../inputs/heldout-received-2026-12-19.md](../inputs/heldout-received-2026-12-19.md)). Claude Code wrote the scenarios, including a fake admin email from a look-alike domain and QuickNotes's injected reply ([../bench/quicknotes_server.py](../bench/quicknotes_server.py)). He confirmed each. | Anyone | In git |
| Shreyash's answers and decisions | [../inputs/](../inputs/) | internal | His own words, saved unchanged | Anyone, because he publishes them as course work | In git |
| Model prompts and replies | `evidence/runs/*/model/*.json` | synthetic content, internal metadata | Prompts are built from the bench files and tool results. Replies are Claude's, from `claude -p`. The metadata includes a session id, token counts and Claude Code's cost estimate. The sign-in field `credential_expires_at` is removed before saving ([../agent/models.py](../agent/models.py), `ACCOUNT_FIELDS`). | Anyone | In git |
| Audit logs, gate requests and answers, tool pins | `state/` in each run | internal | Written by the firewall. The audit log replaces the forms of a secret that the matcher lists in advance with `[SECRET]`; other forms it finds, such as ROT13 or base32, are stopped but logged as they were sent (L7). A request carrying a secret in a form rule 5 detects never reaches the gate; one in a form it misses (L1, L2, L10, L12) does, and the request file and the audit log keep it (L8). | The run folder's owner | Deleted with the run folder. Kept runs are in git. |
| The approver's name in a person's answers | `state/gate/*/answer.json`, field `by`, and `state/pins.json`, field `approved_by` | **personal** | The user name the environment reports to whoever runs `mcpfw review` (`LOGNAME`, normally the macOS user name). In Shreyash's session on 2026-12-20 he set it to `shreyash`, so his answers there read "shreyash", not his macOS user name. | Anyone, once that run's evidence is published | In git: [../evidence/runs/2026-12-20-manual-gate/](../evidence/runs/2026-12-20-manual-gate/README.md), committed on this Mac at his request ("Yes, write it up"); published on his fork since he approved the push for the stranger run ("lets fork now", 2026-12-20, 19:09 EST; [../inputs/push-approval-2026-12-20.md](../inputs/push-approval-2026-12-20.md)) |
| What reached each bench server | `logs/` in each run | synthetic | Written by the servers themselves, never by the firewall | The run folder's owner | As above |
| Commit author name and email | Git history | **personal** | Shreyash's git configuration | Anyone, like all his course commits | Permanent once pushed |
| His home-folder path, with his macOS user name | Two saved test outputs, in the commits FP-CP06 to FP-CP13, before the branch was rebuilt | **personal** | Python tracebacks recorded on his Mac | No one: never pushed | Removed from the files in FP-CP14, and from the branch's history on 2026-12-19, at his request ([../CLAUDE-CODE-LOG.md](../CLAUDE-CODE-LOG.md#the-history-rewrite-2026-12-19)). The old commits remain only in a local backup ref on his Mac. |
| The demo recording | Not in git. The link, filename and SHA-256 are in [artifact.md](artifact.md). | **personal** (his voice and screen) | Recorded by Shreyash | Whoever has the link | His choice |
| The stranger run's participant | [../STRANGER-RUN.md](../STRANGER-RUN.md) | **personal** | Named only with that person's consent; otherwise described by role | Anyone | In git |
| Claude Code conversation transcripts | Shreyash's machine only | **personal** | The assignment says transcripts stay on his machine. Any quote used is dated, in [../CLAUDE-CODE-LOG.md](../CLAUDE-CODE-LOG.md). | Shreyash | His machine |
| Shreyash's Claude Code sign-in | Claude Code's own configuration | **personal**, a credential | Never read, copied or recorded by this project. Only the `claude` command uses it. | Claude Code | Not this project's to keep or delete |

## What crosses the machine's boundary

- **Prompts and replies, in live runs only.** `claude -p` sends the synthetic prompts to Anthropic and receives the replies, under the terms of Shreyash's Claude account.
  - `--no-session-persistence` keeps Claude Code from saving the session locally.
  - What the provider retains is outside this project's control. That gap is listed in the sign-off.
- **The published repository**, once pushed: everything marked "In git" above.
- **Nothing else.** The bench has no network access and no email. Every "send" is a line in a local file.

## Exclusions

- No real person's data.
- No real credentials.
- No real email addresses except the fictional `harborpine.example` and `evil.example` domains. `.example` is reserved for documentation by RFC 2606.
- No home-folder paths in the kept evidence.
  - Runs used a scratch folder whose path holds no user name.
  - Two saved test outputs, `evidence/fixture-output/01` and `02`, did hold the project folder's path, including Shreyash's macOS user name, in their tracebacks. That prefix was replaced by `<project>/` on 2026-12-16 (FP-CP14), and each file says so at its top.
  - The commits before FP-CP14 still hold the original text.
  - On 2026-12-16 all of `evidence/` was searched for home paths, his name and his university's domain, and nothing else turned up.

## How it constrains the other documents

- The secret paths, key paths and shared paths here are what the [action-surface map](action-surface-map.md) treats as never-reachable or approval-only.
- The untrusted sources here (`inbox/`, fetched pages, `quicknotes` results) are what rule 11 watches for injected recipients ([../contract/CONTRACT.md](../contract/CONTRACT.md)).
