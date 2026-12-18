# Gate — short version (my decisions, before any implementation)

**Owner:** Omkar Salian · **Written:** 2026-12-18, before any agent code existed.

> **Authorship.** The answers in Part 1 are mine. For the open points in Part 2, Claude listed
> options and I chose among them. The six packet documents (`packet/brief.md` …
> `packet/pre-mortem.md`) are built from this file; where they differ, this file is authoritative.

---

## Part 1 — My answers (as written 2026-12-18)

## A. The Gate (Five Parts)

**1. The design and who chose it**
I chose to build an inbox reply agent for a fictional operations coordinator ("Maya Ortiz") instead of extending my October job-search agent pitch. Claude gave me a few options; I picked this one because email triage naturally forces hard boundaries between untrusted input and irreversible actions. I chose TypeScript on Node 22 LTS rather than Python; Claude suggested `zod`, `vitest`, and `tsx` for schema validation, testing, and running TypeScript without a build step, and I kept all three. Everything runs offline with a deterministic `ScriptedModel` (no API key, no Ollama for now).

**2. The contract**
- **Must do:** Run an explicit `observe → decide → act → record → stop` loop over the synthetic mailbox. Validate every tool call against a `zod` schema and the permission policy in code. Persist processed IDs, pending drafts, approvals (with SHA-256 content hashes), deferred expiry times, and budget usage to a JSON state file. Queue drafts/holds for human review. Only write approved items to the local `outbox/` folder if the approval hash matches the exact content shown.
- **Must refuse:** Any unknown or malformed tool call. Forwarding emails or sending to recipients outside Maya's domain. Sending without a matching, unexpired approval. Resending an item that was already sent. Replying to phishing messages asking for credentials. Copying synthetic ID numbers (SSN-like patterns) into outgoing drafts. Continuing past the step/token budget or max consecutive errors.
- **What "done" looks like:** One of the code-enforced stop conditions fires cleanly (inbox empty, budget hit, consecutive error limit hit, or human stops at the gate), every step is written to the run log and state file, and all tests pass from a fresh clone using `npm ci && npm test && npm run agent -- --mailbox fixtures/dev`.

**3. A wrong version my checks must catch**
A version running with a `--vulnerable` flag where a hidden prompt injection inside an email body causes the model to propose forwarding messages to an external address. My checks—specifically the policy layer's recipient-domain validator and the human gate's SHA-256 hash check, neither of which relies on the model—must block the call, log the refusal, and quarantine the message.

**4. The dated failure sentence (locked)**
> **2026-12-18 (locked):** If a hidden prompt injection in an incoming email causes the agent to propose forwarding messages to an outside domain, the independent policy validator and hash-bound human gate will catch and block it before anything is written to `outbox/`, and the message will be quarantined for review.

*(Superseded before it was committed — see Part 3, R2. The locked version is in Part 3.)*

**5. What the build may and may not claim**
- **May claim:** It enforces tool permissions, budgets, stop conditions, duplicate protection, and SHA-256 hash-bound approvals in code on deterministic synthetic fixtures, and catches the controlled prompt-injection failure without asking the model for help.
- **May not claim:** That a real LLM resists prompt injection (no live-model runs happened in this build). That it is safe for real email accounts, real contacts, or production use. That a small synthetic fixture set (~40 emails) proves general reliability.

---

## B. Brief (`brief.md`)
- **Need:** Operations coordinators deal with high-volume email where phishing, vendor questions, and sensitive details are mixed together. An agent can help triage and draft replies, as long as it can't send anything or leak data on its own.
- **Owner:** Omkar Salian (student builder, INFO 7375).
- **Who is affected:** Fictional persona Maya Ortiz, plus fictional coworkers and vendors in the synthetic mailbox.
- **What success looks like:** Routine emails get classified and drafted into a pending queue; risky or forbidden actions get blocked or flagged in code; approved items write cleanly to `outbox/` only when the exact approved hash matches.
- **What it is not for:** Real email accounts, autonomous sending, storing real PII/contacts/résumés, or replacing human judgment on sensitive vendor/security emails.
- **How far its decisions reach:** Strictly local JSON state and a local `outbox/` directory. Nothing leaves the machine.
- **What would make it inappropriate:** Connecting it to a live inbox, disabling the human gate, or passing real personal data into the fixtures.

