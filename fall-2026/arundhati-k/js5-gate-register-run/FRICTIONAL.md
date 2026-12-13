# FRICTIONAL — Job-Search Agent 5 (honest log)

Entries written 2026-12-13 about 2026-12-11 events. Claude Code wrote the prompts and supplied the "What I tried" facts from the records. I made the decisions and reviewed the events myself. ChatGPT helped me organize and polish some of the wording.
For each entry: what I tried · what happened · what I changed · what is unresolved · what I accepted / modified /
rejected from Claude · pointer (file + commit / test / prompt).

> Times in the entry headers are US Eastern (commit time); README's "What ran" table uses UTC (+5 h). Note by Claude, 2026-12-13.

### 2026-12-11 14:34 — commit 5357d6de — Entering the fingerprint in the wrong place

* What I tried: I entered `7e13f1dd` in chat/the shell instead of entering it at the decide prompt. One attempt was refused because the prefix was incorrect.
* What happened / how it felt: I got confused about where I was supposed to enter the fingerprint. My first attempt didn't work, and I had to figure out what I was doing wrong.
* What I changed: I corrected where I entered the fingerprint and followed the approval prompt.
* Unresolved: I still needed to be more careful when following the approval process and entering the fingerprint.
* From Claude: I referred to the guidance provided but corrected my input when the first attempt failed.
* Pointer: `approvals/approvals.jsonl`, `evidence/runs/02-trigger-act-7e13f1dd.txt`

### 2026-12-11 14:43 — commit 07fff32f — The "remote" jobs were actually hybrid

* What I tried: I reviewed recovery proposal `42d3d934` and found that both jobs were actually hybrid positions in San Francisco. I deferred the proposal at my terminal.
* What happened / how it felt: I was expecting remote jobs, but both turned out to be hybrid. This made me question whether the job details were being classified correctly.
* What I changed: I decided to defer the proposal instead of changing my filters just to make those jobs qualify.
* Unresolved: `stripe:8352150` was still a known miss.
* From Claude — accepted / modified / rejected: I reviewed Claude's recovery proposal but decided not to proceed with it because I didn't want to change my original filtering criteria.
* Pointer: `evidence/workplace/REVIEW-arundhati-2026-12-11.md`, commit `36397b55`, `approvals/approvals.jsonl`

### 2026-12-11 15:12 — commit 0c81c582 — The review found real bugs in the gate

* What I tried: I ran `repro_findings.py` myself to check the review findings. F1 (changed posting text) and F2 (unofficial URL) were reproduced.
* What happened / how it felt: I found that the review had identified actual problems in my implementation. It was useful to test the findings myself instead of just assuming they were correct.
* What I changed: I agreed to fix F1, F2, and F8b. These fixes were completed in commit `fbdc235a`.
* Unresolved: F3, F5, F6, and F8a (redirects) were still not fixed.
* From Claude — accepted / modified / rejected: I accepted the suggested fixes for F1, F2, and F8b, but left the remaining findings unresolved.
* Pointer: `evidence/review/02`, `evidence/review/04`, `packet/audit-note.md` §3
