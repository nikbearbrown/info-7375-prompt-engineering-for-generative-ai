# FRICTIONAL: Job-Search Agent 4

Process record for Ashwin Thankachan. Claude Code set up the original entry prompts on 2026-11-29. The dated entry below was drafted with AI assistance from the actual conversation and file inspection; personal learning and endorsement are not inferred.

Entry prompts, from `prerequisites/frictional.md`. Use the ones that fit:

- Date and what I was working on:
- I tried / expected:
- What happened:
- What I did:
- What Claude or another person contributed:
- What I understand now / still do not understand:
- Evidence and next step (commit, file, test):

## Entries

<!-- Add a dated entry each time something happens. -->

## 2026-11-30 — Plan review and proposed v2 revision

- I asked for help completing the planning/review work and preparing to return to Claude. My request was to resolve the rubric requirements without unnecessary extra steps.
- Claude obtained the first review, preserved it at review/2026-11-30-claude-first-review/reply.md, and committed it at 6d03cc3b after the v1 draft at 7c658a5b.
- AI-assisted inspection compared all 11 criticisms with v1, the JS4 brief, earlier JS3 filter rules and JS2 provider code. The review found real design gaps, especially checking the rendered report too early, testing state writers instead of shared-notes watchers, and permitting a backwards historical replay.
- The proposed v2 adds a post-render audit, versioned shared notes, synchronized watcher contention and crash tests, bounded individual liveness checks, chronological seeded replay, conservative handling of incomplete boards, and structural injection tests. PLAN.md section 8 records the reasoning for every proposed disposition; section 9 records the report-pay counterexample.
- These are document/source checks and proposed implementation choices. No JS4 run, planted-error test, watcher race, live disappearance or student-run verification was performed in this revision step. I have not yet supplied personal learning notes or endorsed the detailed revised choices.
- Next: I review the changes and record my actual acceptance or changes. Claude then commits the endorsed plan before the first JS4 run, writes the premortem before triggering failure, implements the checks, and saves actual evidence.