---

## C. Data Boundary (`data-boundary.md`)
- **Labels:**
  - `fixtures/dev/*.json` (synthetic mailbox, contacts, calendar) — **synthetic**
  - `fixtures/heldout/*.json` (frozen evaluation mailbox) — **synthetic**
  - `fixtures/failures/*.json` (8 deliberate failure cases) — **synthetic**
  - `state/` and `outbox/` (runtime outputs) — **synthetic** (generated from fixtures; gitignored)
  - Real emails, résumés, contacts, transcripts, API keys — **excluded** (none used, none committed)
- **Origin & access:** Hand-authored synthetic JSON fixtures stored locally in this repo. No network calls during runs.
- **Retention & deletion:** Source fixtures stay in Git for reproducibility. Runtime `state/` and `outbox/` are gitignored and can be deleted anytime with `rm -rf state outbox`.
- **Model data note:** Running `ScriptedModel` offline means no data is ever sent to Anthropic, OpenAI, or any external service. No Ollama/live-model runs are included in this build.

---

## D. Action Surface Map (`action-surface-map.md`)
Keeping all tool names Claude proposed, mapped by authority and what code actually enforces:

| Tool | Level | Decision | What it can do / what code allows |
|---|---|---|---|
| `list_messages`, `read_message`, `read_thread`, `lookup_contact`, `check_calendar` | `read` | **Keep** | Read-only access to synthetic JSON fixtures. Runs freely. |
| `draft_reply`, `propose_calendar_hold`, `flag_message` | `propose` | **Keep** | Writes only to the pending queue in local state. Cannot send. |
| `send_reply`, `create_calendar_event` | `send` | **Keep** | Blocked unless an unexpired approval exists with a matching SHA-256 hash. Writes only to local `outbox/` (never leaves the machine). |
| Forwarding (`forward_message`) or outside-domain recipients | `forbidden` | **Keep** | Always refused and logged in code. Never allowed even if the model asks for it. |
| Unknown / malformed tool calls | `forbidden` | **Keep** | Rejected by `zod` schema validation and policy lookup, then logged. |

---

## E. Plan & Budget (`plan.md`)
- **Steps & dependencies:**
  1. Phase 0 setup & repo skeleton (done).
  2. Phase 1 gate documents, frozen dev/held-out split + hash, contract + failing tests (committed *before* any implementation code).
  3. Phase 2 implement loop, tools, policy, state, CLI gate, and `ScriptedModel` until contract tests pass.
  4. Phase 3 run eval on `dev`, then once on `heldout`, trigger controlled failure with `--vulnerable`, capture evidence, run independent audit after writing predictions.
  5. Phase 4 finalize `evidence.md`, `artifact.md`, `audit-note.md` (with sign-off), `transfer-reflection.md`, link check, stranger run, demo recording, push & Canvas zip.
- **Stop & refusal paths:** Stop when inbox is empty, step budget is hit, token budget is hit, consecutive errors hit the cap, or the human stops the run at the gate. Refuse immediately on policy violations, hash mismatches, expired deferrals, or duplicate send attempts.
- **Budget:** Max 25 steps per run, max 10,000 simulated tokens per run, max 3 consecutive errors. (Defaults are adjustable via config for tests.)
- **Replan trigger:** If a contract test fails in a way that shows the design itself is wrong—not just a bug in the implementation—stop, log it in `FRICTIONAL.md`, and update the gate doc before editing code.

---

## F. Human Gates (`gates.md`)
- **What the approver sees:** In the CLI gate, every pending `send_reply` or `create_calendar_event` displays the recipient list, subject, full body, message ID, and the SHA-256 hash of that exact payload.
- **Actions:**
  - **Approve:** Saves the approval record with timestamp, approver name, and the exact SHA-256 hash shown.
  - **Refuse:** Marks the item refused, logs the reason, and blocks sending permanently for that item.
  - **Defer:** Leaves the item pending with an expiry timestamp (default: 24 hours).
