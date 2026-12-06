# Sources and contributions

Smit Patel · INFO 7375 · Job-Search Agent 5

This project extends my earlier job-search agents with an approval gate, an AI-use
register, and a supervised run. I made the decisions described below. The original
project record attributes the implementation, tests, first document drafts, and
command execution to Claude Code. This file preserves that distinction.

## Reused work and data

| Source | What was used |
|---|---|
| Job-Search Agent 4 (`../js4-plan-evidence-memory`, my earlier work) | `src/agent.py`, `memory.py`, `checks.py` copied (one line changed in `agent.py`, two sentence-splitting rules added after the review); its plan (`PLAN-from-js4.md`), budgets, board config, and memory at version 4 |
| Job-Search Agent 3 (`../js3-filter-tool-score`) | `src/filter.py`, `src/postings.py` (via JS4), and the fictional persona |
| Job-Search Agents 1 and 2 | Earlier layers linked from the packet; JS1 through its open pull request #29 |
| *The Reallocation Engine* | The persona's origin and the per-posting liveness idea; no code |
| Madison | Not used because the persona is fictional and there was no real person's résumé to verify |
| Greenhouse, Lever, Ashby public job-board APIs | Postings collected on 2026-12-03 and the single-posting lookups |
| Python 3.12 standard library; Claude Code CLI 2.1.323 | Toolchain |

## My decisions

I chose myself as the only approver, a TA as the escalation contact, a 72-hour expiry,
and a ten-item attention budget. For the register, I allowed anyone with folder access
to pause the gate, reserved resuming it for myself, and chose 30-day local retention.
Unclear visa wording is a case for a person to review.

I predicted a stale approval before the run. I made both recorded approval decisions,
for proposal `cee973cc…` and recovery proposal `eb5cbf43…`, after the claims were shown
in the original session on 2026-12-03. Those files record the decisions and times.

I made the audit predictions, judged the 15 review findings, and selected the two Gap
Account items. I judged five findings genuine. My decision was to narrow the agent's
use, and I chose which tasks I would delegate and which I would keep practicing.
The supporting records are APPROVAL.md, REGISTER.md, FAILURE-PREDICTION.md,
AUDIT-PREDICTIONS.md, and packet/09-audit-note.md and packet/10-transfer-reflection.md.

I signed the final project sign-off in README.md on 2026-12-04, with its listed limits.
The two completed shortlist approvals remain separate. I also confirm that I personally ran the 24 offline tests on
2026-12-04 and all passed.

## Implementation and writing assistance

The original sessions, recorded as 2026-12-03 to 2026-12-05, used Claude Code,
model Opus 5.5. The contribution record attributes these parts to Claude:

- The new code in `src/gate.py`, `use.py`, `embarrass.py`, `controlled_failure.py`,
  `claim_graph.py`, `check_links.py`, and `retention.py`, and all tests.
- The original document drafts, including the wording of the decision's reasons
  and Gap Account, and the details marked `[defined by Claude]` in APPROVAL.md.
- The real and seeded evaluation cases and trigger design, including the flawed
  first trigger preserved in the run folder.
- The cold review, conducted by a separate agent offline and read-only on
  2026-12-04, the fixes for findings I judged genuine, and factual wording corrections.
- Running the collection, gate, evaluation set, trigger, recovery, and re-checked
  use, and recording my decisions in the approval files with attribution notes.

The model used inside the agent for the run summary was `claude-sonnet-5-5`.
Its recorded reply, `runs/live-20261203/summary-claude.json`, cost $0.009 and is
run data rather than a claim of authorship.

I used Codex for editorial help with README.md, FRICTIONAL.md, and SOURCES.md.
It reorganized the prose, drafted reflection wording from the saved project evidence,
and corrected attribution and sign-off status wording. I reviewed the wording; the
original implementation and test contributions remain attributed above.
