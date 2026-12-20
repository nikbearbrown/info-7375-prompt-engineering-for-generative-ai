# FRICTIONAL — Job-Search Agent 5 (honest log)

Entries written 2026-12-13 about 2026-12-11 events. The "In my words" paragraph of each entry is mine, typed without
ChatGPT (2026-12-13). Claude Code wrote the prompts and supplied the "What I tried" facts, the unresolved items and the
pointers from the records. An earlier version that ChatGPT helped organize and polish is in git history (`f6a8908d`).

> Times in the entry headers are US Eastern (commit time); README's "What ran" table uses UTC (+5 h). Note by Claude, 2026-12-13.

### 2026-12-11 14:34 — commit 5357d6de — Entering the fingerprint in the wrong place

* What I tried (facts from the records): I entered `7e13f1dd` in chat/the shell instead of at the decide prompt. One attempt was refused because the prefix was incorrect.
* In my words: I was confused about where to enter the fingerprint. I tried entering it in chat and the shell, but it didn't work. After that, I understood that I needed to enter it at the decide prompt. I learned to read the instructions carefully before entering an approval.
* Pointer: `approvals/approvals.jsonl`, `evidence/runs/02-trigger-act-7e13f1dd.txt`

### 2026-12-11 14:43 — commit 07fff32f — The "remote" jobs were actually hybrid

* What I tried (facts from the records): I reviewed recovery proposal `42d3d934`; both postings were hybrid San Francisco; I deferred it at my terminal.
* In my words: I expected the jobs to be remote, but both were hybrid. I was not comfortable changing my filters just to make those jobs qualify. I decided to defer the proposal and keep my original criteria.
* Unresolved: `stripe:8352150` is still a known miss.
* Pointer: `evidence/workplace/REVIEW-arundhati-2026-12-11.md`, commit `36397b55`, `approvals/approvals.jsonl`

### 2026-12-11 15:12 — commit 0c81c582 — The review found real bugs in the gate

* What I tried (facts from the records): I ran `repro_findings.py` myself; F1 (changed posting text) and F2 (unofficial URL) were reproduced.
* In my words: When I ran the review script myself, I found that some of the reported issues were real. This helped me understand why testing review findings is important. I agreed to fix F1, F2, and F8b, while leaving the other findings unresolved.
* Unresolved: F3, F5, F6 and F8a (redirects) are not fixed. Fixes for F1, F2, F8b are in `fbdc235a`.
* Pointer: `evidence/review/02`, `evidence/review/04`, `packet/audit-note.md` §3
