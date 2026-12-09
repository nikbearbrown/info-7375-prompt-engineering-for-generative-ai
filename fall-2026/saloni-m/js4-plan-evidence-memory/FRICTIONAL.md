# FRICTIONAL — Job-Search Agent 4

## Part A — my entries (Saloni, in my own words)

### 1. Review criticisms I checked myself

I checked the eight criticisms from the review against the code, the saved JS3 data, and the plan. I agree with most of them. The criticism that changed my thinking the most was the truncated-response counterexample (item 4). I had not considered that a server could return a successful response containing only part of the job list. Under my original completeness assumptions, this could have caused valid postings to be marked as gone. I agree this was a real design flaw, not just a hypothetical edge case, and I incorporated a completeness rule into PLAN.md v0.2.

I adopted six criticisms and partly adopted two. I reviewed the changes in the code and documented the decisions in the plan. I also kept the original reviewed v0.1 instead of rewriting it, so the changes and their reasons remain visible.

**Evidence:** `PLAN.md` §8–9; commits `da091f76` and `0e9ea4be`; completeness handling and related tests.

### 2. C9 — the independent remote check was wrong

I originally treated Ashby's `isRemote` field as an independent check of the remote-work claim. After reviewing the day-2 output, I found that this field could say remote even when the posting's `workplaceType` and its text described a hybrid role.

I agree with Claude's criticism that my check was not reliable for those postings. I had selected a field that appeared independent, but I had not verified that it was semantically trustworthy. This is an important distinction: a check can come from a different field and still be wrong.

I logged C9 after the live run rather than pretending I had anticipated it in the plan. I re-checked the saved replies offline and retained the original labels so the correction did not erase the evidence of my earlier judgment.

**Evidence:** `PLAN.md` §9; `verified-recheck.jsonl`; day-2 output under `out/runs/`.

### 3. Which checks I consider independent

I consider a check independent only when it does not simply repeat the same underlying claim or depend on the same potentially faulty source.

The strongest checks in this run were:

- Comparing the extracted report number against the planted change from 52 to 99.
- Comparing the extracted pay figure against the planted change from $500,000 to $99,000.
- Comparing Claude's run-summary numbers against the execution trace. All 20 values matched.
- Checking whether saved job postings were still live through a separate lookup. This showed that two postings recorded as live in memory returned HTTP 404.

I do not consider Ashby's `isRemote` field an independent validation of remote status after C9. It was a separate field, but it contradicted the posting's more direct workplace type and description.

I also recognize that agreement between two fields from the same posting is not necessarily full independence. These checks provide useful corroboration, but they do not prove that the extracted claims are always correct.

**Evidence:** `out/runs/`; `verified-recheck.jsonl`; memory day-2 results; execution trace; planted-error test results.

### 4. What remains unresolved

I do not consider JS4 fully validated yet.

Each Claude extraction of location, remote status, sponsorship, and pay was run only once. I have not measured run-to-run variation, so I cannot claim the extraction is reproducible.

Ashby liveness still lacks a dependable independent check. The memory merge rule can also allow a weaker source to replace a stronger source when both contain the same value. This needs a clearer source-priority rule.

Pay expressed in currencies other than USD is not checked, and I have not created a hand-labelled dataset of real job postings to evaluate whether the claim checks themselves are accurate.

The prompt injection test also exposed a prompt defect: `claims_v1.md` says it will extract five things but lists only four. I have not fixed that inconsistency yet.

Finally, the 39 tests were written in the same session as the implementation, rather than before the code. They demonstrate that the implemented behavior passes those tests, but they are not evidence of a test-first process or a fully independent evaluation.

**Evidence:** `PLAN.md` §9; `MEMORY.md` §5; `claims_v1.md`; `out/injection/`; `SIGNOFF.md`; test files and test results.

## Part B — timeline (drafted by Claude Code from git and the run files)

All times 2026-12-09 UTC.

| UTC         | What                                                                                                                                                                                                                                                                                                                                                        | Evidence                          |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| 02:59       | Branch `saloni-m/js4-plan-evidence-memory` from my pushed JS3 branch. PLAN.md v0.1 written and committed before any JS4 code.                                                                                                                                                                                                                               | `da091f76`                        |
| 03:01       | First review attempt failed: the Claude CLI login had expired. Kept, not deleted. Code and tests were written while waiting — after the plan, but **before** the review, so some code had to change after it.                                                                                                                                               | `review/attempt1-*`, `235a8e33`   |
| ~03:10      | Saloni's first login attempt in the terminal failed (`claude` resolved to something not executable); a second tab with the full path worked.                                                                                                                                                                                                                | session                           |
| 03:18       | Review: 8 criticisms. Claude Code checked them against the code and JS3's saved data; 6 adopted, 2 partly. The truncated-200 counterexample (item 4) changed the plan and the premortem. Tests were written in the same session as the code, not before.                                                                                                    | PLAN §8–9, `0e9ea4be`             |
| 03:23       | Day 1 (seeded) and day 2 (live). A stale write happened without being staged.                                                                                                                                                                                                                                                                               | `out/runs/`, `334ceb6a`           |
| after 03:24 | Reading day-2 output: the Ashby `isRemote` field I had picked as the independent check contradicted the posting's own `workplaceType` and text; Claude was right. Also a too-narrow office term, and one reply with trailing text. Logged as C9–C11 after the run, not written into the plan as if known. Saved replies re-checked offline; originals kept. | PLAN §9, `verified-recheck.jsonl` |
| 03:26       | Premortem triggered three ways (simulated), after committing the day-2 results so the order is visible in git.                                                                                                                                                                                                                                              | `out/runs/*premortem*`            |
| 03:27       | Injection test (SEEDED posting). Claude pointed out a real prompt defect: `claims_v1.md` says "five things" and lists four. Not fixed: live and new are produced by code, but the prompt text is wrong.                                                                                                                                                     | `out/injection/`                  |

### Unresolved (drafted by Claude Code; Saloni to confirm)

- Each Claude reading ran once; run-to-run variation is unmeasured.
- Ashby liveness has no independent check.
- The merge rule lets a weaker source replace a stronger one with the same value (MEMORY.md §5).
- Pay in non-dollar currencies is not checked.
- No hand-labelled set of real postings checks the claim checks themselves.
