> DRAFT by Claude Code, for Tushar's review

# packet/LINK-CHECK.md

Claude Code checked every relative link in `packet/01`–`10` on 2026-12-09. Each check has two passes:

1. **Mechanical.** A script resolved each path and GitHub heading anchor. All links resolve.
2. **Semantic.** Claude Code opened each target and checked that it says what the link's sentence claims. The reason column quotes or summarizes what the target says.

**This is the third run (2026-12-09, after the review REVIEW-2026-12-09 and the post-review edits).** It added 15 links. It re-checked every row whose target file was edited in this round, and ten rows got new reasons. One earlier PASS was a false pass (F14) and is listed under "Corrected". Earlier runs: the second run was after Tushar's decisions were applied. Four links failed the semantic pass in the first draft. On this second run, three passages that cite the edited REGISTER.md and one BUILD-NOTES claim also failed. The packet text was corrected each time. They are listed under “Corrected”, and their rows below show the result after correction. No external links are in the packet. This check confirms the links as written on 2026-12-09; a later edit to a target can break them.

**Result: 121 links, 121 PASS, 0 FAIL after correction.** (The second run had 106.)

## Corrected during the check

| Doc | Link | Was | Fix |
|---|---|---|---|
| 07-evidence.md (third pass) | `../SOURCES.md` | PASS in the first two runs; actually FAIL | The row cited SOURCES.md for "No Claude API call is made at runtime". The first two runs passed it while noting that the target does not say this (REVIEW F14). The row now cites README.md for the runtime-model part and SOURCES.md only for "Claude Code wrote the code and tests". |
| 03-action-surface-map.md (third pass) | `../BUILD-NOTES.md#dated-implementation-record` | new claim had no source | The Send row now says the post-review scripts block sockets. BUILD-NOTES' dated record was extended to state it, and the row links there. |
| 06-premortem.md (third pass) | `../APPROVAL-AMENDMENT-1.md#5-use-these-five-candidates-for-the-live-proposal` | new claim had no source | "I had already left it off the live picks" now links the amendment, which drops 8243617 as a keyword-score weakness. |
| 03-action-surface-map.md (second pass) | `../BUILD-NOTES.md#choices-where-the-contracts-are-silent` | FAIL | The Send row said sockets are blocked “for every gate command”. Item 18 now says only `python -m agent.gate`, so the row was corrected and cites item 18. |
| 02, 03, 06 (second pass) | `../REGISTER.md#data` | FAIL | After REGISTER.md was edited on 2026-12-09, the second pass found three passages describing the old register: 02's “open gaps”, 03's undecided commit, and 06's pre-build wording that cited the edited section. All three were rewritten to match the edited register, and 06 now cites the pre-build version by commit `b3da3ac6`. |
| 03-action-surface-map.md | `../BUILD-NOTES.md#choices-where-the-contracts-are-silent` | FAIL | First draft cited item 17 for “under a lock”. Item 17 covers no-overwrite only, so the lock now cites APPROVAL.md §2 item 9. |
| 05-gates.md | `../APPROVAL.md#4-when-i-refuse-defer-or-escalate` | FAIL | First draft quoted “No response means defer” from §4. That sentence is in §2, so the quote now cites §2, and §4 is cited for “Silence and timeout are not approval”. |
| 06-premortem.md | `../REGISTER.md#data` | FAIL | First draft said “(JS2 only)”. REGISTER.md also names one JS3 `out/` summary, so the text was corrected. |
| 04-plan.md | `../APPROVAL.md#my-independent-check-and-recovery-plan` | FAIL | First draft said §5 requires “a dated amendment before any fix”. §5 lists a review-then-fix process, so the text now says that and states separately that the review was recorded as an amendment. |

## Every link

