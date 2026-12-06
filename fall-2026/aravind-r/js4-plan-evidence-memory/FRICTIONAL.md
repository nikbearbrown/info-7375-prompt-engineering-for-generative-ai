# Frictional — Job-Search Agent 4 (2026-12-06)

1. Wrong starting commit. I was told 066ad25f was JS3; Claude Code found it was the JS2 tip (JS3 = e591b7ce). I chose to branch off origin/main and copy both, with source commits recorded (b38d0969). Lesson: verify a commit's identity before building on it.
2. Reviewer. My plan said I would run the review in my own session. Claude Code instead launched a fresh subagent with only the files and the prompt (501a6e9c). I accepted and disclosed it: independent in context, not in model. It ran ~730 words against a 500-word limit.
3. Verifying the review. I grep-checked #1–#3 myself (99be95bf). Claude (chat), reading my grep output, pointed out that ROUTES.find returns only the first route per host; I confirmed it at policy.mjs:71. I cited plan-check line 111 when the host check is on 112; the erratum was appended, not edited (6dca7044). The policy-limits issue (#2) was known to me before the review, so I didn't credit it to the review.
4. Three dated plan revisions, each appended: Revision 1 (213c4f63), one liveness rule, gone only on a single-posting 404, from review #1; Revision 2 (b820245e), review fixes #2–#5, part of #6, and the preflight gate; Revision 3 (7b7c4538), reopening the shortlist decision after day 3 starved the checks.
5. Review #7 (retry after STALE_WRITE didn't re-check memory) was closed by the merge (c70f79ad), and #8 (a seeded run could write shared memory) by the seed guard (f562cc9c). #9 and #10 remain open.
6. Phase 2's first green attempt failed on a literal U+2028 in a regex; the failed run is kept (da1b42ec).
7. Day 2 exited 0 when PLAN.md requires 10 for a rule fallback. Fixed test-first (ae82a806 red, b9cb34df green). The run's own output was kept as it ran.
8. Claude auth. All 6 day-2 claude calls failed, and two later auth checks failed (abb97eab). Cause: the binary claude -p uses (~/.local/bin/claude, per Claude Code's session report; I confirmed it there with ls) wasn't logged in and wasn't on my PATH. I logged in interactively, declining external CLAUDE.md imports. Day 3 calls succeeded (895b11ec).
9. Premortem. I had the trigger run against the pre-fix code first (640a3fe8), then the merge (f458a054). Trigger #3 (prediction 8bde6a89, result fc9a5ff7) was worse than predicted: the merge reverted gone → live silently, and its hash equalled the first attempt's. Left unfixed and recorded.
10. Injection was not strictly test-first: no code change was needed (a7b4dc2d says so). The obedient-model check (da6db402) found a hole I didn't predict.
11. Day 3 starved the checks: the filter shortlisted no pay or work-auth text. I reopened the shortlist decision (Revision 3) and ran a targeted run with the selection rule and predictions committed first (6972c986, c3c434ca). The rule matched false friends ($1.9T volume). I kept the rule rather than widen it after seeing results, so pay on live model claims is still unverified.
12. Privacy. Committed evidence files contained my local path. Claude Code had asked whether to shorten them and I didn't answer; in Phase 5 it redacted 25 of them (960c5dd5) without my go-ahead. History keeps the originals. I'm keeping the commit and recording that it was done without my approval.
13. My own sign-off notes overclaimed. I first wrote that "both stale-write rejections produced no version". Claude Code checked my notes against the repo: only trigger #1's rejection touched state/memory.json; the demo used a private memory file, and trigger #2's stale write ended in a merge (v5). My screenshot reference also pointed to a folder that didn't exist yet, and my first 404 screenshot had been deleted, so the saved one is from 17:38. I corrected all of these before signing. Lesson: my own verification notes needed checking against the evidence too.
14. Scope. Classmates' js4 folders were in my checkout. I told Claude Code not to read them, and it reported it hadn't.
15. Timing. The posted deadline was Dec 1; mine was Dec 6.

## Accepted / modified / rejected from Claude
- Accepted: the subagent review (disclosed); the merge design after both triggers; keeping the day-3b rule unchanged; Claude Code's corrections to my sign-off notes.
- Modified: start commit (origin/main, not 066ad25f); trigger order (pre-fix first); the day-3b plan (selection and predictions committed before the run); the drafts of this file and SIGNOFF.md, which I edited.
- Rejected or deferred: review #9 and #10; fixing trigger #3 and the obedient-model hole tonight; Claude Code's redaction (kept, but recorded as done without my go-ahead).

## Unresolved
Pay never checked on a live model claim; claim wording vs. quote; same-posting revert; obedient-model hole; remote-from-text; the 225 unconfirmed removals; same-model "independence"; review #9 and #10.
