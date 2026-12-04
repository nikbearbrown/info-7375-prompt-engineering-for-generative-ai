# JS5 — Action-Surface Map

**Drafted by Claude Code from code inspection; reviewed by Swathi.**

**Inspected:** December 4, 2026, at commit `8dd2f7b4`. Files: every tracked Python file in this folder, i.e. `agent/gate.py`, `agent/filter_adapter.py`, `agent/__init__.py`, `agent/js3/` (`job_filter.py`, `parsers.py`, `rule.py`, `descriptions.py`, `__init__.py`), `evidence/runs/c5-controlled-failure/run.py` and `tests/`. For the earlier live access, JS4 at `07bf7f9a` (`agent/run.py`, `agent/policy.py`, `agent/liveness.py`, `evidence/runs/c7-live-2026-11-28/report.json`). The method was reading imports and searching for network, process, file-write and delete calls; nothing was executed for this map.

## 1. Summary

- **Send or publish:** nothing. No JS5 module can send, post, email, message, log in or publish.
- **Network:** none in JS5. No JS5 module imports `urllib`, `http.client`, `smtplib` or `subprocess`. `socket` is imported only to block it: `tests/_support.py` `block_network` patches `connect`, `connect_ex` and `sendto`, and the tests and the C5 run call it. (`run.py` also imports `socket` without using it, left over from its first version.)
- **Live GET requests** existed only in JS4's single November 28 run (`c7-live-2026-11-28`): 8 GET requests to `boards-api.greenhouse.io`, 0 to `api.ashbyhq.com` (`report.json` `requests`). JS5 made no new requests (REGISTER.md section 1).
- **Writes:** local files only, all inside this project or a test's temporary folder.
- **Irreversible effects:** none in the workflow code. Section 5 lists one effect outside it.

## 2. What the workflow can do (capability)

| Action | Kind | Where in the code | Effect | External? | Irreversible? |
|---|---|---|---|---|---|
| Read a saved run record or fixture | read | the caller passes it in as data; `tests/_support.py` `load_run_record`, `load_fixture` | none | no | no |
| Read the local November 28 raw Stripe listing | read | `tests/test_evaluation_set.py` `Case12DescriptionTests` (skips if the file is absent) | none | no | no |
| Check for a `PAUSED` file | read | `gate.s0_check` (`PAUSED` exists → status `paused_by_owner`, 0 postings processed) | none | no | no |
| Evaluate postings (verdict, score, R1–R7) | compute | `filter_adapter.evaluate`, `agent/js3/job_filter.py` | in memory | no | no |
| Build a proposal and its SHA-256 fingerprint | propose | `gate.build_proposal`, `gate.fingerprint` | in memory | no | no |
| Decide REFUSE / ESCALATE / DEFER / APPROVABLE | propose | `gate.decide` | in memory | no | no |
| Plan a review session (5 items, rest deferred) | propose | `gate.plan_review_session`, `gate.order_queue` | in memory; nothing saved | no | no |
| Produce an approval, refusal, deferral, escalation or revocation event | propose / record | `gate.approve`, `gate.revoke`, `gate.record_escalation_response` | returns an event dictionary | no | no |
| Append an event to an audit log | write | `gate.AuditLog.append` (opens the given path in append mode) | one JSON line in a local file | no | no (a local file the owner can delete) |
| Write the C5 evidence | write | `evidence/runs/c5-controlled-failure/run.py` (`mkdir` with `exist_ok=False`, then `report.json`, `report.md`, `audit.jsonl`) | local files; refuses to run if the folder exists | no | no |
| Write temporary test files | write | tests using `tempfile.TemporaryDirectory` | removed when each test ends | no | no |

**Not present:** sending, posting, emailing, messaging, logging in, deleting files, running other programs, or opening a browser. `agent/js3/rule.py` `judge` imports a `persona` module only when called without targets; nothing in JS5 calls it, and that module is not in JS5.

## 3. Who may approve (authority)

| Role | Capability | Authority |
|---|---|---|
| Swathi (project owner) | Can call any function above | **The only approver** (APPROVAL.md 2.2; README decision 1). Only she can revoke (decision 10), and only she authorizes removing `PAUSED` (REGISTER.md section 2). |
| Claude Code | Can run the code, tests and C5 script, and write the files above | None. It can prepare proposals, run checks and explain results, but cannot approve (APPROVAL.md 2.2). |
| Claude Chat | No access to this code | None (APPROVAL.md 2.2). |
| The agent (the gate and filter) | Everything in section 2 | None: it never approves automatically (APPROVAL.md 6.1). |
| Qualified reviewer (immigration adviser or international student office) | Their response can be recorded with `record_escalation_response` | Advises on escalations only; the owner then decides whether to create a revised proposal (APPROVAL.md 4; README decision 11). |

**Gap between capability and authority:** `gate.approve` checks the approver *string* against `OWNER`; it cannot verify who called it (CLAIM-EVIDENCE.md claim 6). Anyone able to run the code can type the owner string. The authority rule is therefore enforced by process, not by the code.

**What an approval does:** it only marks the exact shortlist as reviewed (APPROVAL.md 1.4). In the code it is an event dictionary; nothing acts on it, and no approved recommendation is saved or displayed by the code. Applying, emailing or contacting employers remains outside the workflow.

## 4. External or irreversible effects

| Effect | Where | Status |
|---|---|---|
| Live GET requests to a job board | JS4 only, run `c7-live-2026-11-28` on November 28, 2026 (8 GET requests, allow-listed `boards-api.greenhouse.io`; JS4 `agent/policy.py` `authorize_request` refuses anything but live-mode HTTPS GET to an allow-listed host) | **Past and finished.** Not possible from JS5 code. |
| Sending or publishing anything | none | **Not possible** from the workflow code. |
| Deleting files | none in code | Deletion of the November 28 raw files is a planned manual step (REGISTER.md section 1, by December 28, 2026), **not done yet**. |

## 5. Outside the workflow code

- **Publishing to GitHub (irreversible).** Commits on this branch are pushed to Swathi's public fork (`mine`) when she instructs Claude Code with an exact push command. This publishes the committed files; as REGISTER.md section 1 notes for earlier work, published Git history is not removed by later deletion. It is a development step, not something the agent does.
- **Local copies.** Tool scratch folders (e.g. Claude Code's) may hold temporary copies (REGISTER.md section 1: checked at deletion time).
