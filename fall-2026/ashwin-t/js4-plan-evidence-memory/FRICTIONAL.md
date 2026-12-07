# FRICTIONAL: Job-Search Agent 4

Process record for Ashwin Thankachan. Claude Code set up the original entry prompts on 2026-11-29. The 2026-11-30 notes under the entry prompts below were drafted with AI assistance from the actual conversation and file inspection; personal learning and endorsement are not inferred. The December 6 entry is Ashwin's own, pasted unchanged.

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

## December 6, 2026 — Checks, failures and changes

*Written by Ashwin in chat on 2026-12-06 and pasted here unchanged by Claude Code.*

I initially ran approval commands with placeholder statements instead of replacing the text. Those attempts were preserved. The final approval saved the first live memory at revision 1.
The first planted-error demo was invalid because it omitted the historical memory used by the real run. Its control failed, so its apparent catches were not reliable. Claude corrected the demo and kept the invalid attempt. The corrected demo caught five of six errors but missed an invented “per year” unit. I accepted fixing that gap and adding currency verification rather than leaving both as documented limits. The next demo’s control passed and all seven planted errors were caught. Those results cover the planted cases, not every possible reporting error.
The seeded replay also exercised the partial-update decision. HubSpot dropped from 126 to 63 postings and was frozen by the anomaly rule. I approved updating Klaviyo while retaining HubSpot’s earlier records and observation date. The replay stayed separate from live memory.
My browser checks found two differences worth keeping. Klaviyo’s application form asked sponsorship questions that were outside the description text read by the agent. That did not establish whether sponsorship was offered. HubSpot’s public job page showed “Not found” despite the saved API recheck returning 200. An API listing and a usable public page are different checks.
I ran the test suite: 40 tests passed, exit 0. Claude wrote the tests; I ran them. My hand checks are recorded in Part C. AI assistance drafted planning and response wording; I am not claiming those drafts were independently authored predictions or tests.
Still unresolved: the public-page/API discrepancy, sponsorship eligibility, and the pay checker’s remaining language limits. I have not verified every posting.
Evidence:

* Planted-demo fix: `4ab6c4e2`; rerun: `68dd17ff`.
* Seeded memory revision 2: `4d25e7bf`.
* Browser checks and watcher assessment: `73895551`.
* My test execution: `186f6d1f`, under `evidence/tests-run-by-ashwin-2026-12-06/`.

*Added by Ashwin on 2026-12-06, about 23:10 ET, written in chat and pasted unchanged:*

Claude offered to leave the missed pay-unit error as a documented limit. I chose the fix instead and also requested currency verification. The revised demo caught the invented “per year” and USD-to-CAD changes. The earlier failure stayed in the record.

* Fix: `4ab6c4e2`; rerun with 7 of 7 caught: `68dd17ff`; the 5-of-6 result kept: `6d3703ac`.
