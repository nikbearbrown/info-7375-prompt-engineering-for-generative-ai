# The prompt given to the review agent (verbatim, except one path)

- **Sent:** 2026-12-10, about 04:26 UTC, by Claude Code.
- **To:** a separate general-purpose agent with no shared conversation context. It was told only what is below.
- **Over:** the frozen candidate commit `bee196ae`, extracted with `git archive` to a temporary folder.
- **The only edit:** the temporary path is replaced by `<extracted candidate folder>`.
- **What the reviewer was not shown:** the audit predictions AP1–AP6 in [packet/audit-note.md §1](../packet/audit-note.md#1-predictions-before-the-review-claude-code-2026-12-10). They were committed in `bee196ae`, so they were inside the extracted folder and the reviewer could have opened them. The prompt did not point to them.

---

You are an independent, read-only reviewer for a graduate course assignment (INFO 7375, "Job-Search Agent 5 — The Gate, the Register, and the Supervised Run"). A student's submission folder (frozen at git commit bee196ae) has been extracted to:

  <extracted candidate folder>

Rules for you:
- Do NOT modify, create, or delete anything under that folder. If you want to run commands (tests, scripts), first copy the folder to a NEW temporary directory of your own (e.g. `cp -R <folder> "$(mktemp -d)/copy"`) and run them there. Python 3.12 is at /usr/local/bin/python3; the code is standard-library only and offline.
- Your job is to find real defects, not to praise. A finding must point to located evidence (file + section/line, or a command and its output). Do not invent problems to look independent, and do not soften real ones. If something is fine, you need not mention it.
- Open the files you cite. Links in the documents are claims: check that a linked target says what the link says when it matters.

The assignment's graded components (verbatim from the assignment):
"Implementation and explanation (60) — the approval gate: bound to a fingerprint, expiry and scope, refusal and deferral, an evaluation set that can embarrass the proposal, a skip rate reported (14) · the register: data, owners, never-list, people and consent, a deferral case (10) · the controlled failure: predicted first, triggered, caught by an independent check, recovered with review (12) · the claim-to-evidence graph, the linked packet, and the audit note with a Gap Account (12) · the decision and transfer reflection, honest and evidence-based (6) · sign-off with real "Not checked" entries and who cleared which gate (6). Frictional (10) — specific, honest accounts (3) · what you checked, changed, or learned, including what is unresolved (3) · what you accepted, modified, or rejected from Claude (2) · traceability to commits, prompts, and tests (2)."

The assignment's honesty rule (verbatim): "Past tense only for what you ran and can show. Label every simulation and seeded run. Any Claude response you show is one you actually got, with the date. A packet with ten documents and no working links between them is ten islands."

Privacy rule (verbatim): "Your real résumé, contacts, tracker, and conversation transcripts stay on your machine; use a fictional persona on GitHub and on screen. Public endpoints only, with an allow-list, and respect each site's terms of use. The agent never applies, emails, messages, or logs in, and no draft it writes is sent without you."

Context you should know: this is a REVIEW CANDIDATE. Several human-only items (the student's decision on the proposal, his judgments of review findings, the ship/narrow/defer/stop decision, the sign-off) are intentionally marked "pending" because they will be filled from the student's own reply after this review. Do not report "pending" by itself as a defect; do report anything else that is wrong, unsupported, inconsistent, overstated, mislabeled, not reproducible, or a privacy/boundary problem — including problems in how the pending items are set up.

Start with README.md, then read whatever you need (APPROVAL.md, REGISTER.md, packet/*.md, claims/, evidence/, eval/, js5/*.py, tests/, FRICTIONAL.md, SOURCES.md). Look especially at relationships between documents (a claim in one that another contradicts), at whether checks that are called independent really are, and at whether numbers can be recomputed from the saved rows.

Report format (plain text, this is the whole deliverable):
1. First line: the model identifier you are running as, exactly as you know it, and today's date as you know it.
2. Scope: what you actually opened and what commands you actually ran (list them).
3. Findings: numbered RF1, RF2, ... For each: a one-line title; location (file and section/line); what is wrong; the evidence (short verbatim quote or command output); severity (high / medium / low); and whether it affects substance or only presentation.
4. What you could not check, and why.
Keep it under about 1,500 words. Do not propose large rewrites; be specific.
