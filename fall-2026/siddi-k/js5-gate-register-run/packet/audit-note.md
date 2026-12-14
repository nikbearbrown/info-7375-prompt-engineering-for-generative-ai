# Audit note

## 1. Siddi's predictions, written before the reviewer looked (09:52 ET, verbatim)

> Before the reviewer looks at my JS5 folder, I expect it to find the following issues:
>
> 1. Missing evidence for Radar's location. I expect the reviewer to flag the three-city claim because the saved Greenhouse records only show Seattle, and there is no saved evidence supporting the other locations.
>
> 2. Inconsistent approval scope. My original approval policy specified one approval per run, but the controlled-failure recovery introduced multiple approvals under the same run ID. Although the code now distinguishes real and seeded approvals, the reviewer may find that the documentation does not fully reflect this change.
>
> 3. Incomplete years-gate coverage. I expect the reviewer to find that phrases like "7 or more years" still bypass the experience filter, even after the v1.2 fix.
>
> 4. Overstated evaluation success. All five evaluation postings were skipped, but the set only contains postings that should be skipped. I expect the reviewer to question whether the agent is also missing suitable jobs.
>
> 5. Insufficient human verification. Some code changes were tested but not personally reviewed line by line. I expect the reviewer to identify a gap between passing automated tests and what I can personally verify.
>
> 6. Excessive deferrals. I expect the reviewer to question whether the high skip rate and split-verdict deferrals are making the agent less useful and consuming too much of my attention budget.

## 2. The review

A fresh Claude Code session (model claude-opus-5-5) reviewed an export of commit 3c15276f between 09:57:55 and
10:01:46 ET, with read-only tools and this file withheld; its tool log shows it never opened it. It reported 11
findings: [reviewer-findings.md](../evidence/audit/reviewer-findings.md "expects: I found 11 problems, ranked most serious first").

## 3. Siddi's judgment of each finding

At 10:10 ET Siddi wrote: "I need to see the actual 11 findings before classifying them as genuine or false
positives." At about 21:35 ET Siddi judged findings 1 and 2 (pasted, verbatim):

> 1 — Genuine. The gate does not recheck liveness at release. A posting could close after approval but before release, even within the 24-hour approval period.
>
> 2 — Genuine. Deferred postings have no implemented path back into the shortlist. A posting could become verifiable or have its disagreement resolved and still remain excluded.

All eleven, judged by Siddi (pasted, about 21:41 ET, verbatim):

> I am judging these findings against the version of the repository the reviewer originally examined, even if some of the issues have since been fixed.
>
> | Finding | Judgment | My reasoning |
> |---|---|---|
> | 1. Liveness at release | Genuine | A posting could close after approval without the saved fingerprint changing. |
> | 2. Deferred postings | Genuine | There was no implemented way to reconsider individual deferred postings, and the attention budget only applied to proposed postings. |
> | 3. Approver identity | Genuine | Checking a name string is not the same as authenticating me. Another process could provide my name and pass the check. |
> | 4. Board scope enforcement | Genuine | The condition existed in the code and tests but was not actually enforced by the release command. |
> | 5. Filter version mismatch | Genuine | The supervised run used v1.1, but the documentation described v1.2 as the version that produced the results. That affects reproducibility. |
> | 6. Human verification | Genuine | The eight answers covered the supplied field comparisons, not a complete independent review. The documentation should not overstate what was personally verified or hide the AI assistance. |
> | 7. Radar location mix-up | False positive in part | The unsupported location claim is a genuine problem, but I don't have enough evidence to conclude that two postings were confused. Removing the claim was appropriate regardless of its origin. |
> | 8. Weak claim checks | Genuine | Some checks confirmed only part of what the claims stated. C17 also failed to account for requests sent to Anthropic. |
> | 9. Evaluation limitations | Genuine | All five cases were designed to be skipped, so even a filter that rejects everything could pass. Counting deferrals as skips also doesn't establish that unsuitable postings were correctly refused. |
> | 10. Personal data and retention | Genuine | The committed approval records contain personal information, contradicting the packet's statement. The retention period and deletion procedure also need to be more specific. |
> | 11. Documentation errors | Genuine | These are relatively minor errors, but accurate terminology, file paths and timestamps matter when someone is auditing the project. |

