# 04 Plan

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**The base plan.** The search run's plan is JS4's, reviewed twice and imported unchanged: PLAN.md is in the byte-identical import ([import record](../evidence/import/js4_import_0c.txt) "files compared: 201; differing: 0"). Its stop conditions were not edited and still govern the collection step. For example, a failed board is recorded as FAILED with its reason, and the deliberate 404 board is named there as the expected case: [PLAN.md](../PLAN.md#4-stop-conditions-and-refusal-paths) "(404) is the deliberate case". Day 3 ended INCOMPLETE (exit 3) under that rule.

**What JS5 added after the plan's step S10.** On day 3, only JS4's collection steps ran (loop, dataset, then filter). JS4's steps S4 to S10 (diff, liveness, claims, checks, the memory write, workers, report) were not run on day 3, so state/seen.json has no day-3 entry. The new steps, in the order they ran on 2026-12-13 (commits in [REPORT.md](../REPORT.md) "the supervised run of 2026-12-13"):
1. collect: `loop`, exit 3 (INCOMPLETE because of the deliberate 404 board);
2. `dataset`, then `filter --version v1`;
3. `propose`: 3 items, fingerprint;
4. `lookup`: fresh GETs at each item's own endpoint (all 3 day-3 items were Greenhouse or Lever);
5. my decision at the gate, recorded with `approve`;
6. `gate`, run once right after the approval on the pre-approval lookups. The real pre-action check (`gate --fresh --after-approval`, new lookups taken after the approval) ran at 22:09:02Z and returned APPROVE (proposals/20261213T205808Z-v1/gate-pre-action-fresh.json).

The documents came before the gate code: APPROVAL.md, REGISTER.md and the failure prediction are in commit be66970, and the first gate code is in a later commit (52dbb42).
