# FRICTIONAL.md (JS5)

Each entry below the date line is my own text, typed by me in the Claude Code chat and pasted verbatim by Claude
Code. Claude Code adds only the date line and the evidence pointer.

## 2026-12-13, after the first JS5 live run (my prediction: `MY-WORDS.md` §1; run `runs/2026-12-13T18-56-41Z-live/`)

> I underestimated the number of postings removed within seven days and expected HubSpot to remain more stable. This showed me why historical memory should be used for comparison rather than treated as evidence of current availability

Evidence: predicted 55–70 hubspotjobs and 10–20 gone; the run found 51 and 35 gone (klaviyo 12, hubspotjobs 23).

## 2026-12-13, the supervised run (gate show, approve, SIMULATED 404 trigger, recovery, release)

> I initially struggled with the literal `RUN_ID` and accidentally ran the show command twice. I accepted the fix that makes an invalid run ID return a clear refusal instead of crashing. The recovery also helped me understand why approval must be tied to a specific fingerprint rather than carried forward automatically.

Evidence: the fix is commit `7ef88450`; the two `shown` events (19:20:04Z and 19:20:14Z) and the rest of the run are
in `approvals/gate-log.jsonl`; record in `CONTROLLED-FAILURE.md`.

## 2026-12-13, correction after the review (finding F15)

> I initially confused the 35 postings that were not observed with confirmed removals. Only two returned a 404, which taught me that a missing posting does not necessarily mean it is closed.

Evidence: the run report says "not observed (needs recheck)" for 12 + 23 postings and shows 2 individual 404s
(`runs/2026-12-13T18-56-41Z-live/report.md`); review finding F15 in `review/2026-12-13-claude-review/reply.md`. My
first entry above is left unchanged.
