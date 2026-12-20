# audit-note

Pavithra Prasad · INFO 7375 · JS5 · audit run and judged 2026-12-13 (times UTC)

## 1. My prediction, before the audit

[audit/prediction.md](../audit/prediction.md), committed alone in e5af3b6c at 19:57:02, before the auditor started at about 20:00. I predicted four weak spots: (1) approvals not provable, (2) Ramp checked by list only, (3) only one live run, and (4) in my own words, "I also expect the reviewer to question whether checking a posting's availability is enough to confirm that its details have not changed since approval." Items 1 to 3 I chose from a list Claude Code offered. Chapter 15 asks for artifact locations and reasons; my prediction named weak spots, not file locations.

## 2. The reviewer

A fresh Claude Code subagent, with no part in the build, given the brief and this folder, told to find what is wrong, weak, overstated or unproven, and told not to write files or touch the network. It was not shown my prediction. It shares a model family with the Claude Code that built this, so it is not fully independent. Its report as returned: [audit/claude-audit-2026-12-13.md](../audit/claude-audit-2026-12-13.md).

## 3. My judgment of each finding

My reply, in my own words:

> I agree with the findings, with three clarifications:
>
> * 6: Partly real. Claude predicting the results does not automatically invalidate the evaluation, but it reduces its independence.
> * 8: Using the same websites does not make the live check dependent, provided it fetches fresh data without relying on the agent's cached results.
> * 9: The drill still demonstrates that the release check catches stale data, but its coverage is limited. The unused approval should be revoked and tested.
>
> I accept the remaining findings and want the limitations documented honestly rather than hidden through wording changes.

Claude Code explained each finding in plain words and suggested a verdict before I replied. Following my last sentence, every limitation is written down where it applies, marked "After the audit", and not only reworded away.

| # | Finding | Judgment | What was done | Where |
|---|---|---|---|---|
| 1 | Nothing shows a person typed a decision | genuine (I predicted it) | acknowledged: a trust assumption, not a lock; revised in part: revoke, pause and unpause now need my name at a terminal too (PLAN.md A6), which a program given a pseudo-terminal can still get around | APPROVAL.md section 11; REGISTER.md section 4; C07; SIGNOFF.md, Not checked 1 |
| 2 | The expiry trusts the time in raw file names | genuine | acknowledged; the drill made old lists look fresh exactly this way; the wrong-version test builds the expiry by hand | APPROVAL.md sections 2 and 12; FAILURE.md section 8 |
| 3 | Scope is copied into the decision and never recomputed | genuine | revised: release now recomputes the scope hashes and refuses on a change (PLAN.md A6, test_a_changed_setup_since_my_yes_is_refused); L2's release, after the audit, was its first live use and found no change (C26); README and the brief state the limit for the earlier runs | APPROVAL.md section 6, item 4; README.md; [brief](brief.md) |
| 4 | The removed claim C15 is still said in other words | genuine | acknowledged; README and the brief say what "open" means, and Ramp is list-only; the released files keep their header as records, with a note | [artifact](artifact.md); CLAIMS.md |
| 5 | A rule was loosened after the runs without saying so | genuine | acknowledged: the committed never-list line was broken by every release Claude Code ran; the change is now dated and explained | REGISTER.md section 5; APPROVAL.md section 11; PLAN.md A5 |
| 6 | The evaluation set is mostly Claude's work, and weak | partly genuine (my words above) | acknowledged: Claude Code drafted the expected results and its predictions matched all 20; P07 tests the rule-based filter, not the Claude step | C03; [gates](gates.md) |
| 7 | check_claims.py mostly re-reads the agent's own logs | genuine | acknowledged | CLAIMS.md, "What the checker can and cannot show" |
| 8 | The live check is independent in code only | partly genuine (my words above) | defended: it makes fresh requests, uses no cache or memory and imports no agent code (test_it_imports_nothing_from_the_agent); acknowledged: it compares the title and location the agent supplied, its answer is saved by agent code, and the proposal file is read three times | C08; independent/recheck_live.py |
| 9 | The drill shows less than it seems; the drill approval was never revoked | genuine (my words above) | revised: I revoked the approval at 20:14:50 in my Terminal, and releasing that batch again at 20:17:10 was refused before any live check (C22); acknowledged: any Spotify posting would have come back closed that day | FAILURE.md sections 7 and 8 |
| 10 | REGISTER.md describes stops the code does not have | genuine | acknowledged in place: the unknown-data stop is a rule I follow; revised: unpause now needs my name at a terminal (A6); no command re-offers a deferred posting; three rows added to the data table (release records, drill copies, my screenshots) | REGISTER.md sections 2, 4 and 7; [data-boundary](data-boundary.md) |
| 11 | Missing pages; "before any gate code" cannot be shown; a weak screen test | genuine | the pages are written now; the drafting order is stated as unprovable (PREDICTIONS.md is left as committed); test_every_value_is_on_the_review_screen uses a substring match and is left as it is | this note; APPROVAL.md and REGISTER.md notes |