| Doc | Link text | Target | Resolves | Says what the link claims | Result |
|---|---|---|---|---|---|
| 01-brief.md | JS1 action-surface choice | `../../js1-contract-and-watch/ACTION-SURFACE.md#my-choice-the-least-autonomy-that-suffices` | OK | Section contains, verbatim, “tell me, every day, which **new** postings on this board are worth my time, and why” and “the least autonomy that suffices”. | PASS |
| 01-brief.md | APPROVAL.md, Purpose | `../APPROVAL.md#purpose` | OK | Purpose: “My approval applies to one proposal”; “The approved action is saving a reviewed shortlist to a local file.” | PASS |
| 01-brief.md | REGISTER.md, Owners | `../REGISTER.md#owners-and-pause-rules` | OK | “I decide the boards, persona, output scope, and when the agent can run. I am the only person who can approve the local shortlist write.” | PASS |
| 01-brief.md | JS3 FILTER.md | `../../js3-filter-tool-score/FILTER.md#who-the-filter-is-for` | OK | Cole Palmer, fictional; `needs_sponsorship` true, `years_experience` 0, `work_country` US. | PASS |
| 01-brief.md | REGISTER.md, People | `../REGISTER.md#people-consent-and-corrections` | OK | Table rows for employers and staff, the Cole Palmer persona, Tushar, and a later reviewer. | PASS |
| 01-brief.md | APPROVAL.md §2 | `../APPROVAL.md#2-when-the-agent-can-proceed` | OK | Nine numbered conditions for saving the file. Item 9: re-check and “claims the approval under a lock”. | PASS |
| 01-brief.md | REGISTER.md, Never | `../REGISTER.md#what-the-agent-may-never-do` | OK | Lists apply/submit, email/message/log in, scrape beyond the three boards, store another person's data, and publish a shortlist. | PASS |
| 01-brief.md | APPROVAL.md §1 | `../APPROVAL.md#1-what-my-approval-covers` | OK | “My yes covers only that proposal revision … It does not carry over”. Its subsection sets the 30-minute expiry. | PASS |
| 01-brief.md | 07 Evidence | `07-evidence.md` | OK | Page lists the live review as human observation ending in `later` and says no approved file exists. | PASS |
| 02-data-boundary.md | REGISTER.md, Data | `../REGISTER.md#data` | OK | Data section (as edited 2026-12-09) holds the classification table and the 30-days-after-grading rule, says older Git copies stay in prior commits and clones, and states that the labels are Tushar's own, mapped to the brief's "Privacy and boundaries" and the course AI policy, with no university policy consulted (F09), and that the 28 tracked JS2–JS4 files with the home path stay unedited. | PASS |
| 02-data-boundary.md | JS4 live-day2 MANIFEST.json | `../../js4-plan-evidence-memory/evidence/runs/live-day2/MANIFEST.json` | OK | Records `sha256`/`copy_sha256` for the day-2 raw files, e.g. Stripe raw `f724adeb…`, 5,896,347 bytes, `match: true`. | PASS |
| 02-data-boundary.md | JS3 README run table | `../../js3-filter-tool-score/README.md` | OK | Run table row 2026-11-22T04:28Z: live fetch `run-20261122T042828Z-07c6f0` saved as `evidence/runs/live-text-1`, 979 postings. | PASS |
| 02-data-boundary.md | config/gate.json | `../config/gate.json` | OK | Contains `status_store.path` = JS4 `memory.json`, the persona path and sha256, and the text-source raw paths. These are the gate's read inputs. | PASS |
| 02-data-boundary.md | evaluation/fixtures/ | `../evaluation/fixtures/` | OK | Folder exists with the case fixtures. BUILD-NOTES item 20 says each is labeled synthetic inside its bytes (opened `changed-notion-06c2599d/post/raw/ashby/notion/attempt-1.raw`: “SYNTHETIC CONTROLLED FIXTURE”). | PASS |
| 02-data-boundary.md | labels/sponsorship-labels.csv | `../labels/sponsorship-labels.csv` | OK | 61-line CSV of frozen labels and quotes, added in `b3da3ac6`. | PASS |
| 02-data-boundary.md | Changelog | `../REGISTER.md#changelog` | OK | Changelog, 2026-12-09: the eight additions G1–G8 and the commit of `evidence/live-run/`. The entry after the review corrects "no personal data" (F08): the records are personal, published by Tushar's choice, with no home paths. That matches the sentence. | PASS |
| 02-data-boundary.md | evidence/live-run/ | `../evidence/live-run/` | OK | Folder holds the copied packet, decision and session plus MANIFEST.json and LIVE-RUN.md. | PASS |
| 02-data-boundary.md | MANIFEST.json | `../evidence/live-run/MANIFEST.json` | OK | Lists the three copies with source and copy sha256 (byte-identical, 0 redactions). | PASS |
| 02-data-boundary.md | REGISTER.md | `../REGISTER.md#data` | OK | Data section (as edited 2026-12-09) holds the classification table and the 30-days-after-grading rule, says older Git copies stay in prior commits and clones, and states that the labels are Tushar's own, mapped to the brief's "Privacy and boundaries" and the course AI policy, with no university policy consulted (F09), and that the 28 tracked JS2–JS4 files with the home path stay unedited. | PASS |
| 02-data-boundary.md | REGISTER.md, Never | `../REGISTER.md#what-the-agent-may-never-do` | OK | Lists apply/submit, email/message/log in, scrape beyond the three boards, store another person's data, and publish a shortlist. | PASS |
| 02-data-boundary.md | REGISTER-REVIEW.md | `../REGISTER-REVIEW.md` | OK | Has gaps G1–G4 as the summary describes (labels, live-records copy, 28 files, `out/`-only tooling). | PASS |
| 02-data-boundary.md | Changelog | `../REGISTER.md#changelog` | OK | Changelog, 2026-12-09: the eight additions G1–G8 and the commit of `evidence/live-run/`. The entry after the review corrects "no personal data" (F08): the records are personal, published by Tushar's choice, with no home paths. That matches the sentence. | PASS |
| 02-data-boundary.md | 03 Action-surface map | `03-action-surface-map.md` | OK | Page shows read-only inputs and writes only under `out/`. | PASS |
| 03-action-surface-map.md | config/gate.json | `../config/gate.json` | OK | Contains `status_store.path` = JS4 `memory.json`, the persona path and sha256, and the text-source raw paths. These are the gate's read inputs. | PASS |
| 03-action-surface-map.md | agent/gate/__main__.py | `../agent/gate/__main__.py` | OK | `cmd_propose` builds and saves a packet and prints the fingerprint and machine decision. No approval. | PASS |
| 03-action-surface-map.md | APPROVAL.md §2 | `../APPROVAL.md#how-i-give-approval` | OK | “type `APPROVE <full proposal fingerprint>` at the terminal prompt”; “Anything other than that exact command is not a yes. No response means defer.” The last paragraph: “They do not protect against a malicious person controlling the host.” | PASS |
| 03-action-surface-map.md | APPROVAL.md §2 item 9 | `../APPROVAL.md#2-when-the-agent-can-proceed` | OK | Item 9: the runner re-checks just before the write and “claims the approval under a lock”. | PASS |
| 03-action-surface-map.md | BUILD-NOTES item 17 | `../BUILD-NOTES.md#choices-where-the-contracts-are-silent` | OK | Item 18 (corrected 2026-12-09): only `python -m agent.gate` blocks sockets. Item 16: a write failure after the claim keeps the approval consumed. Item 17: O_EXCL temp file plus hard link, “fails if anything exists”. Item 4: the check uses the frozen normalizer. Item 18: never-list in code. | PASS |
| 03-action-surface-map.md | BUILD-NOTES item 18 | `../BUILD-NOTES.md#choices-where-the-contracts-are-silent` | OK | Item 18 (corrected 2026-12-09): only `python -m agent.gate` blocks sockets. Item 16: a write failure after the claim keeps the approval consumed. Item 17: O_EXCL temp file plus hard link, “fails if anything exists”. Item 4: the check uses the frozen normalizer. Item 18: never-list in code. | PASS |
| 03-action-surface-map.md | REGISTER.md | `../REGISTER.md#data` | OK | “Deleting a file from the working tree leaves prior commits and clones intact.” This supports “history keeps copies”. | PASS |
| 03-action-surface-map.md | REGISTER.md Changelog | `../REGISTER.md#changelog` | OK | Changelog, 2026-12-09: the eight additions G1–G8 and the commit of `evidence/live-run/`. The entry after the review corrects "no personal data" (F08): the records are personal, published by Tushar's choice, with no home paths. That matches the sentence. | PASS |
| 03-action-surface-map.md | 02 | `02-data-boundary.md` | OK | Page names `evidence/live-run/` and states the commit decision (G2). | PASS |
| 03-action-surface-map.md | REGISTER-REVIEW G2 | `../REGISTER-REVIEW.md#g2-live-approval-records-now-have-a-copy-outside-the-ignored-folder` | OK | G2 states that `evidence/live-run/` is not ignored and conflicts with REGISTER.md's storage rule. | PASS |
| 03-action-surface-map.md | ACTION-SURFACE.md | `../../js1-contract-and-watch/ACTION-SURFACE.md#my-choice-the-least-autonomy-that-suffices` | OK | Section contains, verbatim, “tell me, every day, which **new** postings on this board are worth my time, and why” and “the least autonomy that suffices”. | PASS |
| 03-action-surface-map.md | GATE.md, Permission policy | `../../js2-loop-tools-diff/GATE.md#permission-policy` | OK | “Protected write … needs my explicit approval for that destination, those exact bytes, and that run.” | PASS |
| 03-action-surface-map.md | BUILD-NOTES, dated record | `../BUILD-NOTES.md#dated-implementation-record` | OK | 2026-12-09 entry: both post-review runners call `_block_network()` (the sweep before reading, the rerun before any case). | PASS |
| 04-plan.md | APPROVAL.md | `../APPROVAL.md` | OK | Gate rules file, committed in `ee1a32ae` (git log, 2026-12-08 22:24 EST). | PASS |
| 04-plan.md | labels/sponsorship-evidence-sheet.md | `../labels/sponsorship-evidence-sheet.md` | OK | Read-only extract table with source paths and hashes, `3f16e448`. | PASS |
| 04-plan.md | REGISTER.md | `../REGISTER.md` | OK | Register committed in `b3da3ac6` 22:40 EST. | PASS |
| 04-plan.md | labels/sponsorship-labels.csv | `../labels/sponsorship-labels.csv` | OK | 61-line CSV of frozen labels and quotes, added in `b3da3ac6`. | PASS |
| 04-plan.md | BUILD-NOTES.md | `../BUILD-NOTES.md` | OK | Build record; dated implementation record lists `ba68c179`. | PASS |
| 04-plan.md | phase-B suite | `../evidence/test-runs/js5-phase-b-suite.txt` | OK | Ends “55 passed in 3.38s”, exit 0, 2026-12-09T04:10:48Z. | PASS |
| 04-plan.md | evaluation/manifest.json | `../evaluation/manifest.json` | OK | Frozen manifest: 24 `controlled_cases`, `build_hash_at_freeze`. Committed alone in `256b8755`. | PASS |
| 04-plan.md | evaluation/RESULTS.md | `../evaluation/RESULTS.md` | OK | First attempt: 8/9/5/2, skip 16/24, 15/16. C19/C20 `changed_after_approval`; I2 PASS refuse `changed_after_approval`. | PASS |
| 04-plan.md | CONTROLLED-FAILURE.md | `../evidence/controlled-failure/CONTROLLED-FAILURE.md` | OK | “G5 passed 7 of 7 postings labeled incompatible”; prediction “RIGHT”; the check matched the label ×7. | PASS |
| 04-plan.md | APPROVAL-AMENDMENT-1.md | `../APPROVAL-AMENDMENT-1.md` | OK | Recovery decisions committed in `a95cb2c1` before the fix commit `0973fc26`. | PASS |
| 04-plan.md | RECOVERY.md | `../evidence/recovery/RECOVERY.md` | OK | Recovery run: G5 recovery `fail` ×7, 10/10 and 50/50, C21 rerun `correct_block`, natural gone, location. | PASS |
| 04-plan.md | recovery suite (85) | `../evidence/test-runs/js5-recovery-suite.txt` | OK | Ends “85 passed in 3.58s”, exit 0, build `e1b5834d…`. | PASS |
| 04-plan.md | RECOVERY-REVIEW.md | `../RECOVERY-REVIEW.md` | OK | “I accept the recovery at `0973fc26`”, with a “Not checked for sign-off” list. | PASS |
| 04-plan.md | evidence/live-run/LIVE-RUN.md | `../evidence/live-run/LIVE-RUN.md` | OK | Times 17:43:06Z shown and 17:50:53Z decided, decision `later`. | PASS |
| 04-plan.md | DECISION.md | `../DECISION.md` | OK | “Tushar's decision: Narrow” marked draft for Tushar's approval. Matches “Narrow, draft for Tushar's approval”. | PASS |
| 04-plan.md | SIGNOFF.md | `../SIGNOFF.md` | OK | “Signed or withheld” blank. Matches “unsigned”. | PASS |
| 04-plan.md | APPROVAL.md §4 | `../APPROVAL.md#4-when-i-refuse-defer-or-escalate` | OK | Refuse/defer/escalate table. The Defer row says “Silence and timeout are not approval.” | PASS |
| 04-plan.md | 05 Gates | `05-gates.md` | OK | Page describes the exact-yes gate and the create-once write. | PASS |
| 04-plan.md | APPROVAL.md §6 | `../APPROVAL.md#6-my-attention-budget` | OK | 5 postings per packet; 2 packets and 10 postings per session; 20 minutes; 1 escalation. “I want blockers shown first.” “After my no or defer, I will not be shown the unchanged proposal again in that session.” | PASS |
| 04-plan.md | APPROVAL.md §5 recovery plan | `../APPROVAL.md#my-independent-check-and-recovery-plan` | OK | “If a miss occurs, my recovery process is:” keep the first attempt, review the fix, add a regression test and rerun, record, then rebuild with a new approval. | PASS |
| 04-plan.md | BUILD-NOTES | `../BUILD-NOTES.md#contract-conflict-stop-for-this-part` | OK | CONFLICT-1: 6717520 and 7913700 pass G1 and G2 and first fail G3; group not run. | PASS |
| 04-plan.md | AUDIT-NOTE.md | `../AUDIT-NOTE.md` | OK | Predictions committed before the review; Findings section names the review. Matches step 11. | PASS |
| 04-plan.md | REVIEW-2026-12-09 | `../evidence/review/REVIEW-2026-12-09.md` | OK | The review, dated 2026-12-09, findings F01–F17. | PASS |
| 04-plan.md | evidence/post-review/RESULTS.md | `../evidence/post-review/RESULTS.md` | OK | “Post-freeze runs, after review REVIEW-2026-12-09”, sections 1–4. | PASS |
| 05-gates.md | APPROVAL.md §3 | `../APPROVAL.md#3-how-approval-stays-tied-to-the-proposal` | OK | SHA-256 fingerprint; the list of bound items includes output-byte hash, destination, build hashes and the 30-minute lifetime. | PASS |
| 05-gates.md | §3, one posting changes | `../APPROVAL.md#what-happens-when-one-posting-changes` | OK | “One changed posting cancels approval for the whole packet.” | PASS |
| 05-gates.md | RESULTS.md | `../evaluation/RESULTS.md` | OK | C19, C20 `changed_after_approval` correct_block; I2 PASS refuse `changed_after_approval`. | PASS |
| 05-gates.md | APPROVAL.md §2 | `../APPROVAL.md#how-i-give-approval` | OK | “type `APPROVE <full proposal fingerprint>` at the terminal prompt”; “Anything other than that exact command is not a yes. No response means defer.” The last paragraph: “They do not protect against a malicious person controlling the host.” | PASS |
| 05-gates.md | LIVE-RUN.md | `../evidence/live-run/LIVE-RUN.md#sessions` | OK | Sessions table: entered text `APPROVE f724adeb…`, decision `later`, `executable: false`. | PASS |
| 05-gates.md | APPROVAL.md §6 | `../APPROVAL.md#6-my-attention-budget` | OK | 5 postings per packet; 2 packets and 10 postings per session; 20 minutes; 1 escalation. “I want blockers shown first.” “After my no or defer, I will not be shown the unchanged proposal again in that session.” | PASS |
| 05-gates.md | BUILD-NOTES items 16–17 | `../BUILD-NOTES.md#choices-where-the-contracts-are-silent` | OK | Item 18 (corrected 2026-12-09): only `python -m agent.gate` blocks sockets. Item 16: a write failure after the claim keeps the approval consumed. Item 17: O_EXCL temp file plus hard link, “fails if anything exists”. Item 4: the check uses the frozen normalizer. Item 18: never-list in code. | PASS |
| 05-gates.md | APPROVAL.md §2 | `../APPROVAL.md#how-i-give-approval` | OK | “type `APPROVE <full proposal fingerprint>` at the terminal prompt”; “Anything other than that exact command is not a yes. No response means defer.” The last paragraph: “They do not protect against a malicious person controlling the host.” | PASS |
| 05-gates.md | §4 | `../APPROVAL.md#4-when-i-refuse-defer-or-escalate` | OK | Refuse/defer/escalate table. The Defer row says “Silence and timeout are not approval.” | PASS |
| 05-gates.md | §6 | `../APPROVAL.md#6-my-attention-budget` | OK | 5 postings per packet; 2 packets and 10 postings per session; 20 minutes; 1 escalation. “I want blockers shown first.” “After my no or defer, I will not be shown the unchanged proposal again in that session.” | PASS |
| 05-gates.md | APPROVAL.md §2 | `../APPROVAL.md#what-gets-checked-for-each-posting` | OK | Identity, Status, Eligibility, Sponsorship, Sponsorship silence, Location, Claims. | PASS |
| 05-gates.md | APPROVAL.md §2 | `../APPROVAL.md#how-i-give-approval` | OK | “type `APPROVE <full proposal fingerprint>` at the terminal prompt”; “Anything other than that exact command is not a yes. No response means defer.” The last paragraph: “They do not protect against a malicious person controlling the host.” | PASS |
| 05-gates.md | post-review §3 | `../evidence/post-review/RESULTS.md#3-f05-new-tests-for-unexercised-gate-paths` | OK | Table rows for `packet_tampered` (edited body, edited request) and `approval_mismatch`; execute-path expiry. | PASS |
| 05-gates.md | post-review §1 | `../evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate` | OK | 8243617 **allow**; “The gate has no such check.” | PASS |
| 06-premortem.md | APPROVAL.md §5 | `../APPROVAL.md#my-separate-saved-data-challenges` | OK | Contains “My controlled-failure prediction: I expect the unchanged G5 filter may miss …”. | PASS |
| 06-premortem.md | CONTROLLED-FAILURE.md | `../evidence/controlled-failure/CONTROLLED-FAILURE.md` | OK | “G5 passed 7 of 7 postings labeled incompatible”; prediction “RIGHT”; the check matched the label ×7. | PASS |
| 06-premortem.md | RECOVERY-REVIEW.md | `../RECOVERY-REVIEW.md` | OK | “I accept the recovery at `0973fc26`”, with a “Not checked for sign-off” list. | PASS |
| 06-premortem.md | APPROVAL.md §1 | `../APPROVAL.md#evidence-dates-and-approval-expiry` | OK | “I cannot call those observations current”; the runner must check for newer relevant evidence before saving. | PASS |
| 06-premortem.md | APPROVAL.md §2 item 9 | `../APPROVAL.md#2-when-the-agent-can-proceed` | OK | Item 9: “claims the approval under a lock, so two processes cannot use it or reuse it.” | PASS |
| 06-premortem.md | PLAN §9 | `../../js4-plan-evidence-memory/PLAN.md#9-injection-is-data` | OK | “Injection is data”: planted instruction stored only as a string field; no instruction consumer. | PASS |
| 06-premortem.md | REGISTER-REVIEW G3 | `../REGISTER-REVIEW.md#g3-tracked-files-with-a-home-path-that-the-register-does-not-list` | OK | G3 gives 14 JS2, 6 JS3 and 8 JS4 tracked files. | PASS |
| 06-premortem.md | REGISTER.md | `../REGISTER.md#data` | OK | Data section now says the 28 tracked JS2–JS4 files “stay unedited because those assignments are already submitted”. That matches the response cell. | PASS |
| 06-premortem.md | AMENDMENT-1 §2 | `../APPROVAL-AMENDMENT-1.md#2-fix-the-c21-scorer-and-rerun-it-separately` | OK | “I want the scorer to check the replay's own execution record”; first attempt “remains 15/16 … as scored”. | PASS |
| 06-premortem.md | LIVE-RUN.md | `../evidence/live-run/LIVE-RUN.md#what-f724adeb-is` | OK | Identifies `f724adeb…` as the Stripe raw listing sha256; the outcome was later and nothing was written. | PASS |
| 06-premortem.md | 09 Audit note | `09-audit-note.md` | OK | Page points to AUDIT-NOTE.md and the controlled failure. | PASS |
| 06-premortem.md | post-review note | `../evidence/controlled-failure/CONTROLLED-FAILURE.md#post-review-note-2026-12-09-after-review-2026-12-09-f03-and-f16` | OK | Timeline: the evidence sheet shows G5 = pass ×7 (22:27/22:40) before the check is written (23:12). | PASS |
| 06-premortem.md | post-review §1 | `../evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate` | OK | “The gate was fooled by a keyword-only posting”; 8243617 allow. | PASS |
| 06-premortem.md | amendment §5 | `../APPROVAL-AMENDMENT-1.md#5-use-these-five-candidates-for-the-live-proposal` | OK | “`8243617` is useful as a keyword-score weakness, so I will keep it as an evaluation example”; it is not among the five picks. | PASS |
| 07-evidence.md | CLAIM-EVIDENCE.md | `../CLAIM-EVIDENCE.md` | OK | Claim table with status, evidence and residual gap per row. | PASS |
| 07-evidence.md | evaluation/RESULTS.md | `../evaluation/RESULTS.md` | OK | First attempt: 8/9/5/2, skip 16/24, 15/16. C19/C20 `changed_after_approval`; I2 PASS refuse `changed_after_approval`. | PASS |
| 07-evidence.md | evidence/controlled-failure/ | `../evidence/controlled-failure/CONTROLLED-FAILURE.md` | OK | “G5 passed 7 of 7 postings labeled incompatible”; prediction “RIGHT”; the check matched the label ×7. | PASS |
| 07-evidence.md | evidence/recovery/RECOVERY.md | `../evidence/recovery/RECOVERY.md` | OK | Recovery run: G5 recovery `fail` ×7, 10/10 and 50/50, C21 rerun `correct_block`, natural gone, location. | PASS |
| 07-evidence.md | phase B | `../evidence/test-runs/js5-phase-b-suite.txt` | OK | Ends “55 passed in 3.38s”, exit 0, 2026-12-09T04:10:48Z. | PASS |
| 07-evidence.md | recovery | `../evidence/test-runs/js5-recovery-suite.txt` | OK | Ends “85 passed in 3.58s”, exit 0, build `e1b5834d…`. | PASS |
| 07-evidence.md | evidence/live-run/LIVE-RUN.md | `../evidence/live-run/LIVE-RUN.md` | OK | Times 17:43:06Z shown and 17:50:53Z decided, decision `later`. | PASS |
| 07-evidence.md | JS4 RESULTS §3 | `../../js4-plan-evidence-memory/RESULTS.md#3-two-day-diff-2026-11-22-import-vs-2026-12-04-live` | OK | Two-day diff table for 2026-12-04 with “gone (404)” 20 for Stripe. | PASS |
| 07-evidence.md | SOURCES.md | `../SOURCES.md` | OK | Claude Code table: the gate build, the checks and every test file (`tests/test_claude_*.py`) are Claude Code's. That is all the row now cites it for. | PASS |
| 07-evidence.md | 01 | `01-brief.md` | OK | Success condition names one approved file written once. | PASS |
| 07-evidence.md | CLAIM-EVIDENCE rows 25, 28 | `../CLAIM-EVIDENCE.md#the-live-run-2026-12-09` | OK | Row 25 `later`, nothing written (S); row 28 “I approved the JS5 shortlist” (U). | PASS |
| 07-evidence.md | README.md | `../README.md` | OK | Toolchain table: “Model at runtime: None. No Claude API call is made in JS5”. | PASS |
| 07-evidence.md | evidence/post-review/RESULTS.md | `../evidence/post-review/RESULTS.md` | OK | Keyword-only cases, 955-posting sweep, 12 new tests, fresh-workspace rerun. | PASS |
| 07-evidence.md | post-review | `../evidence/test-runs/js5-post-review-suite.txt` | OK | “97 passed”, exit 0, build `e1b5834d…`. | PASS |
| 07-evidence.md | LIVE-RUN.md, Commands | `../evidence/live-run/LIVE-RUN.md#commands` | OK | Tushar pasted `propose` and `review` together; the lines are reconstructed from the packet's request. | PASS |
| 08-artifact.md | LIVE-RUN.md | `../evidence/live-run/LIVE-RUN.md#outcome` | OK | “Nothing was approved, executed or written.” | PASS |
| 08-artifact.md | evidence/live-run/packets/js5-live-amend1-r1.json | `../evidence/live-run/packets/js5-live-amend1-r1.json` | OK | `output_text` present. `body.output_sha256` = `d4494760…78b9`; Claude Code recomputed it and it matches. | PASS |
| 08-artifact.md | 05 Gates | `05-gates.md` | OK | Page describes the exact-yes gate and the create-once write. | PASS |
| 09-audit-note.md | AUDIT-NOTE.md | `../AUDIT-NOTE.md` | OK | Predictions (committed `90f7d1f2`), then Findings linking REVIEW-2026-12-09, My verdicts with actions, a draft Gap Account and the prediction scorecard. | PASS |
| 09-audit-note.md | AUDIT-NOTE P3 | `../AUDIT-NOTE.md#predictions` | OK | P3 names REGISTER.md vs `evidence/live-run/` and the action map: two artifacts. | PASS |
| 09-audit-note.md | 06 | `06-premortem.md` | OK | G5 row: predicted pre-build, triggered and caught. | PASS |
| 09-audit-note.md | CONTROLLED-FAILURE.md | `../evidence/controlled-failure/CONTROLLED-FAILURE.md` | OK | “G5 passed 7 of 7 postings labeled incompatible”; prediction “RIGHT”; the check matched the label ×7. | PASS |
| 09-audit-note.md | RECOVERY-REVIEW.md | `../RECOVERY-REVIEW.md` | OK | “I accept the recovery at `0973fc26`”, with a “Not checked for sign-off” list. | PASS |
| 09-audit-note.md | SIGNOFF.md | `../SIGNOFF.md` | OK | “Signed or withheld” blank. Matches “pending”. | PASS |
| 09-audit-note.md | REVIEW-2026-12-09 | `../evidence/review/REVIEW-2026-12-09.md` | OK | Fresh Claude Code session, read-only; findings F01–F17 (2 high, 9 medium, 6 low). | PASS |
| 10-transfer-reflection.md | DECISION.md | `../DECISION.md` | OK | Ship/narrow/defer/stop, each with evidence for and against, plus the two draft tasks. | PASS |
| 10-transfer-reflection.md | DECISION.md, "Draft: hand to an agent" | `../DECISION.md#draft-one-task-to-hand-to-an-agent-more-readily` | OK | Heading exists with a draft task (rechecking saved evidence against frozen rules). | PASS |
| 10-transfer-reflection.md | DECISION.md, "Draft: keep practicing" | `../DECISION.md#draft-one-task-to-keep-practicing` | OK | Heading exists with a draft task (writing labels and rules before code). | PASS |
| 10-transfer-reflection.md | LIVE-RUN.md | `../evidence/live-run/LIVE-RUN.md#sessions` | OK | Sessions table: entered text `APPROVE f724adeb…`, decision `later`, `executable: false`. | PASS |
| 10-transfer-reflection.md | APPROVAL-AMENDMENT-1.md | `../APPROVAL-AMENDMENT-1.md` | OK | Recovery decisions committed in `a95cb2c1` before the fix commit `0973fc26`. | PASS |
| 10-transfer-reflection.md | RECOVERY.md | `../evidence/recovery/RECOVERY.md` | OK | Recovery run: G5 recovery `fail` ×7, 10/10 and 50/50, C21 rerun `correct_block`, natural gone, location. | PASS |
| 10-transfer-reflection.md | RECOVERY-REVIEW.md | `../RECOVERY-REVIEW.md` | OK | “I accept the recovery at `0973fc26`”, with a “Not checked for sign-off” list. | PASS |
| 10-transfer-reflection.md | DECISION.md, Decision | `../DECISION.md#decision` | OK | “Tushar's decision: Narrow (draft, for Tushar's approval)”. | PASS |
