# Frictional — Job-Search Agent 4

Tushar Patel · INFO 7375 · Fall 2026  
Written December 4, 2026, reflecting on November 30 and December 4.

## November 30 — A plan before code still had assumptions to fix

I started from JS3 rather than rebuilding the fetcher. Claude chat offered nine suggestions before my plan draft, including versioned memory, a shared request budget and a stale-writer failure scenario. I brought my detailed PLAN.md into the conversation and committed it before the formal review and implementation.

The review exposed a difference between a graph with no cycle and an order that can actually run. The real planted-error check needed a JS4 summary, which did not exist during the build. A synthetic summary test could happen earlier, so I treated this as an ambiguity rather than saying the entire plan was impossible. The real demonstration moved to step V.

Evidence: `20836137`, `8ed5038e`; `evidence/review/claude-review-v0.1-2026-11-30.md`.

## November 30 — I narrowed what “new” means

The review found 221 Stripe IDs in older retained responses that were absent from the November 22 baseline. Importing only that baseline could not support a claim that a posting had never appeared anywhere in my earlier work.

I kept the import scope and narrowed the meaning instead: new to JS4 memory since the imported JS3 baseline. This avoided expanding the implementation while keeping the report's claim consistent with its evidence. The same scope applies to first_seen and reappeared.

Evidence: R4 in PLAN.md's review record; `8ed5038e`; `evidence/review/claude-code-check-v0.2-2026-11-30.md`.

## November 30 — The reviewer also needed checking

Claude chat said Stripe had no structured location field. Claude Code's check pointed out `offices[].name`, which was already in the recon. The Ashby country field also needed to be corrected to `addressCountry`.

I kept the earlier review as a record and included the follow-up corrections. The useful result was not a perfectly clean review history; it was a plan that no longer relied on that incorrect claim. I also clarified that the supervisor owns the output-root lock through cleanup, and that an anomalous listing cannot drive bulk removal updates.

Evidence: `8ed5038e`; the saved review and check report under `evidence/review/`.

## December 4 — Feedback changed the workflow, but assistance still counts

My JS1 and JS2 feedback distinguished decisions I made myself from judgments first drafted with AI assistance. Before building JS4, I added EXPECTED.md so the expected outcomes would be committed before implementation.

I draft those predictions, including changing the real summary's new count from N to N + 1. Committing them first establishes their timing. Claude Code then wrote the tests.

Evidence: `99f768b7` before implementation commit `33f4c015`; EXPECTED.md and SOURCES.md.

## December 4 — Matching predictions did not settle every detail

The offline EXPECTED cases matched, but Claude Code reported ambiguities instead of silently presenting every value as mine. Case 11 required ID 1234567 to count as retained evidence. The added exit codes and supervisor timing details were implementation choices, not exact values I had specified in the plan.

The shared-budget demonstration used 30 attempts out of 45 requested and refused the next attempt. The lock demonstration refused a second supervisor during execution and cleanup. Those are concrete results, but I still need to distinguish the predicted property from the choices used to implement and test it.

Evidence: BUILD-NOTES.md, especially A1–A3 and C3–C5; `cd5ef85a`; `evidence/expected-vs-actual.md`.

## December 4 — The live writer order was different from the premortem

I ran the live day-2 command in Terminal. It finished with exit 0, 23 requests and memory consistent at v3. Claude Code then preserved the evidence and ran the verification checks.

The controlled premortem had Greenhouse commit first and Ashby get rejected. In the live run, Ashby committed first and Greenhouse was rejected. Greenhouse reread v2 and merged into v3, with no postings lost. The important property was that the stale proposal could not replace newer memory, not which worker won first.

Both workers deliberately start from the same frozen memory, so this is not evidence of an unexpected race discovered in production. It is evidence that the designed rejection-and-merge path also operated during the live run.

Evidence: `run-20261204T175113Z-77684b`; `5341c1bb`; `evidence/checks/live-day2/memory-history.txt`.

## December 4 — Remembered live did not mean still live

The November 22 import contained 979 records. The December 4 run ended with 1,075 records: 955 live, 100 unknown and 20 gone. Twenty Stripe postings remembered as live returned HTTP 404 during the new run.

I cannot extend that result to every absent posting. The lookups selected the lowest 20 eligible Stripe IDs, not a random sample. Another 87 absent Stripe IDs remained unknown, as did 11 Notion and two Linear IDs. Keeping unknown as a real outcome prevents memory from turning missing evidence into a closure claim.

Evidence: `evidence/diff-day1-day2.md`, `evidence/checks/live-day2/fresh-is-not-true.json`, `evidence/checks/live-day2/stripe-liveness-ab.txt`; `5341c1bb`.

## December 4 — A checker needed a failing example

The clean summary passed 97 recomputed values. Claude Code then changed only the Stripe new count in a copy, from 79 to 80. The checker rejected it with exit 1 and reported the claimed and recomputed values. The original remained unchanged and still passed.

Initially, case 18 remained skipped in the suite even though the demonstration existed. The write-up step converted it into an offline test against the committed live evidence and added tests for the gate and memory-history report scripts. The final recorded suite reached 279 passed with no skips.

This shows detection of the planted reporting error. It does not show that the source responses are complete or that every possible wrong summary would be caught.

Evidence: `5341c1bb`, `40924ee6`; `evidence/checks/live-day2/planted-error/`; `test_case18_real_planted_error_on_the_live_day2_summary`; `evidence/test-runs/js4-final.txt`.

## December 4 — Some verification stayed unresolved

The location check ran only on the November 22 JS3 baseline because the inherited filter expected JS3-format runs. It found three Stripe disagreements: two Toronto location strings paired with office US, and one source spelling of “San Francsico” paired with office US. The same fields were reported in the December 4 responses, but G3 was not rerun on them.

The matrix review distinguishes the likely spelling-sensitive failure from the unresolved Toronto-versus-US conflicts. An office tag is another field from the same provider, not an independent authority that automatically overrides the location string.

The sponsorship checker also returned NOTHING TO CHECK because all 17 quotes were empty. That is not a passing verification of sponsorship. Pay remained not checked. These limits belong in the sign-off even though the test suite passed.

Evidence: `evidence/checks/location-js3-live-text-1/`, `evidence/checks/sponsorship-quotes-js3-claims-v1.txt`; BUILD-NOTES C28; EVIDENCE-MATRIX.md.

## December 4 — Independence is narrower than separate code

Greenhouse and Ashby provide different board data, but the watchers share rules, implementation, memory and budgets. They are not two independent opinions. The summary checker performs a separate computation from saved evidence, which can catch a report bug, but the generator and checker can still share incorrect inputs or assumptions.

Evidence: EVIDENCE-MATRIX.md, SOURCES.md and SIGNOFF.md; December 4 document review.