No finding was judged a false positive.

## 4. My prediction against the findings

| My prediction | Found? | Where |
|---|---|---|
| 1. Approvals not provable | yes | finding 1 |
| 2. Ramp checked by list only | partly | inside findings 4 and 8, not as a finding of its own |
| 3. Only one live run | no | not raised; after the audit I made a second live run, L2, with my Expected committed first (C24) |
| 4. Availability is not the same as unchanged details | partly | finding 8: the check compares only the title and location the agent supplied; the auditor did not mention pay |

Not predicted by me: findings 2, 3, 5, 6, 7, 9, 10 and 11. The two the auditor rated high that I did not see were about mechanisms I trusted: the expiry (finding 2) and the scope (finding 3).

## 5. The upstream example I adapted

The course's Chapter 13 reference gate, [lessons/13-evaluation-and-approval-gates/code/main.py](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/a8629ce1/lessons/13-evaluation-and-approval-gates/code/main.py) (repository commit a8629ce1, 2026-09-06): six required fields, a sha256 over the sorted proposal JSON, and `approved()` that needs `approved is True`, a non-empty approver and a matching fingerprint.

My changes, with the evidence that each works:
- The fingerprint covers the whole canonical proposal, not only the six fields (test_wrong_version_hashing_only_the_six_fields; C09).
- A choice per posting, and only the exact string "approve" counts (test_wrong_version_truthy_approved).
- The approver must be a listed person with that right, not any non-empty name (test_my_test_3, test_wrong_version_approver_kind_not_checked).
- Expiry, one use, revocation and pause (test_expiry_is_exact_to_the_second, test_used_survives_a_restart, test_wrong_version_check_then_use_race, C10, C11, C22).
- A changed proposal is STALE, with the changed paths named (test_my_test_1; C09).
- An independent live check at release, before anything is written (test_my_test_4; C08, C12, C13).

## 6. Gap Account

The issue the review did not settle: who did the human steps. The auditor said it could not tell who typed my decisions, confirmed the evaluation answers, approved the commits or made my hand checks, because all of it rests on records an AI could write. Nothing in this folder settles it either (C07, narrowed; C21, unsupported).

What could help: a reviewer of another kind who sees the steps happen, for example a classmate or the TA watching me review in my Terminal, or a screen recording of that session; or a decision signed with a key only I hold. Rohan's view is a second thing no reviewer of files can reach: whether the two released jobs suit him. He is simulated, so nobody can.

Who stays accountable: me. I made the decisions and I sign for them (SIGNOFF.md).

Observed miss or inherent limit: the human steps are a limit of any reviewer that only reads files, human or AI, because the files cannot show who produced them. The missed "only one live run" is an observed miss by one reviewer on one day; it does not show that no model could see it.

## 7. What was tested, what was not, and my decisions

- The casebook of the one controlled failure (prediction, input, action, reported outcome, independently observed outcome, gap): [FAILURE.md](../FAILURE.md).
- Tested: 267 unit tests, 5 of them for the gate fixes made after L2 (PLAN.md A8, offline only); all 28 claims in CLAIMS.md (independent/check_claims.py: 21 recomputed, 6 marked unsupported, C15 removed); two live runs (L1, and L2 after the audit), three live-run batches released (two on L1, one on L2), a PLANTED change, the drill and its recovery, the revoke test; two PLANTED in-memory checks of gaps a ChatGPT grading pass reported (evidence/js5/two-gaps-planted.md); my hand checks MANUAL-01, MANUAL-02 and MANUAL-05 (evidence/js5/manual-checks.md).
- Not tested: the nine items under Not checked in [SIGNOFF.md](../SIGNOFF.md).
- My decisions: my predictions; my response to each plan review point; the expected results of the evaluation set; my six reviews (four on L1 and the drill, including the drill approval on purpose, and two on L2); the revoke; my judgment of each finding above; the decision in [transfer-reflection](transfer-reflection.md); the sign-off.
