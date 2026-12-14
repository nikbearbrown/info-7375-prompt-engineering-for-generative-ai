# Sources

## Job-Search Agent 5 — the gate, the register, and the supervised run

**Started from:** my own Job-Search Agent 4 (this repository). Course commit `1a6ea7bb` is an
unchanged copy of the submitted JS4 folder.

### External sources (JS5)

| Source | Used for |
|---|---|
| [JS5 assignment](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md) and the course AI policy | The requirements |
| Greenhouse Job Board API (`/v1/boards/<token>/jobs?content=true&pay_transparency=true`) and Ashby posting API (`/posting-api/job-board/<token>?includeCompensation=true`) | The live lists fetched by `propose` and, independently, by `scripts/js3_liveness.py` |
| My JS3 hand verdicts (`fall-2026/shubham-b/js3-filter-tool-score/experiments/js3/audit/hand_verdicts.json`) | The expected outcomes of the evaluation set's hard negatives (APPROVAL.md §5.3, §5.5, §5.6) |
| Python standard library (`hashlib`, `json`, `subprocess`); the JS1–JS4 toolchain | No new dependency |
| Claude Code (Opus 5.5) | Building, the packet drafts, the fresh review, the post-review fixes, and the fact-checking listed below |

### What I wrote (JS5)

* **Before any gate code:** `APPROVAL.md` v0.4 (the approval predicate, fingerprint and re-verification rules, per-posting outcomes, the five-posting evaluation set and its expected results, tests T1–T10 as specifications), `BRIEF.md` and `FAILURE_PREDICTION.md` (the pre-registered failure and procedure), committed together (course `60b636a8`).
* **`REGISTER.md`:** the data register, owners, never-list, people and consent, and the deferral case.
* **The supervised run's human decisions:** the approval at 21:23:08 UTC with its reason, and the two `decide refuse` recoveries with their reasons (`data/js5/decisions.jsonl`). The text of `docs/js5/ISOLATED_TRIGGER.md`, which I wrote and asked Claude to save.
* **Claim decisions:** C-11's record, removing the orphan C-12, and rewording C-13; later, rewording unsupported numbers to what the claims state and dropping the unrecorded test counts from `REGISTER.md`.
* **The post-review decisions:** which findings to fix and how (for example: an ESCALATE or DEFER holds until I resolve it and a REFUSE cannot be resolved; per-posting `revoke --key` is rejected; C-09 reworded as not checkable from course history; F7 left open).
* **The audit:** my three predictions (`docs/js5/AUDIT_PREDICTIONS.md`), written before the review; my judgment and reasoning for F1–F10; the prediction comparison; the Gap Account; and the gaps a reviewer of this kind could never reach (`packet/audit-note.md`).
* **The premortem verdict (`packet/premortem.md`) and the transfer reflection (`packet/transfer-reflection.md`):** I made the final premortem verdict (PARTLY CONFIRMED) and transfer decision (NARROW), and I stand behind the judgments, reasoning and conclusions in both sections. I reviewed the evidence and finalized the content. Claude had prepared earlier drafts and assisted with fact-checking and evidence verification; I made the final decisions about what to include, change or reject.
* **The JS5 Frictional entries and the JS5 sign-off** (Checked, How, Cleared by, Not checked, Not claiming, and the signature).

### What Claude contributed (JS5)

- **Code**, built to my `APPROVAL.md`: the gate and CLI in `src/job_search_agent/js5/` (`propose`, `status`, `approve`, `decide`, `eval`, `trigger`), the `--proposal` mode of the independent checker `scripts/js3_liveness.py`, and `tests/js5/`. T1–T10 are my specifications in `APPROVAL.md` §6, implemented as tests by Claude; the other tests are Claude's edge cases and are marked "(Claude)".
- **Tools:** `scripts/claim_graph.py`, `packet/claims.json` (the claim texts and checks, edited by my claim decisions), `scripts/check_links.py`, `scripts/sync_js5.sh` and `scripts/package_js5.sh`.
- **Drafts:** eight packet documents (`brief`, `data-boundary`, `action-surface-map`, `plan`, `gates`, `premortem`, `evidence`, `artifact`), each marked as Claude's draft; the structure of `packet/audit-note.md`; this README's JS5 section except the sign-off; this section, which I reviewed and corrected; and the structure of the JS5 Frictional section. Claude also drafted a premortem verdict and a transfer reflection at my request; I rewrote both in my own words. Early drafts Claude wrote for the sign-off and the Frictional entries were rejected by me and removed unused.
- **Saving my note:** Claude wrote `docs/js5/ISOLATED_TRIGGER.md` from the text I supplied, at my request.
- **Privacy redaction of a record:** before the review, Claude replaced the home-directory prefix with `~/` in the test names inside the JUnit record `data/js5/tests/pytest.xml` (course `b56fa193`); in my development repository this was done by rewriting the commits that contained the file. No other record was changed.
- **The fresh review:** Claude started a separate read-only Claude reviewer at my request, after my predictions were committed, and saved its prompt and reply unedited except for the workspace path (`docs/js5/REVIEW_2026-12-13.md`).
- **Post-review fixes, made at my direction** (course commits from `a5ee0d7e` onward): owner decisions now block approval (REFUSE, DEFER and ESCALATE, with `resolve` for ESCALATE and DEFER); the checker compares work arrangement, compensation, employment type and authorization evidence; `approve` rechecks blockers after input; `status` requires the named owner; `revoke --key` is rejected; the wrong "§9" references; seeded failure proposals labelled with true hashes; git paths that work inside the course folder; document corrections (REGISTER.md, C-06's false-positive wording, C-09, C-11, untagged numbers, JS3 links); and test comments corrected to say T1–T10 were specified by me and implemented by Claude.
- **Audit support:** for each finding, Claude retrieved the evidence from course commit `0cd3c398`, ran scratch copies of that code to demonstrate F2 and F3, and searched the local session transcripts read-only for Gaps 2 and 6, at my request. Claude copied my judgments into `packet/audit-note.md` and, where I specified content but not wording, drafted the wording, which I reviewed.
- **Evidence checklists and fact-checking:** for the sign-off and the Frictional entries, Claude listed the records, commits, claim IDs and test names relevant to each item and checked my wording against them; it pointed out inaccuracies but did not write those sections.
- **Checks Claude ran after the review:** the course-folder tests, the claim graph, the link checker and the development repository's full suite.
- Claude provided draft recommendations for the premortem verdict and transfer decision, but I made the final decisions. Claude did not choose my approval or recovery decisions, finding judgments, prediction matches, Gap Account statuses, Frictional reflections or sign-off.
