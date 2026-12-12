# Plan: the supervised run, step by step

Written 2026-12-08, before the supervised run (JS5). Claude Code drafted it; I read and approved it on 2026-12-08
("Yes, commit"). Each step names the evidence it leaves, what it depends on, and when it stops. Steps that cross a gate say
which one; the gates themselves are in [gates.md](gates.md).

## Budgets

- **Per run of the agent:** at most 5 boards and 10 HTTP requests, retries included, and 600 seconds
  ([GATE.md](../GATE.md)). The supervised run makes **no Claude calls**: the watchers (`search`) and the gate are
  plain code.
- **My attention:** at most 5 postings a sitting, about 25 minutes, an estimate until it is measured on live day 1
  (*added 2026-12-09:* measured at 3 min 58 s; revised to 3 postings a sitting in APPROVAL.md 1.3)
  ([APPROVAL.md](../APPROVAL.md), rule 5).
- **Calendar:** everything by Sunday 2026-12-13, 11:59 PM ET, with Saturday kept for the push and the zip.

## Steps

| # | Step | Depends on | Evidence it leaves | Stops when |
|---|---|---|---|---|
| 0 | Commit the six pre-run documents (this packet's brief, data boundary, action-surface map, plan, gates, pre-mortem) | my read and OK | the commit | I have not approved them |
| 1 | **Live day 1, the watchers:** `python3 -m job_agent search --worker W1`, then `--worker W2` | 0 | a run folder each under `runs/`, with saved answers, SHA-256s, trace and exit | the exit is `error`; any host outside the allow-list is reached (it cannot be, by code; if it ever is, I pause at once) |
| 2 | `python3 -m job_agent propose`, through the **approval gate** | 1 | a proposal folder under `js5/approvals/` with its fingerprint | intake is paused (more than 15 waiting), or nothing qualifies |
| 3 | `review`, then `decide`: I read each posting in full and approve, refuse, defer or escalate it, through the **approval gate** | 2 | REVIEW.md, review.json, decision.json; my review time, measured from `review_started_at` to `decided_at` | I cannot finish in one sitting: the postings wait, and waiting never becomes approval |
| 4 | `use`: the fresh fetch and the check at the moment of use, through the **approval gate** | 3, and at least one approval | a queue version under `js5/queue/` and queue-written.json, or a refused or not-yet record under `attempts/` | refused (the decision comes back to me whole) or not yet (a board did not answer) |
| 5 | The **independent check**: `python3 tools/check_approval.py --all` | 4 | its PASS or FAIL report, saved with the run | any FAIL: I pause the agent ([REGISTER.md](../REGISTER.md), Owners) |
| 6 | **Live day 2, at least one calendar day later:** the watchers again, `gate-status`, and `use` on any open yes; then step 5 again | 4 | the same records, a day later: what expired, changed or closed | as in steps 1, 4 and 5 |
| 7 | **The controlled failure:** in a copy under `runs/demos/`, add by hand a posting I never approved to the queue after a real use, then run the gate and the independent checker | 4, and my locked prediction ([js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md)) | the input, what the gate reported, what the checker reported, the gap, and my reviewed recovery, all in CONTROLLED-FAILURE.md | it is recorded, whether my prediction held or not |
| 8 | **The evaluation:** `sealed/kinds.json` is opened only now, and the agent runs on the 20 cards | my committed labels ([js5/eval/2026-12-07T044944Z/LABELS.md](../js5/eval/2026-12-07T044944Z/LABELS.md)) | the skip rate with its counts, the disagreements with my labels, my two tricks' outcome | it is reported, whatever it is |
| 9 | The records and judgments: evidence, artifact, the claim-to-evidence graph, the reviewer's audit and my verdicts, the Gap Account, the transfer reflection with my decision, the sign-off | 1 to 8 | the last four packet documents, `js5/` records, the sign-off | |
| 10 | Push, pull request and the Canvas upload, through the **publish gate** | 9 | the pushed commit, the PR, the uploaded zip | I have not given my word |

## Replanning triggers

- **My measured review time is far from 25 minutes for 5 postings:** rule 5's budget is revised in a new version of
  APPROVAL.md, with my decision, not quietly. (*Added 2026-12-09:* this trigger fired, and was acted on only after the
  outside review pointed it out (finding 3): APPROVAL.md 1.3.)
- **The skip rate is under half:** it is reported as found. FILTER.md is not tuned to reach a number after seeing the
  cards.
- **The gate and the independent checker disagree:** the run stops and the disagreement is investigated before
  anything else; neither is assumed right.
- **A board does not answer on both live days:** its postings stay "not yet" and are reported that way, never filled
  in.
- **A step's evidence is missing:** the claim it would have supported is marked unsupported, never written from
  memory.
