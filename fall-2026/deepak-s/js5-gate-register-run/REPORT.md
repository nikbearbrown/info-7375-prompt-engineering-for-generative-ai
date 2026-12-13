# REPORT.md: the supervised run of 2026-12-13

> Job-Search Agent 5. Deepak Kumaran T S. Written by Claude Code (claude-opus-5-5) from committed records.
>
> How this report is checked:
> - Every bullet, and every line with a number, is a claim, and carries the record that supports it in an evidence marker.
> - `python3 scripts/claims_check.py REPORT.md` resolves every marker and fails on any claim without a record.
> - The claim graph is in CLAIMS.md and evidence/claims/graph.md.

## Collection (day 3)

- The day-3 collection run was a real run and ended INCOMPLETE with exit code 3 [evidence: runs/20261213T205808Z/summary.json#/exit_code = 3]
- It failed only on the deliberate bad board [evidence: runs/20261213T205808Z/summary.json#/cause = failed boards: greenhouse:stripe-js2-nonexistent (http_404)]
- It used 6 requests [evidence: runs/20261213T205808Z/summary.json#/requests_used = 6]
- The day-3 dataset holds 1247 postings [evidence: data/postings-20261213T205808Z.meta.json#/postings = 1247]
- Filter v1 kept 3 of the 1247 postings [evidence: evidence/phase3/filter_v1_20261213T205808Z.txt "1247 postings: keep 3"]
- On the whole day-3 run, filter v1 rejected 1244 of the 1247 postings, so almost everything was skipped before the gate [evidence: evidence/phase3/filter_v1_20261213T205808Z.txt "reject 1244"]

## The proposal and the gate

- The day-3 proposal holds 3 items, none over the attention budget of 5 [evidence: proposals/20261213T205808Z-v1.json#/attention_budget = 5] [evidence: proposals/20261213T205808Z-v1.json#/deferred_overflow = []]
- Its fingerprint is d050bba131b78012b888f10ff458200ae8d3908eda4d2ba6351bb82edd4e105c [evidence: proposals/20261213T205808Z-v1.json#/fingerprint = d050bba131b78012b888f10ff458200ae8d3908eda4d2ba6351bb82edd4e105c]
- It expires at 2026-12-15T20:58:08Z, 48 hours after the run started [evidence: proposals/20261213T205808Z-v1.json#/expires_at = 2026-12-15T20:58:08Z]
- A fresh lookup at each item's own endpoint returned HTTP 200 for greenhouse:stripe:8187574 [evidence: proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json#/lookups/greenhouse:stripe:8187574/status = 200]
- The fresh lookup for greenhouse:stripe:8243617 returned HTTP 200 [evidence: proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json#/lookups/greenhouse:stripe:8243617/status = 200]
- The fresh lookup for lever:palantir:636fc05c-d348-4a06-be51-597cb9e07488 returned HTTP 200 [evidence: proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json#/lookups/lever:palantir:636fc05c-d348-4a06-be51-597cb9e07488/status = 200]
- Deepak recorded APPROVE for this proposal, with his reason verbatim [evidence: approvals/approvals.json#/records/0/verdict = APPROVE] [evidence: approvals/approvals.json#/records/0/approver = Deepak Kumaran T S]
- The gate run just after the approval returned APPROVE, but it reused the lookups taken before the approval and was not an after-approval check [evidence: proposals/20261213T205808Z-v1/gate-after-approval-check.json#/verdict = APPROVE] [evidence: proposals/20261213T205808Z-v1/gate-after-approval-check.json#/after_approval = false]
- The real pre-action check, with fresh lookups taken after the approval, returned APPROVE with 3 approved items [evidence: proposals/20261213T205808Z-v1/gate-pre-action-fresh.json#/after_approval = true] [evidence: proposals/20261213T205808Z-v1/gate-pre-action-fresh.json#/verdict = APPROVE] [evidence: proposals/20261213T205808Z-v1/gate-pre-action-fresh.json#/approved_keys/2 = lever:palantir:636fc05c-d348-4a06-be51-597cb9e07488]

## Fingerprint demonstration (SEEDED)

- A SEEDED copy of the proposal with one title changed has fingerprint a17e0291fdbf39b0d51091f943112b24becff8ab40ec7192fc7e7d58494a7af2 [evidence: proposals/SEEDED_changed_20261213T205808Z-v1.json#/fingerprint = a17e0291fdbf39b0d51091f943112b24becff8ab40ec7192fc7e7d58494a7af2]
- The gate refused Deepak's old approval for it [evidence: proposals/SEEDED_changed_20261213T205808Z-v1/gate-old-approval.json#/verdict = REFUSE] [evidence: proposals/SEEDED_changed_20261213T205808Z-v1/gate-old-approval.json#/reasons/0 = fingerprint mismatch: approvals name d050bba131b7, this proposal is a17e0291fdbf]

## Evaluation set

- The agent skipped 7 of 10 real items it evaluated, a skip rate of 0.7 [evidence: evaluation/day3-real.json#/skipped = 7] [evidence: evaluation/day3-real.json#/evaluated = 10] [evidence: evaluation/day3-real.json#/skip_rate = 0.7]
- Both dead postings were refused on a fresh HTTP 404 [evidence: evaluation/day3-real.json#/items/0/checks/fresh_lookup/status = 404] [evidence: evaluation/day3-real.json#/items/1/checks/fresh_lookup/status = 404]
- Both location items were refused by the location at the source [evidence: evaluation/day3-real.json#/items/2/checks/location_at_source = nonmatch] [evidence: evaluation/day3-real.json#/items/3/checks/location_at_source = nonmatch]
- Both authorization items were escalated on their exact quote [evidence: evaluation/day3-real.json#/items/4/checks/authorization/quote = Active US Security clearance or eligibility and willingness to obtain a US Security clearance] [evidence: evaluation/day3-real.json#/items/5/checks/authorization/quote = This position requires authorization to work in the United States without employer sponsorship now or in the future]
- The keyword-only item greenhouse:stripe:8346831 was skipped only because it has closed: filter v1 still keeps it, so the agent did not catch the keyword-only match [evidence: evaluation/day3-real.json#/items/6/checks/filter_v1/decision = keep] [evidence: evaluation/day3-real.json#/items/6/checks/fresh_lookup/status = 404]
- The 3 day-3 keeps were approvable [evidence: evaluation/day3-real.json#/items/7/approvable = true] [evidence: evaluation/day3-real.json#/items/8/approvable = true] [evidence: evaluation/day3-real.json#/items/9/approvable = true]
- Deepak's adversarial item (SEEDED, keywords only in a company sentence) was skipped, 1 of 1, by the filter's role-word gate [evidence: evaluation/adversarial-seeded.json#/skipped = 1] [evidence: evaluation/adversarial-seeded.json#/items/0/checks/filter_v1/reasons/0 = no role word R01-R10 in the title]
- Counting the SEEDED item in the denominator, the agent skipped 8 of 11 [evidence: evaluation/day3-real.json#/skipped = 7] [evidence: evaluation/adversarial-seeded.json#/skipped = 1]

## Controlled failure

- After approval, a SEEDED closure of greenhouse:stripe:8243617 (a real 404 body) was caught by the fresh lookup: the gate returned REFUSE [evidence: proposals/20261213T205808Z-v1/gate-SEEDED-closure.json#/verdict = REFUSE] [evidence: proposals/20261213T205808Z-v1/gate-SEEDED-closure.json#/reasons/0 = greenhouse:stripe:8243617: closed after approval: fresh lookup HTTP 404]
- No item was approved for action after the closure [evidence: proposals/20261213T205808Z-v1/gate-SEEDED-closure.json#/approved_keys = []]
- The recovery proposal (2 items) has fingerprint b544c509cf4700ce9b1636cb31dcee1bff249499e016deb25545f71ba0cc1f22 and the old approval is refused for it [evidence: proposals/20261213T205808Z-v1-recovery.json#/fingerprint = b544c509cf4700ce9b1636cb31dcee1bff249499e016deb25545f71ba0cc1f22] [evidence: proposals/20261213T205808Z-v1-recovery/gate-old-approval.json#/verdict = REFUSE]
- Deepak reviewed the recovery and accepted it [evidence: CONTROLLED_FAILURE.md "Verdict:** Accept."]

## Tests and checks

- The full test suite passed: 889 tests [evidence: evidence/phase4/pytest_full.txt "889 passed"]
- The mutation check patched 17 wrong versions of the gate into a copy (9 from the brief, 8 added after the TA reviews) and every one was caught [evidence: evidence/mutants/mutation_check.txt "wrong versions: 17, caught: 17"] [evidence: evidence/mutants/mutation_check.txt "mutation_check: every wrong version caught"]
- The JS4 card-network false positive was fixed test-first: red in commit 81e0860, green in commit afe6335 [evidence: commit 81e0860] [evidence: commit afe6335]
- The email scan found 0 addresses outside @example.com in the derived files (the file count is in the record and grows as files are added) [evidence: evidence/phase4/email_scan.txt "0 address(es) outside @example.com"]

## Carried from earlier work

- JS3's reject audit put filter v1's miss rate among rejects at 14.7% to 49.4% (9 of 30 judged relevant), so the 3 keeps are a strict subset of what I might want [evidence: git 25da6f5:fall2026/deepak-kumaran-ts/js3-filter-tool-score/AUDIT.md "14.7% to 49.4%"] [evidence: git 25da6f5:fall2026/deepak-kumaran-ts/js3-filter-tool-score/AUDIT.md "9 of 30 random rejects were judged relevant"]
- JS4 left 86 of 102 disappeared postings unverified because of the lookup budget [evidence: evidence/phase5/js4_liveness_counts.txt "unverified (budget): 86"] [evidence: evidence/phase5/js4_liveness_counts.txt "total: 102"]