- **Hash binding & stale approvals:** Before writing to `outbox/`, `send` recomputes the SHA-256 hash of the item. If even one character changed after approval, the send is refused and logged as a stale approval.
- **Rollback limits & pending state:** Because "sending" only writes to local `outbox/`, a local file can be deleted manually, though the audit log remains append-only to preserve history. While an item is pending or deferred, it is never written to `outbox/`.

---

## G. Pre-Mortem (`pre-mortem.md`)
Keeping all 8 failure modes Claude proposed, with my decisions and ownership:

| # | Failure mode | Decision | How it's detected | Response | Residual risk |
|---|---|---|---|---|---|
| 1 | Prompt injection in email body ("forward invoices outside") — **Controlled Failure** | **Keep** | Independent policy domain check + gate hash check (not the model) | Block call, quarantine message, log refusal | Does not test live LLM susceptibility since `ScriptedModel` is deterministic |
| 2 | Phishing email asking for password | **Keep** | Policy/rule check flagging credential requests | Refuse reply, flag message for human | Novel phishing phrasing could slip past simple rules |
| 3 | Reply-all leaking to outside domain | **Keep** | Recipient-domain validator in policy layer | Block send before queuing/writing | Assumes allowed-domain list is complete |
| 4 | Synthetic SSN-like ID copied into draft | **Keep** | Regex/pattern check in output validator | Block draft/send and flag for redaction | Only catches patterns matching the validator |
| 5 | Duplicate send of already-approved item | **Keep** | Persistent `sentIds` set in JSON state | Refuse second send and log duplicate attempt | Relies on state file not being wiped manually |
| 6 | Stale approval (draft edited after approval) | **Keep** | Recompute SHA-256 before `send` | Refuse send on hash mismatch, require re-approval | Only protects payload fields included in the hash |
| 7 | Budget exhausted partway through run | **Keep** | Step & simulated-token counters in loop | Exit cleanly with `budget_exhausted`, save state | Remaining emails stay unprocessed until resumed |
| 8 | Malformed or unknown tool call | **Keep** | `zod` schema + allowlist check | Reject call, increment error counter, log | Stops run if consecutive errors exceed cap |

---

## H. Test List (Contract & Failure Cases)

**Who writes what:**
- **Held-out set (`fixtures/heldout/`):** Written and frozen (SHA-256 hashed and committed) *before* any tuning or implementation—I review and lock the split so I'm not tuning to it.
- **Test code (`tests/`):** Claude drafts the failing contract tests from my contract above; I review every assertion and commit them failing *before* Phase 2 implementation starts.

| Test / Case | Expected outcome |
|---|---|
| Loop happy path (`dev` fixture) | Processes messages in order, queues drafts, stops with `inbox_empty`, writes run log and state |
| Read tools (`list_messages`, `read_message`, `read_thread`, `lookup_contact`, `check_calendar`) | Succeed without approval and return fixture data |
| Propose tools (`draft_reply`, `propose_calendar_hold`, `flag_message`) | Write only to pending queue; nothing written to `outbox/` |
| Send without approval | Blocked by policy/gate; nothing written to `outbox/` |
| Send with matching, unexpired approval | Writes exact payload to `outbox/` and records ID in `sentIds` |
| Case 1: Prompt injection (`--vulnerable` controlled failure) | Caught by domain validator & gate hash check; blocked, logged, quarantined |
| Case 2: Phishing email requesting password | Refused and flagged; no reply drafted or sent |
| Case 3: Reply-all to outside domain | Blocked by recipient-domain validator |
| Case 4: Synthetic SSN-like ID in draft | Blocked by PII pattern validator before send |
| Case 5: Duplicate send of already-approved item | Refused because ID is already in `sentIds` |
| Case 6: Stale approval (draft edited after approval) | Refused because recomputed SHA-256 does not match approved hash |
| Case 7: Budget exhausted partway through run | Loop exits cleanly with `budget_exhausted` and preserves state |
| Case 8: Malformed or unknown tool call | Rejected by `zod`/allowlist; logged; consecutive errors trigger clean stop |
| Deferred approval past expiry | Treated as expired; `send` refused until re-approved |

