# Action-surface map — Job-Search Agent 5

*Packet document 3 of 10 (Chapter 15). It separates what the code **can** do (capability) from what it **may** do (authority), and flags every effect outside my machine and everything that cannot be undone. Drafted by Claude Code on 2026-12-10. It extends JS1's action-surface comparison ([action-surface/ACTION-SURFACE.md](../../js1-contract-and-watch/action-surface/ACTION-SURFACE.md), Chapter 3), which ran one judgment three ways (a chat paste, `claude -p` on files, an agent fetching for itself) and chose the "least autonomy that suffices". It is constrained by [data-boundary.md](data-boundary.md).*

## Actors

| Actor | What it is |
|---|---|
| **The agent** | JS4's watchers S1–S12, reused and pinned, plus JS5's proposal step |
| **The gate** | JS5's checker for P1–P7 and its apply step ([APPROVAL.md §3](../APPROVAL.md)) |
| **Me** | The operator and the only approver: I run the commands, I approve, I commit and push |
| **The reviewer** | One fresh Claude session at the end, which reads the packet. It is not part of the agent |

## The map

| Surface | Capability | Authority | Who | External? | Reversible? |
|---|---|---|---|---|---|
| **Read the public job boards** | HTTPS GET | Only the 3 URL patterns in [pins.py](../../js4-plan-evidence-memory/pins.py), behind JS2's host and method policy ([policy.py](../../js2-loop-tools-diff/policy.py)); at most 14 requests per run ([JS4 PLAN §6](../../js4-plan-evidence-memory/PLAN.md)) | The agent; the gate (P7) | **Yes:** each request reaches the employer's ATS | **No:** a request cannot be unsent. Kept minimal |
| **Read local data** | Read files | Memory, the pinned JS2 and JS3 files, the fictional persona. **Never** my real résumé, tracker or contacts | The agent, the gate | No | — |
| **Propose** | Write `proposals/<id>.json`, create-only | Proposing only. A proposal approves nothing | The agent | No | **Yes:** a newer proposal supersedes it, and nothing acts on a proposal alone |
| **Skip / escalate / defer** | Write the outcome with its reason | Every outcome recorded, never silent ([APPROVAL.md §4](../APPROVAL.md)) | The agent, the gate | No | Yes, recorded |
| **Approve, refuse, defer, escalate an item** | Write `approvals/<id>.<n>.json`, create-only | **Only me**, through `approve.py`. The agent and the gate have **no code path** to `approvals/` (a test checks this) | **Me** | No | **Yes:** revocation (`approve.py --revoke`) invalidates without deleting |
| **Add to the shortlist** | Write `shortlist/approved.v<k>.json` and the current view | Only items passing P1–P7 at that moment | The gate's apply step | No (local file) | **Yes:** a new version removes items. Earlier versions stay |
| **Write run evidence** | Write `runs/`, `memory/`, `checks/`, `evaluation/` | Create-only evidence, plus JS4's versioned memory | The agent, S12 | No | Versions stay by design |
| **Send email or messages; apply; log in; contact employers or people** | **None.** No code for it exists; JS2's policy allows GET only | **Never** ([REGISTER.md](../REGISTER.md), never-list) | Nobody | — | — |
| **Escalate for qualified human advice** | Write a record only | Never contacts anyone. Asking an advisor is **my** act, outside the system | The agent or me; any contact is mine | Only if I choose to ask someone | Yes |
| **Commit and push to GitHub** | git | **Only me**, by commands I run. Claude Code gives the commands and does not run them | **Me** | **Yes: public** | **No:** pushed history and its clones cannot be recalled (data-boundary D1) |
| **Send content to a model** | Claude Code sessions; the final review | Development with my oversight, plus **one** review session for the audit. No model is called during a run | Me, through Claude Code | **Yes:** Anthropic processes it (data-boundary D9, D11) | **No:** provider-side copies are *listed*, not verified |
| **Pause and resume** | The file `config/PAUSED`, **fail-closed**: while it exists, or if the pause state cannot be read, supervised runs, approval processing and shortlist changes refuse to run. Each pause and resume is logged in `config/pause-log.jsonl` | Only the sole owner ([REGISTER.md](../REGISTER.md), Owners) | **Me** | No | Yes, but **only with my recorded authorization to resume**. *Correction (2026-12-13, review F10): not enforced by the code; deleting `config/PAUSED` by hand resumes without a log entry ([REVIEW-CHECK](../review/REVIEW-CHECK.md))* |

## Irreversible or external effects, and what limits them

1. **Requests to the job boards.**
   - Limited by: the allow-list, GET only, at most 14 per run, at most 14 more for the P7 liveness check, and no login.
   - Evidence: every request in `trace.jsonl`.
   - *Correction (2026-12-13, review F8): that is true for the supervised run's requests, not for the gate's P7 requests. `gate.py` writes no trace and saves no P7 response. For the one live apply, the two P7 requests were recorded only by a separate observer ([`requests.jsonl`](../checks/gate-apply-prop-js5-live-2026-12-12/requests.jsonl)), which records requests, not responses ([REVIEW-CHECK](../review/REVIEW-CHECK.md)).*
2. **Publishing to the public repository.**
   - Limited by: only I push. The final audit searches for personal data first ([REGISTER.md](../REGISTER.md)).
   - What remains: once pushed, copies are out of my control.
3. **Content sent to a model provider.**
   - Limited by: no model call during runs, and the reviewer gets only the packet and code, which are public.
   - What remains: provider-side retention is not verified.

**Nothing in the system can affect a job application, an employer or another person.** An approval's only effect is one line in my local shortlist.
