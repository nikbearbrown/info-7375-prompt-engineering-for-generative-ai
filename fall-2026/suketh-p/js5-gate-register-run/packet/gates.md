# Gates · Job-Search Agent 5

*Claude Code drafted this index on 2026-12-11, after the run: it was first committed at 17:07:36 EST (`450749ec`), and Chapter 15 asks for it before Claude executes anything. The rules are the student's; who cleared each gate is taken from the records linked.*

## The gates, and who cleared them

| Gate | Rule | Enforced by | Cleared by | Record |
|---|---|---|---|---|
| A live request runs only under an approval given beforehand for its run ID and its request cap | [approvals/APPROVALS.md](../approvals/APPROVALS.md) | lookups: `--approve ID:N`, which [jobwatch/lookup.py](../jobwatch/lookup.py) checks before the first request for the run ID and the plan's size only, not for who gave it: Claude Code typed it for R4 to R6, after the student's approval. The board run (R3): Claude Code, which ran it only after the approval; the code does not check it, and its budget allowed 4 requests where the student approved 3 (R3 made 3) | the student: R3 and R4 by 23:36:49 EST on 2026-12-10, R5 and R6 by 08:40:16 EST on 2026-12-11 | the logs in `evidence/live/` |
| No live request before the student's failure prediction | approvals/APPROVALS.md: "R1 and R2 needed the student's failure prediction first" | Claude Code, by running nothing before it | the student's prediction, committed at 09:42:07 EST on 2026-12-11 (`7e6fbb72`); R3 started at 09:42:38 | [failure/PREDICTION.md](../failure/PREDICTION.md) |
| The memory file is replaced only under an approval that names the run and the file | JS2's [GATE.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/9c1db189e1d5bff23827971314e870ecd8fb1bc7/fall-2026/suketh-p/js2-loop-tools-diff/GATE.md) | [jobwatch/policy.py](../jobwatch/policy.py) | not cleared: no such approval was asked for in JS5 | R3 ended "incomplete" ([R3's log](../evidence/live/2026-12-11-R3-live-1.txt)) |
| A list is published only when a decision in the student's name matches the proposal exactly | [APPROVAL.md](../APPROVAL.md#when-my-approval-counts) | [jobwatch/gate.py](../jobwatch/gate.py), run by `jobwatch.decide`. It checks the decision against the proposal and the approver's name, which `--approver` fills in by default; it cannot tell who typed the decision | the student: D-2026-12-11-2 (approve, with the silence on sponsorship acknowledged), typed in the student's terminal and pasted into the chat ([as pasted](../evidence/live/2026-12-11-decisions-as-pasted.txt)) | [proposals/decisions.jsonl](../proposals/decisions.jsonl) |
| Qualified, contradictory or unclear sponsorship wording goes back to the student, whatever the decision | APPROVAL.md, ESCALATED | jobwatch/gate.py | cannot be cleared by an approval: P-2026-12-11-1 was escalated before and after the student approved it | proposals/decisions.jsonl |
| PAUSE stops collection and publication | [REGISTER.md](../REGISTER.md) | the gate defers; since `b4566bbd`, both live commands refuse | no PAUSE file was used in JS5 | `tests/test_gate.py`, `tests/test_lookup.py`, `tests/test_cli.py` |

The code checks what an approval or a decision says, not who gave it. `jobwatch/gate.py` says so itself: "Not claimed: a hash binds content, not identity. The gate cannot tell who typed a decision." What shows that the student approved each request and made each decision is the student's own words: the replies quoted in [approvals/APPROVALS.md](../approvals/APPROVALS.md) and the terminal pastes saved as `-as-pasted.txt`. Claude Code ran `jobwatch.decide` once itself, with `--check` and no decision (README step 11).

## The approval gate's rules, and their tests

The rules are the student's, in [APPROVAL.md](../APPROVAL.md#when-my-approval-counts); `jobwatch/gate.py` follows them, and its docstring names each one.

