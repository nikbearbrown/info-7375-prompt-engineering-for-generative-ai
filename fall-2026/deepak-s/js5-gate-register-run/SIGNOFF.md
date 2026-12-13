# Sign-off: Job-Search Agent 5

Filled only from Deepak's AskUserQuestion answers, with provenance. Withholding is an honest result if the record does not support signing. Sentences marked "(my words)" are mine, typed verbatim. Facts beside them, marked "Claude Code note", were added by Claude Code (claude-opus-5-5), 2026-12-13, from committed files.

## Checked

"I personally reviewed the day-3 proposal and its reported results, considered the filtering miss-rate estimates and evaluation findings, reviewed the controlled-failure recovery, assessed the 12 audit findings, and evaluated whether the documented checks justified narrowing the agent's use. I based my sign-off on the evidence presented and did not claim to independently rerun tests or verify outputs I had not personally opened." (my words)

"My own test: tests/js5/test_deepak_gate.py, from my description, code by Claude Code, red before the gate code." (chosen from options drafted by Claude Code; commit 1774de8, before the gate code in 52dbb42)

## How

"By reviewing what Claude Code showed me in AskUserQuestion (titles, locations, URLs, fresh-lookup statuses, quotes) and the committed outputs it cited. The tests were written by Claude Code; one, tests/js5/test_deepak_gate.py, from my own description. I did not rerun the tests myself." (chosen from options drafted by Claude Code)

## Cleared by

Every gate clearance was mine, given through AskUserQuestion on 2026-12-13. How each one was collected is in evidence/clearances/gate_clearances.md.
- **Day-3 proposal** (fingerprint d050bba131b7…): APPROVE, by Deepak Kumaran T S. I chose it from the four verdicts; no option was recommended. It was recorded at 2026-12-13T21:01:57Z (approvals/approvals.json record 0). Claude Code note: The gate run at 21:02 reused the lookups taken before the approval and was not an after-approval check. The real pre-action check (`gate --fresh --after-approval`) ran later, at 22:09:02Z, with 3 fresh lookups taken after the approval, and returned APPROVE (proposals/20261213T205808Z-v1/gate-pre-action-fresh.json). Before that, at 21:05:24Z, the check run with the SEEDED closure had refused the same approval.
- **Recovery** (CONTROLLED_FAILURE.md, Reviewed by): Accept, with my reason in my words.
- **Recovery proposal** (fingerprint b544c509cf47…): no approval. I chose "Record no approval" (chosen from options drafted by Claude Code), so it is waiting.
- **Audit findings:** 12 of 12 judged genuine (packet/09-audit-note.md section 3).
- **Decision:** narrow (packet/10-transfer-reflection.md).

## Not checked

The following, in my words (typed as one paragraph; one item per line here, words unchanged):

"The following areas were not independently verified:"
1. "The approver field contains a name but does not authenticate the person's identity or authority."
2. "Ashby liveness checks verify list membership, not whether each individual posting is genuinely active."
3. "The 86 JS4 gone-candidates were not individually verified."
4. "Posting text was not scanned for personal names or sensitive personal information."
5. "An HTTP 200 response was not confirmed to mean that a job posting was still open."
6. "Most tests and implementation code were written by Claude Code without a fully independent review."
7. "Role-related mailboxes were not confirmed to be absent from Git history."

8. "I did not read the full text of each posting; I approved from the title, location, URL, lookup status and quotes shown." (chosen from options drafted by Claude Code, asked after TA review 1)

Claude Code note on item 8: APPROVAL.md section 6 assumed a full reading of each posting at review time. On day 3 that did not happen (APPROVAL.md, Errata).

Claude Code note on item 7: the two role mailboxes are in git history. They are inside the committed raw board bodies (evidence/phase1/raw_email_count.txt, evidence/phase4/raw_email_count_day3.txt; REGISTER.md, Errata).

## Not claiming

"This submission does not claim that the shortlist is complete, that the filter has proven accuracy, or that rejected postings contain no relevant opportunities. It does not claim that the approver's identity is authenticated, that the system has been validated against my personal job-search preferences and locations, or that a real-world job closure was observed. The results demonstrate limited testing, not production-level reliability or independent verification." (my words)

## Signed or withheld

"Signed: Deepak Kumaran T S, 2026-12-13. I sign only for what Checked and How state, within the limits in Not checked and Not claiming." (chosen from options drafted by Claude Code, after both TA reviews)

Claude Code note: the question I answered said 6 gate defects had been fixed test-first. The record shows 9: three after TA review 1 (red 0e8628c, green 8b294ca) and six after TA review 2 (red 9ad3d24, green c6d98fe).
