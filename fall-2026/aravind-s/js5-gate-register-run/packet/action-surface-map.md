# Action-surface map: what the workflow can do, and what it is allowed to do

Written 2026-12-08, before the supervised run (JS5), from the code's permission checks,
[GATE.md](../GATE.md), [APPROVAL.md](../APPROVAL.md) and [REGISTER.md](../REGISTER.md); I read and approved it on
2026-12-08 ("Yes, commit"); *updated 2026-12-09* (`8b26d34`): `propose`'s limit, 3 postings since APPROVAL.md 1.3. **Capability** is what the software or person could technically do; **authority** is what the rules
allow, and who allows it. Every action is bounded by the [data boundary](data-boundary.md): no source or destination
outside it exists for the agent.

## The agent (`python3 -m job_agent`)

| Action | Kind | Capability | Authority | External? | Reversible? |
|---|---|---|---|---|---|
| fetch a board (`search --worker W1/W2`, `run`, and `use`'s fresh fetch) | read | HTTPS GET to three hosts, built from one template per system; enforced in code | GATE.md: GET only, three hosts, at most 10 requests and 5 boards a run, no retry beyond one | yes: each board sees the request (IP address and time) | the request cannot be taken back; it changes nothing on the board |
| save answers, state and traces | write | files under `runs/` and `state/` only (`policy.Files`) | GATE.md | no | yes, locally; not once committed |
| filter and score postings | propose | local code reading FILTER.md's rules | FILTER.md (mine) | no | yes |
| ask Claude to judge a posting (`run` only) | read and propose | up to 20 calls a run through the Claude Code CLI; the posting's text goes to Anthropic | GATE.md's Claude budget; public posting text only | yes: Anthropic | no; the JS5 supervised run uses `search` and the gate, which make no Claude calls |
| `propose` | propose | writes a new proposal folder under `js5/approvals/` | APPROVAL.md Section 2: at most 3 postings (1.3; 5 before), bound by a fingerprint | no | yes; a proposal is never overwritten |
| `review` | write | writes REVIEW.md and the confirmation code | APPROVAL.md Section 3 | no | yes |
| `decide` | write | records my decision once | **only me**, with the confirmation code (rule 2) | no | a decision is never edited; I can revoke it unused |
| `use` | write | fetches the boards again, then writes one new queue version under `js5/queue/` | **only with my valid yes**, used once, within 24 hours, and only if nothing in rule 3 changed (Section 4) | the fresh fetch, as above | partial: a later version replaces it and the file can be deleted; a person who already applied by hand cannot be undone |
| `revoke` | write | closes an unused decision | **only me**, with a reason (rule 2, Section 5) | no | no: a revoked decision stays closed |
| `gate-status` | read | prints the waiting list and the counts | anyone at this laptop | no | yes |
| send, email, message, apply, log in, open a posting link | send or publish | **none**: no code path exists for any of them | GATE.md's never-list forbids them | | |
| the MCP server (JS3) | read | one tool, `score_posting`, over stdio; scores a posting from saved answers | the caller on this laptop | no | yes |

## Outside the agent

| Actor | Capability | Authority | External? | Reversible? |
|---|---|---|---|---|
| the daily digest (private mode, a scheduled task) | runs once a day at about 8:12 AM ET; fetches boards and writes a digest to my private folder | my standing OK for one run a day; I pause it in Scheduled tasks (REGISTER.md, Owners) | yes: the boards see the requests | the digest files can be deleted |
| Claude Code | runs shell commands, reads and edits files, commits, can push and open pull requests | commits for JS5 build steps under my standing OK; **pushes, pull requests and Canvas uploads only at my explicit word**; never my private data into the repo | yes: conversations go to Anthropic; a push publishes to GitHub | a commit can be reverted; a push cannot be unpublished |
| me | everything above | the owner | | |

## What is external or irreversible

- **External:** board requests (the boards see them), Claude calls in `run` (Anthropic), Claude Code's conversations
  (Anthropic), pushes (GitHub, public), uploads (Canvas).
- **Irreversible:** a push (copies may already exist), a Canvas submission, a revocation, and anything a person does
  by hand from the queue.
- **Never possible for the agent:** contacting a person, submitting anything, or reaching any host but the three.
