# Observations on PLAN.md v1.0, made before the independent review

**Date:** 2026-11-30
**Found by:** Claude Code (the session that drafted PLAN.md v1.0), while checking v1.0 for completeness at my request.
**Recorded before** the fresh-session review was run, and committed with PLAN.md v1.0 (sha256 `4c586d2f504e06e472f10dc0581b271a2e06053b18542b3dc7b6812e890d06b9`).

I chose to commit PLAN.md v1.0 **unchanged** (Option A), so these issues are still in v1.0 as reviewed. They are kept separate from the independent review's findings. Any fix will appear in PLAN.md v1.1, logged in its section 10.

| # | Where in PLAN.md v1.0 | Issue | Why it matters |
|---|---|---|---|
| O1 | §3 graph, §4 edge "S3 → S5" | **Missing dependency S4 → S5.** The §4 evidence condition for S5 says "the parsed count equals S4's recount", but the graph has no S4 → S5 edge, only S4 → S9 | As drawn, S5 could run before S4 has produced the recount its own check needs. The graph does not show a real data dependency, so the "executable order" argument in §3 is incomplete |
| O2 | §2 row S8, §3 graph | **The scoring step has no access to the persona.** S8 scores with JS3's FILTER v1.2, which reads the fictional persona's skills. S8's permissions list only "the JS3 rules (read-only)", and there is no S1 → S8 edge to pass the persona that S1 loads | As written, S8 either lacks a permission it needs, or depends on S1 without an edge |
| O3 | §4 edge "S5 → S6, S9", §5 "suspicious drop" | **The 50% suspicious-drop threshold may block the demonstration it guards.** Day 1 is 20 days after memory version 1 (2026-11-10). If more than half the remembered postings are gone, the rule marks nothing as gone, so the "fresh is not true" case could not be shown | Raised by Claude while drafting. The threshold is hand-set, with no evidence for 50% |

These are not the review's counterexample. They are recorded so that the review's findings can be told apart from what was already known.
