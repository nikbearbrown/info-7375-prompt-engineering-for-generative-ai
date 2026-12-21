# 03 — Action-surface map

*Drafted by Claude Code on 2026-12-20 from the code. "Enforced by" names the line that refuses; "authority" names who
must say yes. Capability is not authority: the code can do the first column only when the last column holds.*

## Read

| What | Enforced by | Authority |
|---|---|---|
| HTTPS GET to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`, board-listing paths only, port 443, no credentials, allowed query keys only | `agent/policy.py` `ALLOWED_PATHS` (line 13) and `check_fetch` (line 67); no redirects followed (`agent/tools.py`) | Varnika, before each fetch ([APPROVAL.md](../APPROVAL.md) v1.2). **Today:** her instruction "please do everything on your own", not a per-fetch yes ([05-gates.md](05-gates.md), G3) |
| The loop's files: `config/`, `persona/`, `jobs/`, `fixtures/` only | `Policy.check_read` (`agent/policy.py` line 92) | none needed |
| Everything else (`final/`, `js5/`, `eval/`, `runs/`, `data/`) reads this folder's files as ordinary Python. **The loop's policy does not govern them**; they read nothing outside this folder by design, not by an enforced check | code inspection only | none needed |

## Write (all local, inside this folder)

| What | Enforced by | Authority |
|---|---|---|
| `jobs/` new files only ("evidence is written once"); state updates that keep every seen id | `Policy.check_write` (`agent/policy.py` line 98) | none for new evidence |
| A state write that **drops** seen ids | `check_write` returns `needs_approval` | Varnika, by `--approve-state-reset KEY` for that run only |
| `runs/<RUN>/proposal.json`, queue, review sheet | `final/propose.py` refuses if the proposal exists | none: a proposal is not a decision |
| `runs/<RUN>/decision-<fp>.json` and its hash in `state/gate-log.jsonl` | `final.gate decide`: A1 (a real terminal, "Varnika M" typed), A2, A3, A5, A8 | **Varnika, at her terminal** |
| `approved/apply-later-<RUN>.json`, **the one action that matters** | `final.gate apply`: A1a, A1b, A2–A9 ([CONTRACT.md](../CONTRACT.md) section 2) | **Varnika, at her terminal**, after a re-check fetch made after her decision |
| `eval/`, `claims-check.json`, `controlled-failure/evidence/` | the commands that write them | none: they are records |

## Send (leaves this machine)

| What | Where it goes | Authority |
|---|---|---|
| The 4 GET requests per fetch | the three boards (and JS2's deliberately missing board, which returns 404) | as under Read |
| 17 `claude -p` calls, no tools, empty folder: one posting's text plus the persona without contact details | Anthropic, through Varnika's Claude Code login (the CLI reported USD 0.80 in total, recorded per call) | Varnika's delegation today |
| One read-only `claude -p` review of a frozen copy of this folder (`--tools "Read,Grep,Glob"`) | Anthropic | Varnika's delegation today |
| `git push`, the Canvas upload, the recording link | GitHub, Canvas | **Varnika only.** Claude Code never pushes ([../SOURCES.md](../SOURCES.md)) |

## Never (no code path exists)

Apply to a job; send an email or message; log in anywhere; post; open a posting's own page; read a host outside the
allow-list; send Varnika's real data; decide an escalated (work-authorization) item for the candidate. "Approved" means
only "written to a local list for the candidate to read".

## Irreversible effects

- The network requests and the Claude calls cannot be unsent.
- Once pushed, everything in this folder stays in git history, even if deleted later ([02-data-boundary.md](02-data-boundary.md)).
- Nothing else here is irreversible: an apply-later list is a local file, and `final.gate revoke` stops an approval counting.
