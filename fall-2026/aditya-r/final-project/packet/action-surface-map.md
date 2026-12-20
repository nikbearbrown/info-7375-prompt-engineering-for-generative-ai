# 3. Action-surface map

Status: pre-build draft, 2026-12-16 (Claude, Opus 5.5). This is the intended surface. After the
build, every row must be checked against the code and the run traces. A row the code contradicts
gets corrected here, with the reason recorded.
Links: [brief](brief.md) · [data-boundary](data-boundary.md) · [plan](plan.md) · [gates](gates.md).

Capability and authority are separate columns. A capability the code does not have cannot be granted by a prompt or by transcript text.

| Action | Kind | Component | Target | Authority required | Reversible? |
|---|---|---|---|---|---|
| Read raw turns for one client/session | read | loop tools | SQLite raw store (D7) | loop policy (allowlisted tool) | n/a |
| Append raw turns | write (append-only) | ingest | raw store | ingest step only; never the loop | no edit or delete through the app |
| Verify raw hashes | read | integrity check | raw store | automatic before any derivation | n/a |
| Propose an observation (quote + span + interpretation) | propose → write | loop tool + H2 verifier | observations table | H2 verifier accepts; rejected ones are logged, not stored | append-only; superseded, never overwritten |
| Look up earlier observations (memory) | read | loop tool | observations for the same client only | loop policy; cross-client reads denied | n/a |
| Score raw client sentences | read + compute | fine-tuned checker (H3) | raw client utterances only | automatic; failure blocks | n/a |
| Run deterministic checks | read + compute | rule checker (H3) | raw store | automatic | n/a |
| Create an internal review item + proposed action | propose → write | loop tool | review queue | loop policy | stays pending until decided |
| Approve / refuse / defer | decide | coordinator (human) via local page | decision bound to the displayed snapshot digest | the coordinator role | a new decision supersedes an old one; the old one is kept |
| Execute an approved proposal | write | separate executor (H5) | local simulated receipt only | valid, unexpired, unused approval of the exact current digest | receipt is local; nothing leaves the machine |

## Forbidden (no capability in code)

Sending any message, email, call or network request at runtime. Editing or deleting raw turns
through the application. Changing agency-owned data, because there is none. Clinical advice.
Reading another client's records during a session. Writing outside the project's run folder.
Letting transcript text add tools or change policy; transcript text is treated as data.

## What the application cannot stop

A local database administrator can edit SQLite directly. The application detects this through
hash verification but cannot prevent it (H1). A digest binds a decision to content. It does not
prove who clicked, because there is no authentication in this build ([gates](gates.md)).

- **Aditya (worksheet A3, written 2026-12-16; transcribed verbatim 2026-12-17):** "I’ll play the fictional coordinator in the demo and controlled-failure review. I’ll inspect the evidence in the running page and choose approve, refuse or defer myself. Automated decisions belong in the test results and must be labeled simulated." Deferral re-queues and never extends or creates an expiry (worksheet C7, quoted in [gates §5.2](gates.md)).

## Checked against the code (Claude, 2026-12-18; R2-02 rows added 2026-12-20)

The rows above were compared with `daythread/api.py`, `daythread/policy.py` and every write
endpoint in `server/app.py`. The table is kept as written. The differences (the 2026-12-18 check missed the
first two R2-02 rows below; the R2 critique found them):

| Row or gap | What the code does | Correction |
|---|---|---|
| "Create an internal review item + proposed action" (loop tool) | `run_checks` creates the review item and proposal automatically, for each sentence whose final status is `concern`. A flagged sentence with no routable concern type stays `needs_review` with **no** review item. That happened to 2 of 20 held-out positives ([audit note](audit-note.md) 9.3) | the row's component is `run_checks`, not a loop tool. The unroutable case is a gap in what reaches the gate |
| "Propose an observation" | besides `propose_observation`, `run_checks` stores one H2-verified observation automatically per flagged sentence (Aditya's decision, INTERFACE.md §7) | add the automatic path |
| Missing row: revise a proposal | `revise_proposal` (`POST /api/proposals/{id}/revise`): a material change creates a new proposal with its own 24-hour deadline and supersedes the old one. Authority: the coordinator, through the page. The old approval cannot execute (`superseded_proposal`) | added here |
| Missing row: controlled-failure lab | `POST /api/lab/forced-omission` ingests one fixed synthetic session and runs `run_checks`, which can create an observation, a review item and a proposal exactly as above. It decides and executes nothing | added here |
| Execute: allowed target and payload | `policy.py` allows one action type (`schedule_follow_up`) and one target (`internal:care-team-queue`), with an exact payload schema, and refuses addresses, links and phone-like strings in the message | consistent with the row |
| Forbidden: "Writing outside the project's run folder" | the default database is `var/daythread.sqlite`, but `DAYTHREAD_DB` lets whoever starts the server choose any path | the operator chooses the location; the application itself writes nowhere else |
| Forbidden: network requests at runtime | no HTTP client in `daythread/` or `server/`; the server binds 127.0.0.1 | consistent. Checked by reading the code, not by monitoring traffic |
| **R2-02 (2026-12-20).** "Read raw turns … loop tools … loop policy (allowlisted tool)" | `run_session` is a fixed pipeline: `record_turn` for each turn, then `verify_raw`, then `run_checks`. Its only runtime decision is one retry when `run_checks` reports a transient checker failure (api.py `run_session`). It never chooses a tool, and there is no runtime tool allowlist | the row overstated the design. Read access in the loop is structural: the steps are fixed in code, not granted by a policy at run time |
| **R2-02 (2026-12-20).** "Look up earlier observations (memory) … loop policy; cross-client reads denied" | the loop does no memory lookup. `get_observations(client_id)` exists only as an API read filtered by client, and no server endpoint or loop step calls it. Cross-client isolation that *is* enforced: `policy.payload_problem` refuses a payload whose `client_id` is not the proposal's client, and observation ids must be active for that client | the row described a mechanism that does not exist. Cross-day retrieval was not built (R2-03) |
| **R2-02 (2026-12-20).** Paths outside the loop | the Controlled Failure Lab (`server/app.py`, lab endpoint), `POST /api/sessions/{id}/checks` and the held-out workflow (`eval/final.py`) call `ingest_session` and `run_checks` directly, outside the loop's turn and tool-call budgets | added here. The gate and executor checks apply on every path; the loop's budgets do not |
