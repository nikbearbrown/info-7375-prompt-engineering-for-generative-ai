# FRICTIONAL — Job-Search Agent 5 (honest log)

Entries are dated, written on the day, in my own words. Claude Code wrote only these prompts.
For each entry: what I tried · what happened · what I changed · what is unresolved · what I accepted / modified /
rejected from Claude · pointer (file + commit / test / prompt).

> Times in the entry headers are US Eastern (commit time); README's "What ran" table uses UTC (+5 h). Note by Claude, 2026-12-13.

### 2026-12-11 14:34 — commit 5357d6de — Typing the fingerprint at the wrong place

- What I tried: (facts filled by Claude from the records) I typed 7e13f1dd in chat / the shell instead of at the decide prompt; one attempt was REFUSED for a wrong prefix.
- What happened / how it felt: I was confused about where to enter the fingerprint. My first attempt did not work because I entered it in the wrong place, and the system refused it because of the incorrect prefix.
- What I changed: I corrected where I entered the fingerprint and followed the approval prompt.
- Unresolved: I needed to be more careful about the approval process and ensure the fingerprint was entered in the correct place.
- From Claude: I used the documented guidance but had to correct my own input.
- Pointer: `approvals/approvals.jsonl`, `evidence/runs/02-trigger-act-7e13f1dd.txt`

### 2026-12-11 14:43 — commit 07fff32f — The "remote" jobs were actually hybrid

- What I tried: (facts filled by Claude from the records) I reviewed recovery proposal 42d3d934; both postings were hybrid San Francisco; I DEFERRED it at my terminal.
- What happened / how it felt: Both jobs that were listed as remote turned out to be hybrid positions in San Francisco. This made me question the accuracy of the job classification.
- What I changed: I deferred the recovery proposal and decided not to change the filter just to make the jobs pass.
- Unresolved: `stripe:8352150` remained a known miss.
- From Claude — accepted / modified / rejected: I considered Claude's recovery proposal but chose to defer it rather than change my filtering criteria.
- Pointer: `evidence/workplace/REVIEW-arundhati-2026-12-11.md`, commit `36397b55`, `approvals/approvals.jsonl`

### 2026-12-11 15:12 — commit 0c81c582 — The review found real bugs in the gate

- What I tried: (facts filled by Claude from the records) I ran `repro_findings.py` myself; F1 (changed posting text) and F2 (unofficial URL) were REPRODUCED.
- What happened / how it felt: I ran `repro_findings.py` myself and confirmed that F1 and F2 were real issues. It showed me that the review had identified actual problems in my implementation.
- What I changed: I agreed to fix F1, F2, and F8b. The fixes were implemented in commit `fbdc235a`.
- Unresolved: F3, F5, F6, and F8a (redirects) were still not fixed.
- From Claude — accepted / modified / rejected: I accepted the proposed fixes for F1, F2, and F8b, while leaving the other findings unresolved.
- Pointer: `evidence/review/02`, `evidence/review/04`, `packet/audit-note.md` §3