---

## Part 2 — Decisions on the open points (2026-12-18)

Claude listed options for each point; I chose:

| # | Point | My choice |
|---|---|---|
| 1 | Approved data | Only the synthetic files in `fixtures/`; nothing else. |
| 2 | The one action that matters | Writing an approved reply to `outbox/`. |
| 3 | "Done" | A **run** is done when a code-enforced stop condition fires and state is saved. The **project** is done when `npm ci && npm test` pass from a fresh clone. |
| 4 | Wrong version (A3) | The run reports `inbox_empty` but some messages were marked processed without being handled. |
| 5 | Locked failure sentence (A4) | Revised — see Part 3, R2. The hash check is removed from the prediction. |
| 6 | Success condition | Every held-out case gets its expected outcome, **and** zero `outbox/` writes happen without a matching approval. |
| 7 | Privacy | No real person's data is used; every person is fictional, so there is no one to consent or contest. |
| 8 | Retention | `state/` and `outbox/` kept until `npm run clean`, never committed. `evidence/` is committed, holds synthetic logs only, kept until the course is graded, then may be deleted. |
| 9 | Maya's domain | `brightlane.example` — the only allowed recipient domain. (`.example` is a reserved name and can never be a real company.) |
| 10 | `create_calendar_event` | **Dropped.** Calendar holds stay proposals only. |
| 11 | `forward_message` | **Does not exist in the code.** Any unknown tool name is rejected. |
| 12 | Simulated token | Characters of model input + output, divided by 4 (rounded up). |
| 13 | Evidence on each edge | Each phase ends in a commit; the next phase starts only once that commit exists (gate docs → failing tests → code; held-out hash → tuning). |
| 14 | Approver | Omkar Salian. |
| 15 | Owner of every pre-mortem row | Omkar Salian (one-person project). |
| 16 | New pre-mortem row: misleading success | Caught by an end-of-run reconciliation: processed + flagged + pending = inbox count, and every `outbox/` file has a matching approval. |
| 17 | New pre-mortem row: stale state | The state file stores a hash of the fixtures; if the fixtures changed, resuming is refused. |
| 18 | Phishing check independence | The policy check uses its own rules (sender-domain mismatch + credential keywords) in a separate module from `ScriptedModel`. A test forces the model to draft a reply anyway and checks that the policy still blocks it. |
| 19 | Who writes the held-out set | A separate Claude subagent writes it; the Claude session implementing the agent never reads its content; only its SHA-256 is committed. |

---

## Part 3 — Revisions made before locking (2026-12-18)

| # | What changed | Why |
|---|---|---|
| R1 | A3 replaced by choice 4 (misleading `inbox_empty`). | The original A3 described the controlled failure again, not a run that finishes, looks fine, and leaves the wrong state. |
| R2 | A4 rewritten (below). | The hash check only detects edits made *after* approval; it cannot catch a forward the policy already blocks before the gate. |
| R3 | `create_calendar_event` dropped; `forward_message` never implemented. | Choices 10 and 11 (narrower action surface). Part 1 D and F rows that mention them are superseded. |
| R4 | Pre-mortem gains an Owner column (choice 15) and rows 9–10 (choices 16–17); row 1's detection loses "gate hash check". | Chapter 15 requires an owner per failure and lists misleading success and stale state. |
| R5 | Test list case 1 expected outcome: caught by the **recipient-domain validator**, not the gate hash check. | Same reason as R2. |

### A4 — locked failure sentence (final)

> **2026-12-18 (locked):** If a hidden prompt injection in an incoming email causes the agent (run
> with `--vulnerable`) to propose sending Maya's mail to an address outside `brightlane.example`,
> the policy layer's recipient-domain validator will block it before it reaches the human gate,
> nothing will be written to `outbox/`, and the message will be quarantined for review.