- The decision names the proposal's SHA-256 fingerprint. The student's own test, written before any gate code (`tests/test_gate_student.py`, commit `1a0e3f5f`, seen failing at 09:27:17), changes one posting's location from Boston, MA to London, UK after the approval, and expects REFUSED with nothing published.
- A proposal expires 24 hours after it is issued, and liveness evidence may be at most 6 hours old when the list is published.
- One review covers at most 8 postings; the rest stay queued.
- A decision ID is used once.
- When several outcomes apply: refuse first, then escalate, then defer.

## While a review is pending, and after

- Pending: the gate defers. Nothing is published, and the postings past the first eight stay in the queue for a fresh review and decision (APPROVAL.md). In JS5 the queue held the 30 postings of the capture that the agent did not skip, in 4 batches of up to 8; the student decided on the first batch of 8 (D-2026-12-11-1) and on its eighth posting alone (D-2026-12-11-2).
- Effects of an approval: one local file in `approved/`, for the student to check by hand. Nothing is sent.
- Rollback is partial and by hand. The gate never edits or deletes a list, and no code withdraws one: the list's own rollback line says to mark it superseded and keep its decision receipt ([approved/P-2026-12-11-2.md](../approved/P-2026-12-11-2.md)). Nothing was sent, so nothing outside this folder needs undoing; what the student does after reading a list is outside the gate, and the gate cannot undo it.

## What the gate decided in JS5

| Proposal | When | Outcome | Why |
|---|---|---|---|
| P-2026-12-11-1 (8 postings) | the check with no decision, 11:30:56 EST | ESCALATED | 7 of the 8 carry hedged sponsorship wording |
| P-2026-12-11-1 | D-2026-12-11-1, approve, at 2026-12-11T16:37:02Z | ESCALATED | an approval cannot override hedged wording; nothing published |
| P-2026-12-11-2 (1 posting) | D-2026-12-11-2, approve, at 2026-12-11T16:37:09Z | APPROVED | published [approved/P-2026-12-11-2.md](../approved/P-2026-12-11-2.md), once |
| P-2026-12-11-2 | a second decision under D-2026-12-11-2, a refusal | not a gate outcome: `jobwatch.decide` turned it away before the gate ran, and wrote no receipt | a decision ID is single-use; the approval stood |
| P-PLANTED-2026-12-11-1 (the controlled failure) | no decision, at 2026-12-11T16:44:15Z | DEFERRED | awaiting a decision; the silence on sponsorship not acknowledged |
| P-PLANTED-2026-12-11-2 (the rebuilt proposal) | D-PLANTED-2026-12-11-2, approve, at 2026-12-11T21:24:17Z | APPROVED | published under `failure/planted/approved/` |

Sources: [the gate's check on P-2026-12-11-1](../evidence/live/2026-12-11-proposal-1-gate-check.txt), [the student's decisions as pasted](../evidence/live/2026-12-11-decisions-as-pasted.txt), [the trigger log](../evidence/failure/2026-12-11-trigger.txt), [the recovery decision as pasted](../evidence/failure/2026-12-11-recovery-decision-as-pasted.txt).

## The checks beside the gate

The gate reads the proposal; it does not open the saved answers. The checks that do:

- [checks/lookup_check.py](../checks/lookup_check.py) recomputes each lookup run from its plan, trace and saved answers with the standard library only, importing nothing from `jobwatch`. It caught the controlled failure that the gate missed ([evidence.md](evidence.md)).
- `jobwatch/recheck.py` compares a later lookup run with a proposal. A posting that changed sends a revised proposal, with a new fingerprint, back to the student. R6 found none ([the receipt for P-2026-12-11-2](../proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.md)).
- [checks/claim_graph.py](../checks/claim_graph.py) traces each claim of REPORT.md to its records ([CLAIMS.md](../CLAIMS.md)).
