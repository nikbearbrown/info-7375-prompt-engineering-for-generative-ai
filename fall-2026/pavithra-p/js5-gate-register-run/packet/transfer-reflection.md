# transfer-reflection

Pavithra Prasad · INFO 7375 · JS5 · written 2026-12-13, after the audit

The question from the [brief](brief.md): would I rely on this agent for my own search tomorrow? The lines in quotes are mine; one I accepted from a sample, as Who wrote what says. Under each, Claude Code added the records it rests on.

## The decision

"Narrow. I would use the agent to find and filter opportunities, but not rely on it completely. Ramp's verification is limited, and the terms-of-use question remains unresolved."

Why Narrow and not Stop: "I chose Narrow because the audit exposed a weakness in proving who approved a proposal, but I did not observe an unauthorized release during my runs. I would keep the agent for discovery and manual review only. I would consider Ship once the approval mechanism, Ramp verification and terms-of-use concerns are resolved. If I confirm that human approval can be bypassed, I would Stop."

How that meets my own Stop rule: "I chose Narrow because the audit identified a weakness in approval authenticity, but no recorded release bypassed the gate. I will reconsider this decision if I discover that a shortlist can be released without my review. The final approval remains my responsibility."

After the ChatGPT grading pass: "An edited decision line can pass the gate, so for real use I limit Narrow to discovery and my own manual review, with no automatic release until decisions are signed."

The record: evidence/js5/two-gaps-planted.md (PLANTED, in memory); APPROVAL.md section 14.

The criteria I set before the run (PLAN.md section 14), including "Stop: an approval can be bypassed": Ship needs, among other things, "no privacy item open"; Narrow is "the gate works, but a part is weak ... I keep the gate and drop or limit the weak part".
- The gate worked where it was tested: 267 tests; both L1 postings released open (C08); a changed copy refused (C09); a second use refused (C10); the drill blocked at release and recovered (C12, C13); a revoked approval refused (C22); on L2, after the audit, the scope recheck passed and the one approved posting was released open (C26).
- Ramp's verification is limited: the independent check is list-only for Ashby (test_ashby_is_list_only; C15 removed).
- The terms-of-use question is open: REGISTER.md section 9.
- Not relying on it completely: the filter was fooled by an iOS job that requires Swift (evaluation case R11, C03), and on L1 it reached my review.

## One task I will hand to an agent more readily

"Rechecking job availability and calculating evaluation results from recorded data. These are repetitive tasks with clear verification criteria."

The records: approvals/checks/ (the independent check, two routes per Greenhouse or Lever posting); evalset/results.json and independent/check_claims.py (C03 recomputed from records).

## One task I will keep doing myself

"Reviewing job requirements before approving a shortlist. Spending only 17 seconds per posting showed me that I was reviewing too quickly."

The record: approvals/decisions.jsonl, 68.2 seconds for 4 postings and 34.6 seconds for 3, against my budget of about 3 minutes each (PREDICTIONS.md section 5). On L2, written after this line, 432.1 and 135.4 seconds, about 81 seconds a posting, still under the budget, and I refused the Support Engineer posting I had approved on L1 (C25).

## What I learned, and what is still open

Learned: "Passing hundreds of tests does not guarantee that the system works in real conditions. The terminal bug showed me the importance of testing the actual user experience."

The record: my first real review was refused although every test passed, because the tests used a fake terminal (C20, unsupported); the fix and test_open_tty_reads_and_writes_a_real_terminal (PLAN.md A5).

Still open: "The approval records show what decision was made, but cannot independently establish who made it."

Next step: "I would protect approval records from automated modification and have an independent person witness a review to strengthen the evidence of human involvement."

The record: C07 (narrowed); audit finding 1 and the Gap Account in [audit-note](audit-note.md).

## Who wrote what

The quoted lines are my own words, written on 2026-12-13 after Claude Code showed sample lines for the shape; the Narrow-and-not-Stop line was added after a second grading pass asked how my decision meets my own Stop criterion. The Stop-rule and Next step lines were added later the same day, after a final grading pass asked how Narrow meets my Stop rule and what I would do next about the open question. The phrase "the terms-of-use question" comes from those samples. The line after the ChatGPT grading pass is Claude Code's sample wording, which I accepted on 2026-12-13. Claude Code added the records under each line.