**Predicted vs found (Claude's tally from the two lists, for Siddi to check):** Siddi predicted six findings at 09:52
ET. The reviewer raised the Radar location evidence (prediction 1; findings 6–7), the thin human verification
(prediction 5; finding 6), the evaluation set's limits (prediction 4; finding 9) and deferrals (prediction 6;
finding 2). It did not raise prediction 2 (approval-scope documentation) as such, or prediction 3 ("7 or more
years"). It raised five things Siddi did not predict: findings 1, 3, 4, 5 and 10.

Siddi's decisions on findings 1 and 2 (pasted, ~21:35 ET, verbatim):

> Finding 1 — Fix today.
>
> I would recheck liveness immediately before release. If a posting is gone, its liveness cannot be confirmed, or the approved evidence has changed, I would block the release and require a refreshed proposal and approval. The 24-hour expiry alone isn't enough to guarantee that a posting remains available.
>
> Finding 2 — Leave open for now.
>
> I would document this as a limitation. Deferred postings should eventually have a way back into consideration after new evidence or human review resolves the original issue. However, I don't want to introduce another approval workflow without properly testing it. For now, I would reconsider those postings in a fresh run.

## 4. Gap Account (Siddi, 10:10 ET, verbatim)

> The reviewer could examine my code, documentation and saved evidence, but it couldn't verify everything that happened outside the repository. It couldn't independently confirm whether I personally checked the job postings, understood every code change or made every decision without AI assistance.

## 5. What to fix and what to leave open (Siddi, pasted 10:10 ET, verbatim)

> Based on the problems already identified during JS5, my preferences would be:
>
> | Known issue | My decision | Reason |
> |---|---|---|
> | Approval policy and implementation inconsistency | Fix today | The documentation should accurately reflect how real and seeded approvals are handled. |
> | Missing support for "7 or more years" | Fix today | This is a known weakness with a specific regression test that can be added. |
> | Unsupported Radar location claim | Keep removed | I don't have sufficient evidence to support it. |
> | Keyword-based false positives | Leave open | Improving semantic filtering requires broader testing rather than another rushed rule change. |
> | Lack of positive evaluation cases | Leave open | The current evaluation demonstrates skipping unsuitable jobs, not retaining suitable ones. |
> | Excessive deferrals | Leave open | I need more supervised runs before changing the filtering thresholds. |
> | Incomplete personal code review | Document honestly | Passing tests cannot substitute for my own understanding of the implementation. |
>
> I would prioritize problems affecting approval integrity and evidence accuracy.

## 6. Sign-off (Siddi's final version; the 10:10 working version is in commit 4bbe13ac)

Verbatim:

```text
Sign-off — Job-Search Agent 5
Checked:      The supplied eight posting-field comparisons, the reported controlled-failure results, recovery
              results and evaluation outcomes. The latest automated report records 33 passing tests: 18 gate
              tests, six independent-check tests and nine years-gate tests. It also records 21 passing claim
              checks and 70 passing link checks.
How:          Through supplied evidence comparisons, automated tests, fingerprint recomputation and assistance
              from Claude and ChatGPT.
Cleared by:   Siddi Kommuri is the named approver in the original and seeded approval records. The approval
              reasoning was AI-assisted, and the --by parameter checks the supplied name rather than
              independently authenticating the approver.
Not checked:  (added ~21:41 ET)
              * I haven't reviewed every line of the final gate, independent check and release-time liveness
                implementation.
              * I haven't independently reproduced all 37 automated tests.
              * I haven't evaluated how often the agent incorrectly rejects suitable postings.
              * I haven't independently verified the external AI provider's data-retention practices.
              * I haven't checked whether deferred postings become eligible in subsequent runs.
Not claiming: I am not claiming that the agent is fully reliable or autonomous. The five evaluation cases
              demonstrate its ability to skip specific unsuitable postings, but they do not establish its overall
              accuracy. The agent still requires human supervision, and release-time verification cannot
              guarantee that a posting will remain available afterward.
Signed or withheld: Withheld — Siddi Kommuri, December 13, 2026.
```

The sign-off was assembled from Siddi's messages at about 21:35 ET (Checked, How, Cleared by) and about 21:41 ET
(Not checked, Not claiming, final line), all pasted.

*Claude's note (committed 21:38 ET):* after the finding-1 fix at 21:36 ET there are 37 tests (4 more in
`tests/test_release_recheck.py`), all passing (`evidence/tests-latest.txt`); the 33 above was the count when Siddi wrote it.

## 7. What changed after the review (Claude, 10:16 ET)

Done under Siddi's two "Fix today" items and Siddi's priority on "approval integrity and evidence accuracy" (§5).
Siddi has not yet judged the findings (§3); this records what was changed, not whether each finding is genuine.

| Finding | What happened |
|---|---|
| 1. Liveness not looked up again at release | **Fixed at 21:36 ET, Siddi's decision (§3):** `release` re-checks every shortlisted posting against the board list and its lookup and refuses unless all are live (`js5/recheck.py`, 4 tests). Real release at 02:36Z: both live, released (`evidence/controlled-failure/12-release-recheck-console.txt`). |
| 2. Deferred postings have no way back; escalation routes nowhere | **Open, Siddi's decision (§3):** reconsidered in a fresh run. Claude's wrong claim that SYN-04 takes a review slot was corrected (REPORT.md, 10:03 ET). |
| 3. "Siddi only" is a name check | Documented as such in README.md, action-surface-map.md and APPROVAL.md. Not changed in code. |
| 4. Boards-in-scope check never ran | **Fixed:** `check` and `release` pass the configured boards (`evidence/controlled-failure/11-boards-scope-console.txt`). |
| 5. Filter v1.2 vs the v1.1 run | artifact.md and README.md now say the run used v1.1 and how to reproduce it (commit e598313b). |
| 6. The pre-approval check is thinner than presented | README.md and evidence.md now say exactly which 8 rows Siddi answered, and that the sheet's column was left empty. |
| 7. The three cities belong to another posting | Confirmed by Claude: 'New York, Seattle, South San Francisco HQ' is stripe:8194283's location. Added to C18's removal reason. |
| 8. Claim checks weaker than claims | C3, C5 and C8 now check what they say; C4 split; C17 reworded (it was false); missing text is now UNSUPPORTED; noted that Claude wrote both claims and checks. 21 of 21 supported. |
| 9. Evaluation set cannot embarrass much; deferrals counted as skips | Caveat added to evidence.md. Positive cases left open (Siddi, §5). |
| 10. data-boundary.md contradicted REGISTER | Corrected. Retention period and deletion method stay open (REGISTER is Siddi's). |
| 11. Small errors | Test comment, `links.py` docstring and README (when the independent check was written) fixed. |
| Siddi: "7 or more years" | **Fixed** in filter v1.2 (v1.1 unchanged), with tests; impact re-checked: 28 postings gain a requirement, none lowered, still 2 verdicts changed. |
| Siddi: approval documentation | APPROVAL.md now ends with what the gate does about real and seeded approvals, and what it does not enforce. |

Tests: 33 of 33 pass (`evidence/tests-latest.txt`). Links: 70, 0 not OK. Claims: 21 supported, 1 removed.
